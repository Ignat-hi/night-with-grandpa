// Night with Grandpa — Grandpa AI implementation.

#include "GNThreat.h"

#include "Character/GNCharacter.h"
#include "GNAudioDirector.h"
#include "GNVoiceSubsystem.h"
#include "GrandpaNightGameMode.h"
#include "AIController.h"
#include "Navigation/PathFollowingComponent.h"
#include "NavigationSystem.h"
#include "Perception/AISense_Hearing.h"
#include "Perception/AISenseConfig_Hearing.h"
#include "Perception/AIPerceptionStimuliSourceComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/CollisionProfile.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"

// Stable, greppable state name. Deliberately NOT UEnum::GetValueAsString: that
// template resolves StaticEnum<EGNThreatState>(), which does not link in this
// module, and a hand-rolled table also gives the PIE evidence a fixed string per
// state instead of one that can silently change with a UHT rename.
static const TCHAR* GNThreatStateName(EGNThreatState State)
{
	switch (State)
	{
	case EGNThreatState::Wander:  return TEXT("Wander");
	case EGNThreatState::Stalk:   return TEXT("Stalk");
	case EGNThreatState::Charge:  return TEXT("Charge");
	case EGNThreatState::Attack:  return TEXT("Attack");
	case EGNThreatState::Retreat: return TEXT("Retreat");
	default:                      return TEXT("Unknown");
	}
}


AGNThreat::AGNThreat()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f);

	ApplyEndoskeletonCollision();

	Perception = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT("Perception"));
	HearingConfig = CreateDefaultSubobject<UAISenseConfig_Hearing>(TEXT("HearingConfig"));
	// Reads the member rather than repeating the literal, so there is one source
	// of truth. NOTE: at constructor time this is still the C++ default — a
	// Blueprint's override does not exist yet. That is why BeginPlay re-applies
	// it; see the comment there.
	HearingConfig->HearingRange = HearingRange;
	HearingConfig->SetMaxAge(4.0f);
	Perception->ConfigureSense(*HearingConfig);
	Perception->bAutoActivate = true;
	// Hearing is Grandpa's world. Sight config intentionally absent.
	Perception->SetDominantSense(UAISense_Hearing::StaticClass());

	StimuliSource = CreateDefaultSubobject<UAIPerceptionStimuliSourceComponent>(TEXT("StimuliSource"));

	GetCharacterMovement()->MaxWalkSpeed = WanderSpeed;
	GetCharacterMovement()->bCanWalkOffLedges = false;
	GetCharacterMovement()->JumpZVelocity = 0.0f;

	AIControllerClass = AAIController::StaticClass();
	AutoPossessPlayer = EAutoReceiveInput::Disabled;
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;

	RandStream.Initialize(FMath::Rand());
}

void AGNThreat::ApplyEndoskeletonCollision()
{
	// Named ThreatMesh for the same reason PlayAnim names it: ACharacter already
	// has a `Mesh` member, so a local of that name is a C4458 shadow rather than
	// a convenience.
	USkeletalMeshComponent* ThreatMesh = GetMesh();
	if (!ThreatMesh)
	{
		return;
	}

	// ORDER IS LOAD-BEARING: the profile first, the channel table second.
	//
	// SetCollisionProfileName re-reads the whole profile out of UCollisionProfile
	// and overwrites the per-channel array behind it
	// (FBodyInstance::LoadProfileData -> UCollisionProfile::ReadConfig,
	// BodyInstance.cpp:4475-4534). Table first, profile second would throw the
	// table away on the very next line.
	//
	// Why "PhysicsActor" and not a project profile. This project has NO
	// [/Script/Engine.CollisionProfile] section at all - Config/DefaultEngine.ini
	// declares no +Profiles and no +DefaultChannelResponses - so a purpose-named
	// profile would have to be added to Config/ to exist at all. The engine ships
	// one that is exactly the right base:
	//
	//   BaseEngine.ini:3113
	//   +Profiles=(Name="PhysicsActor",CollisionEnabled=QueryAndPhysics,
	//     ObjectTypeName="PhysicsBody",CustomResponses=,...)
	//
	// QueryAndPhysics is the part that matters (see the header note on why
	// QueryOnly cannot work), ObjectTypeName="PhysicsBody" is the honest type for
	// a physics-asset-driven mesh, and an empty CustomResponses means every
	// channel takes its default, which is ECR_Block
	// (FCollisionResponseTemplate's ctor sets all channels to ECR_Block,
	// EngineTypes.h:1428 and the note at :1748). So the base is "blocks
	// everything" and the table below is what narrows it.
	ThreatMesh->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);

	// The narrowed table. One interaction added, none removed:
	//
	//   Pawn -> BLOCK is the entire point of this change. It is what makes a limb
	//   rod stop the player's R34/H82 capsule (GNCharacter.cpp:23) during a
	//   Charge, which is the behaviour PHYSICS_REBUILD.md 7 V2.3 asks for and
	//   which the 2-body physics asset could not deliver.
	//
	//   WorldStatic/WorldDynamic -> IGNORE. The R44/H96 movement capsule above
	//   already owns level geometry, and that capsule is what keeps him on the
	//   floor and off the ledges (bCanWalkOffLedges = false, in the constructor
	//   above). The limb bodies are not simulated ragdoll parts - they are
	//   kinematic shapes whose transforms the animation rewrites every frame, so a
	//   wall cannot stop them whether or not they respond to WorldStatic. Blocking
	//   it would buy nothing and cost a narrowphase pass for every rod against
	//   every railing in a rainy park, on the most AI-active actor in the level.
	//   Ignoring it also makes the "snags on a doorframe" failure structurally
	//   impossible rather than merely unlikely: the limb bodies cannot interact
	//   with level geometry at all.
	//
	//   Visibility -> IGNORE, unchanged from CharacterMesh. Sight is not a channel
	//   he uses - hearing is set as the sole dominant sense in the constructor
	//   above - and no trace in this project may shift behaviour.
	//
	//   Camera -> IGNORE. The player's capsule already blocks Camera (the "Pawn"
	//   profile has no Camera override, BaseEngine.ini:3110), so the mesh
	//   blocking it too would only add a second thing between the camera and
	//   whatever it is looking at.
	//
	//   PhysicsBody -> IGNORE. His own limb bodies carry ObjectTypeName
	//   "PhysicsBody" after the profile line above, and the rebuild's own body
	//   table has consecutive capsules overlapping by ~10 cm at the knee and
	//   ~11 cm at the hip (PHYSICS_REBUILD.md 3.3). Block would make the
	//   animated skeleton collide with itself the moment anything queries or
	//   simulates those bodies - the cloak shuddering against his chest that
	//   PHYSICS_REBUILD.md 7 V3 already lists as a cloth failure mode.
	//
	// UNVERIFIED (cloth, todo #9): whether Chaos Cloth reads this component's
	// channel table at all. The reasoning above is about SELF-collision between
	// his own bodies and says nothing about the cloak. What would settle it:
	// implementing the cloth asset and running PHYSICS_REBUILD.md 7 V3 — if the
	// cloak still rests on the trunk capsule and drapes over an upper arm with
	// PhysicsBody on Ignore, the table is not in cloth's way; if it collapses
	// inward, cloth DOES consult these responses and this entry has to be
	// revisited together with WorldStatic above. Until that run happens, do not
	// cite this comment as evidence that cloth is safe.
	//
	// NOT SET, ON PURPOSE: ECC_Vehicle and ECC_Destructible. Nothing in this
	// project puts an actor on either channel, and neither does any character in
	// the engine defaults, so an opinion about them here would be decoration.
	// They keep PhysicsActor's default, ECR_Block.
	ThreatMesh->SetCollisionResponseToChannel(ECC_Pawn,        ECR_Block);
	ThreatMesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
	ThreatMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Ignore);
	ThreatMesh->SetCollisionResponseToChannel(ECC_Visibility,  ECR_Ignore);
	ThreatMesh->SetCollisionResponseToChannel(ECC_Camera,      ECR_Ignore);
	ThreatMesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
}

void AGNThreat::BeginPlay()
{
	Super::BeginPlay();

	// Re-apply the endoskeleton collision here, and the reason is MECHANICAL, not
	// symmetry with the hearing re-apply further down.
	//
	// In a constructor, UPrimitiveComponent::SetCollisionProfileName only records
	// the name: it takes the ThreadContext.ConstructedObject == this branch and
	// calls SetCollisionProfileNameDeferred (PrimitiveComponentPhysics.cpp:1402-
	// 1407). The channel table ApplyEndoskeletonCollision writes is then thrown
	// away, because UPrimitiveComponent::PostInitProperties calls
	// ApplyDeferredCollisionProfileName (PrimitiveComponent.cpp:1802-1807), which
	// runs SetCollisionProfileName -> LoadProfileData and re-reads every response
	// out of the profile (BodyInstance.cpp:682-689, :698-717, :4475-4534).
	// Pawn=Block survives that by luck, because PhysicsActor blocks Pawn anyway;
	// WorldStatic=Ignore does not. So the constructor call ALONE leaves the mesh
	// blocking level geometry, which is precisely the configuration this change
	// exists to remove. This call is what actually lands the table.
	//
	// Second reason, the same one that applies to HearingRange below: a Blueprint
	// child (BP_Threat) or a level can write the Skeletal Mesh component's
	// collision in its construction script, which runs after the C++ constructor
	// and before BeginPlay. Unlike the hearing case this is not reading a
	// designer's value back - there is no UPROPERTY behind it, and the channel
	// table is the design - so the re-apply overrides rather than defers. Both
	// calls are idempotent and neither is expensive.
	//
	// Placed at the very top, ahead of SetState and the anim resolution, so the
	// collision is final before anything in this actor can move.
	//
	// Deliberately NOT re-enabled: Generate Overlap Events. ACharacter turns it
	// off (Character.cpp:132) and nothing in this project consumes an overlap from
	// this mesh. Blocking does not need it - the player's movement sweep gets a
	// blocking hit from the Pawn response, not from an overlap notification - so
	// leaving it off costs nothing and saves the overlap bookkeeping.
	ApplyEndoskeletonCollision();

	// One line so `grep "\[GNLog\] threat collision"` in Saved/Logs is the PIE
	// evidence that the table actually landed, rather than evidence that the code
	// was compiled. It reads the COMPONENT back instead of echoing the constants
	// inside ApplyEndoskeletonCollision, so it cannot flatter itself: if the
	// profile resolution ever fails to apply, this line is where it shows.
	//
	// The values are raw enum integers, for the same reason GNThreatStateName()
	// exists: UEnum::GetValueAsString resolves StaticEnum<T>(), which does not
	// link in this module. Decoding, all three quoted:
	//   ECollisionEnabled::Type  (EngineTypes.h:1811-1817)  NoCollision 0,
	//     QueryOnly 1, PhysicsOnly 2, QueryAndPhysics 3, ProbeOnly 4,
	//     QueryAndProbe 5
	//   ECollisionResponse      (EngineTypes.h:1348-1350)  ECR_Ignore 0,
	//     ECR_Overlap 1, ECR_Block 2
	//   ECollisionChannel       (EngineTypes.h:1101-1108)  WorldStatic 0,
	//     WorldDynamic 1, Pawn 2, Visibility 3, Camera 4, PhysicsBody 5
	// So the line this change must produce in PIE is exactly:
	//   [GNLog] threat collision profile=PhysicsActor enabled=3 objectType=5
	//          pawn=2 worldStatic=0 physicsBody=0
	if (const USkeletalMeshComponent* ThreatMesh = GetMesh())
	{
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat collision profile=%s enabled=%d objectType=%d pawn=%d worldStatic=%d physicsBody=%d"),
			*ThreatMesh->GetCollisionProfileName().ToString(),
			static_cast<int32>(ThreatMesh->GetCollisionEnabled()),
			static_cast<int32>(ThreatMesh->GetCollisionObjectType()),
			static_cast<int32>(ThreatMesh->GetCollisionResponseToChannel(ECC_Pawn)),
			static_cast<int32>(ThreatMesh->GetCollisionResponseToChannel(ECC_WorldStatic)),
			static_cast<int32>(ThreatMesh->GetCollisionResponseToChannel(ECC_PhysicsBody)));
	}

	// Resolve the four imported sequences by path, but only for the ones a level
	// has not already overridden. This runs before SetState(Wander) below so the
	// very first state change has something to play.
	//
	// Why auto-discovery rather than forcing a level assignment: the per-instance
	// properties are the correct place for an override, but requiring four manual
	// assignments in every level to make the antagonist move at all is a trap -
	// that is how the anim shipped dead in the first place. Explicitly assigned
	// properties always win, so this can never override a designer's choice.
	//
	// Static paths, verified against the four files actually in
	// Content/GN_Character/: _Idle, _Walk, _Charge, _Grab. LoadObject with a null
	// Outer is the asset-registry lookup; a missing asset returns null and is
	// simply skipped, so adding a fifth sequence later needs no code change.
	auto ResolveDefault = [](const TCHAR* Path) -> UAnimSequence*
	{
		return Cast<UAnimSequence>(StaticLoadObject(UAnimSequence::StaticClass(), nullptr, Path));
	};

	if (!AnimWander)
	{
		AnimWander = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"));
	}
	if (!AnimStalk)
	{
		// Stalk reuses the walk cycle: creeping and walking are the same gait at
		// two speeds, and there is no separate Stalk sequence on disk.
		AnimStalk = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"));
	}
	if (!AnimCharge)
	{
		AnimCharge = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge.GN_Grandpa_Anim_GN_Endo_GN_Charge"));
	}
	if (!AnimAttack)
	{
		// Attack reuses the grab: GDD.md pairs the lunge with the grab, and it is
		// the only one-shot that reads as "he has you".
		AnimAttack = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab.GN_Grandpa_Anim_GN_Endo_GN_Grab"));
	}
	if (!AnimRetreat)
	{
		AnimRetreat = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"));
	}

	SpawnAnchor = GetActorLocation();
	SetState(EGNThreatState::Wander);

	// Re-apply HearingRange here, not only in the constructor. A UPROPERTY set on
	// BP_Threat is written onto the instance AFTER the C++ constructor has run,
	// so a value assigned in the constructor is always the C++ default and a
	// per-level override would be silently ignored — the exact "declared but
	// decorative" failure this promotion exists to cure. BeginPlay runs after all
	// property initialisation, so this is the first point the real value exists.
	//
	// ConfigureSense is re-issued because UAISense_Hearing caches the range as
	// HearingRangeSq in a per-listener digest (AISense_Hearing.h:77-85); on an
	// already-registered component the second call takes the
	// AIPerceptionSys->OnListenerConfigUpdated path (AIPerceptionComponent.cpp:154)
	// and the digest is rebuilt. Without this the new range would be stored and
	// never consulted.
	HearingConfig->HearingRange = HearingRange;
	Perception->ConfigureSense(*HearingConfig);

	// Guard against duplicate binding when the Blueprint is reinstanced while
	// an instance is still alive (e.g. recompile during PIE): AddDynamic would
	// trip the InvocationList ensure when the delegate already contains us.
	if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
	{
		Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
	}
}

void AGNThreat::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);

	// Grandpa must not be pushed around by player collision.
	if (NewController)
	{
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	}
}

void AGNThreat::SetGameMode(AGrandpaNightGameMode* InGM)
{
	GM = InGM;
}

void AGNThreat::SetThreatEnabled(bool bInEnabled)
{
	bEnabled = bInEnabled;
	SetActorHiddenInGame(!bEnabled);
	SetActorEnableCollision(bEnabled);
	SetActorTickEnabled(bEnabled);

	if (Perception)
	{
		if (bEnabled)
		{
			Perception->Activate();
		}
		else
		{
			Perception->Deactivate();
		}
	}

	if (AAIController* AIC = Cast<AAIController>(GetController()))
	{
		if (AIC->GetPathFollowingComponent())
		{
			bEnabled
				? AIC->GetPathFollowingComponent()->ResumeMove()
				: AIC->GetPathFollowingComponent()->PauseMove();
		}
	}
}

void AGNThreat::PlayStateVoiceCue()
{
	if (!bVoiceCues)
	{
		return;
	}

	// Only Grandpa speaks on a state change (manifest ord 11-18 are his; 1-10
	// are Ignat and 19-22 are Grandma's phone messages, which are inner
	// monologue and would break the illusion if spoken from across the park).
	EGNVoiceLineId Line = EGNVoiceLineId::None;
	switch (State)
	{
	case EGNThreatState::Stalk:
		// "Little Ignat..." — he has noticed you and is closing.
		Line = EGNVoiceLineId::Grandpa02;
		break;

	case EGNThreatState::Charge:
		// "Come here, darling. Don't be afraid." — the lure, on the run-up.
		Line = EGNVoiceLineId::Grandpa03;
		break;

	case EGNThreatState::Attack:
		// "Six a.m.? You won't live to see it." — the only line that lands on
		// the terminal beat, so it is spent here and nowhere else.
		Line = EGNVoiceLineId::Grandpa08;
		break;

	case EGNThreatState::Retreat:
		// "My boots are soaked. Been soaked for years." — receding footfalls.
		Line = EGNVoiceLineId::Grandpa06;
		break;

	case EGNThreatState::Wander:
	default:
		return; // patrol is ambience
	}

	if (UWorld* World = GetWorld())
	{
		if (UGNVoiceSubsystem* Voice = World->GetSubsystem<UGNVoiceSubsystem>())
		{
			Voice->PlayVoiceLine(Line);
		}
	}
}

void AGNThreat::SetState(EGNThreatState NewState)
{
	// The first call must always run the switch, even when it is a no-op
	// transition, because that is what applies the state's MaxWalkSpeed.
	if (bHasEnteredState && State == NewState)
	{
		return;
	}
	bHasEnteredState = true;
	State = NewState;
	StateTimer = 0.0f;
	FlashlightExposureTimer = 0.0f;

	// SetState is the single funnel for every transition, so one line here is
	// the complete record of which states were ever entered - which is what the
	// Charge/Grab investigation needed and did not have.
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"), GNThreatStateName(NewState));

	// Speak before the state-specific work below, so a cut on Attack is not
	// masked by the death path running to completion inside this same call.
	PlayStateVoiceCue();

	// The animation gets the same treatment, for the same reason, and this is
	// the fix for Grab. SetState(Attack) runs the entire death path before the
	// switch below: TriggerDeath (GNCharacter.cpp:564) calls
	// GM->NotifyPlayerDied (GNCharacter.cpp:601) -> FinishNight(false)
	// (GrandpaNightGameMode.cpp:138) -> SetThreatEnabled(false)
	// (GrandpaNightGameMode.cpp:189) -> SetActorHiddenInGame(true)
	// (GNThreat.cpp:148). Playing the sequence after the switch therefore handed
	// the lunge to an actor that had already been hidden in the same frame, so
	// the one-shot could never be rendered. Hoisting it beside the voice cue
	// puts every presentation channel ahead of the state-specific work.
	//
	// This does NOT un-hide the actor, and it must not pretend to: the hide is
	// the night-over contract, and un-hiding him is a presentation decision for
	// the Blueprint's OnAttackLunge, not something to fake here. What it does
	// guarantee is that the sequence resolves while the mesh is still visible
	// and still ticking, which is the precondition for the Blueprint
	// presentation to have anything to show. OnStateChanged still runs last, at
	// the bottom of this function, so the C++-before-Blueprint ordering holds.
	PlayAnimForState(NewState);

	switch (State)
	{
	case EGNThreatState::Wander:
		GetCharacterMovement()->MaxWalkSpeed = WanderSpeed;
		break;

	case EGNThreatState::Stalk:
		GetCharacterMovement()->MaxWalkSpeed = StalkSpeed;
		break;

	case EGNThreatState::Charge:
		GetCharacterMovement()->MaxWalkSpeed = ChargeSpeed;
		break;

	case EGNThreatState::Attack:
		// Terminal beat: the Blueprint layer plays the lunge/jumpscare.
		GetCharacterMovement()->StopMovementImmediately();
		OnAttackLunge();

		// The player's own death path runs FIRST and in full, before the
		// GameMode is told anything. SetState(Attack) is the single funnel both
		// kill routes pass through — the lethal beam at :737 and the proximity
		// check at :770 — so wiring the player here is what makes the death beat
		// reachable at all. Calling GM->NotifyPlayerDied() directly, as this
		// used to, ended the night while leaving bDead false: the player kept
		// walking, kept emitting footstep noise that drew Grandpa to a corpse,
		// and OnDeath() never fired, so GDD.md:45 had no hook to hang on.
		//
		// TriggerDeath() calls GM->NotifyPlayerDied() itself (GNCharacter.cpp:601),
		// so the call below is normally a no-op — GrandpasNightGameMode::
		// NotifyPlayerDied is guarded by bNotifiedDeath
		// (GrandpaNightGameMode.cpp:137) and OnNightFailed() cannot fire twice.
		// It is kept as the authority for the case where there is no player pawn
		// to resolve (a null GM->GetPlayerCharacter()).
		if (GM)
		{
			if (AGNCharacter* Player = GM->GetPlayerCharacter())
			{
				Player->TriggerDeath();
			}
			GM->NotifyPlayerDied();
		}
		break;

	case EGNThreatState::Retreat:
		GetCharacterMovement()->MaxWalkSpeed = StalkSpeed;
		OnScaredOff();
		break;
	}

	if (GM)
	{
		GM->NotifyThreatStateChanged(NewState);
	}

	OnStateChanged(NewState);
}

void AGNThreat::PlayAnimForState(EGNThreatState NewState)
{
	// State -> sequence, and whether that sequence loops.
	//
	// Wander/Stalk/Retreat are locomotion cycles and loop. Attack maps to Grab
	// (the lunge) because there is no separate Attack sequence imported - the
	// four assets on disk are Idle, Walk, Charge and Grab, and GDD.md pairs the
	// lunge with the grab. Grab is the ONLY non-looping request here, and it is
	// non-looping because it is the terminal beat.
	UAnimSequence* Sequence = nullptr;
	bool bLooping = true;

	switch (NewState)
	{
	case EGNThreatState::Wander:
		Sequence = AnimWander;
		bLooping = true;
		break;

	case EGNThreatState::Stalk:
		Sequence = AnimStalk;
		bLooping = true;
		break;

	case EGNThreatState::Charge:
		Sequence = AnimCharge;
		// LOOPS. This was false, and it is why Charge read as "the animation is
		// not playing": a non-looping single-node sequence stops advancing once
		// CurrentTime reaches GetPlayLength and leaves its last pose up
		// (AnimSingleNodeInstanceProxy.cpp:606-614 - "if it's not looping, just
		// set play to be false when reached to end"). Charge is a 12 s state
		// (GNThreat.cpp:810) and GDD.md:168 puts a 20-second chase in it, so a
		// ~45-frame sequence played once and then held its final frame for the
		// rest of the charge: Grandpa slid to the player frozen in the wind-up.
		bLooping = true;
		break;

	case EGNThreatState::Attack:
		Sequence = AnimAttack;
		bLooping = false;
		break;

	case EGNThreatState::Retreat:
		Sequence = AnimRetreat;
		bLooping = true;
		break;
	}

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat anim resolve state=%s seq=%s looping=%d"),
		GNThreatStateName(NewState),
		Sequence ? *Sequence->GetName() : TEXT("None"),
		bLooping ? 1 : 0);

	PlayAnim(Sequence, bLooping);
}

void AGNThreat::PlayAnim(UAnimSequence* NewAnimToPlay, bool bInLooping)
{
	// Named ThreatMesh, not Mesh: ACharacter already has a `Mesh` member and a
	// local of that name is a C4458 shadow, not a harmless convenience.
	USkeletalMeshComponent* ThreatMesh = GetMesh();
	if (!ThreatMesh)
	{
		return;
	}

	// Null is not an error - the per-state properties are only filled in once a
	// level assigns them - but it is the single most useful thing to report,
	// because a null resolve and a sequence that resolved and then failed to play
	// look identical from the outside. One warning naming whatever the mesh is
	// still holding separates the two, and it fires once per state change, not
	// per frame.
	if (!NewAnimToPlay)
	{
		const UAnimSequence* StillPlaying = GetCurrentAnimSequence();
		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] threat anim resolve=None, mesh keeps '%s'"),
			StillPlaying ? *StillPlaying->GetName() : TEXT("None"));
		return;
	}

	// PlayAnimation is the single-node path. It deliberately does NOT require an
	// AnimationBlueprint, and that is the point: this project has animClass=None
	// with animationMode=AnimationBlueprint and no AnimBlueprint asset on disk, so
	// an AnimInstance-based path has nothing to run against. Single-node mode
	// evaluates the sequence directly on the skeletal mesh.
	//
	// The mode MUST be switched first. With animationMode left as
	// EAnimationMode::AnimationBlueprint and animClass null, the component
	// evaluates an AnimInstance that does not exist and PlayAnimation is ignored -
	// which is precisely the "animToPlay=None, mode=AnimationBlueprint" symptom
	// that opened this investigation. Single-node is the only mode that needs no
	// AnimBlueprint.
	ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	ThreatMesh->PlayAnimation(NewAnimToPlay, bInLooping);

	// One line carries the whole chain, so `grep "\[GNLog\] threat anim"` in
	// Saved/Logs answers all three open questions at once: which sequence was
	// asked for and how long it is, which mode the mesh ended up in, and what
	// the single-node instance actually holds now that the call has returned.
	// The last field is the only one that proves playback rather than intent -
	// it is the same accessor GetCurrentAnimSequence() reports, so it cannot
	// disagree with the probe. mode is the raw EAnimationMode::Type value
	// (0 AnimationBlueprint, 1 AnimationSingleNode, 2 AnimationCustomMode);
	// it is printed numerically because EAnimationMode is a UENUM *namespace*
	// (SkeletalMeshComponent.h:186-196), not a reflected enum class, so the
	// UEnum::GetValueAsString path used for the state name does not apply to it.
	const UAnimSingleNodeInstance* SingleNodeInstance = ThreatMesh->GetSingleNodeInstance();
	const UAnimationAsset* LiveAsset = SingleNodeInstance ? SingleNodeInstance->GetAnimationAsset() : nullptr;
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat anim play '%s' looping=%d len=%.2fs mode=%d live='%s'"),
		*NewAnimToPlay->GetName(),
		bInLooping ? 1 : 0,
		NewAnimToPlay->GetPlayLength(),
		static_cast<int32>(ThreatMesh->GetAnimationMode()),
		LiveAsset ? *LiveAsset->GetName() : TEXT("None"));
}

UAnimSequence* AGNThreat::GetCurrentAnimSequence() const
{
	// CORRECTED 26.09. The previous implementation read
	// ThreatMesh->AnimationData.AnimToPlay and therefore reported None forever.
	// That was a MEASUREMENT bug, not a playback bug.
	//
	// Proof from the engine, UE 5.8.3 SkeletalMeshComponent.cpp:4278:
	//
	//   void USkeletalMeshComponent::PlayAnimation(UAnimationAsset* NewAnimToPlay, bool bLooping)
	//   {
	//       ...
	//       SetAnimationMode(EAnimationMode::AnimationSingleNode);
	//       SetAnimation(NewAnimToPlay);   <-- :4287
	//       Play(bLooping);
	//   }
	//
	//   void USkeletalMeshComponent::SetAnimation(UAnimationAsset* NewAnimToPlay)
	//   {
	//       UAnimSingleNodeInstance* SingleNodeInstance = GetSingleNodeInstance();
	//       if (SingleNodeInstance)
	//       {
	//           SingleNodeInstance->SetAnimationAsset(NewAnimToPlay, false);  <-- :4302
	//           ...
	//
	// PlayAnimation never writes AnimationData.AnimToPlay. It hands the asset to
	// the UAnimSingleNodeInstance, which stores it in CurrentAsset
	// (AnimSingleNodeInstance.h:34) and exposes it through GetAnimationAsset()
	// (AnimSingleNodeInstance.h:78). FSingleAnimationPlayData is the legacy
	// struct and is left untouched by this path, which is exactly why the probe
	// that opened this investigation read None while the walk cycle was in fact
	// playing.
	//
	// This is the accessor the engine itself uses, so it cannot drift again.
	const USkeletalMeshComponent* ThreatMesh = GetMesh();
	if (!ThreatMesh)
	{
		return nullptr;
	}

	const UAnimSingleNodeInstance* SingleNodeInstance = ThreatMesh->GetSingleNodeInstance();
	if (!SingleNodeInstance)
	{
		// No single-node instance means the mesh is not in AnimationSingleNode
		// mode, so there is deliberately no single sequence to report.
		return nullptr;
	}

	// Cast rather than returning the asset directly: the caller asked for a
	// sequence, and a montaged or blended setup could hold another asset type.
	return Cast<UAnimSequence>(SingleNodeInstance->GetAnimationAsset());
}

void AGNThreat::OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)
{
	if (!bEnabled || !IsValid(Actor))
	{
		return;
	}

	if (Stimulus.WasSuccessfullySensed())
	{
		// Stimulus.Strength IS the emitted loudness. The engine clamps it to
		// >= 0 and hands it over verbatim at AISense_Hearing.cpp:164-165
		// (FAIStimulus(*this, ClampedLoudness, ...)), so no conversion is needed.
		//
		// This line used to hard-code 1.0f, which severed the loudness axis
		// entirely: StalkHearingThreshold and ChargeHearingThreshold had nothing
		// to compare against and were dead, LastNoiseLoudness was write-only, and
		// a crouch step (0.2475) was indistinguishable from a sprint step (1.65).
		LastKnownNoiseLocation = Stimulus.StimulusLocation;
		LastNoiseLoudness = Stimulus.Strength;
		LastNoiseTime = GetWorld()->GetTimeSeconds();
		bHasNoiseLocation = true;

		// Both promotions are gated on real loudness now. A below-threshold noise
		// still refreshes the tracking above — if he is already Stalk he does hear
		// a crouch and will creep to it — it just does not promote him out of
		// Wander. That is GAMEPLAY_LOOP.md §3.5's table: crouch is heard but not
		// acted on, walk stalks, sprint charges.
		const bool bLoudEnoughToCharge = bChargeOnLoudNoise
			&& LastNoiseLoudness >= ChargeHearingThreshold;
		const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;

		if (bLoudEnoughToCharge
			&& (State == EGNThreatState::Wander || State == EGNThreatState::Stalk))
		{
			// A sprint is heard and answered in the same stimulus. This is the
			// only path to Charge from a live noise; the Stalk case below no
			// longer charges on silence alone.
			SetState(EGNThreatState::Charge);
		}
		else if (State == EGNThreatState::Wander && bLoudEnoughToStalk)
		{
			SetState(EGNThreatState::Stalk);
		}
		else if (State == EGNThreatState::Retreat
			&& StateTimer > RetreatDuration * 0.5f
			&& bLoudEnoughToStalk)
		{
			SetState(EGNThreatState::Stalk);
		}
	}
}

void AGNThreat::OnPlayerFlashlight(bool bOn, FVector PlayerLocation, FVector PlayerForward)
{
	// Beam logic is evaluated continuously in TransitionCheck using the
	// player's live state; the toggle event itself only wakes Grandpa up
	// if he is dormant between nights.
	if (bOn && State == EGNThreatState::Wander && bEnabled)
	{
		// A click in the dark is also a sound — give away a soft position.
		// Primes the target only; it never promotes him on its own and it
		// deliberately carries no loudness, because it is not a ReportNoiseEvent
		// and so never passed through the sense. LastNoiseLoudness is left alone
		// so the *next* real noise still decides whether he escalates.
		LastKnownNoiseLocation = PlayerLocation;
		LastNoiseTime = GetWorld()->GetTimeSeconds();
		bHasNoiseLocation = true;
	}
}

void AGNThreat::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!bEnabled)
	{
		return;
	}

	StateTimer += DeltaSeconds;

	UpdateMovement(DeltaSeconds);
	TransitionCheck(DeltaSeconds);
}

void AGNThreat::UpdateMovement(float DeltaSeconds)
{
	AAIController* AIC = Cast<AAIController>(GetController());
	if (!AIC)
	{
		return;
	}

	AGNCharacter* Player = GM ? GM->GetPlayerCharacter() : nullptr;
	const FVector MyLoc = GetActorLocation();

	// Read once for the whole switch. A path following component that is still
	// moving already has a request; handing it a fresh one every frame at 60 Hz
	// restarts the move each time, so the agent never actually arrives, never
	// stops, and an unreachable target pins it for the full state duration. That
	// is the same mechanism as the retreat bug already fixed below, and it was
	// still live in Stalk and Charge. Wander has always guarded on it; this is
	// that same guard, hoisted so all four moving states share it.
	const EPathFollowingStatus::Type PathStatus = AIC->GetPathFollowingComponent()->GetStatus();
	const bool bMoveIdle = (PathStatus == EPathFollowingStatus::Idle);

	switch (State)
	{
	case EGNThreatState::Wander:
	{
		// Meander between random points around the spawn anchor.
		if (!bMoveIdle)
		{
			break;
		}

		const FVector RandPoint = SpawnAnchor + FVector(
			RandStream.FRandRange(-WanderRadius, WanderRadius),
			RandStream.FRandRange(-WanderRadius, WanderRadius),
			0.0f);
		AIC->MoveToLocation(RandPoint, -1.0f);
		break;
	}

	case EGNThreatState::Stalk:
		// Creep toward the last heard noise, stop short — listen again. The
		// guard is what makes "stop short and listen" an actual beat: he commits
		// to one spot, walks it, and only picks a new one once he has arrived and
		// gone idle. Re-issuing every frame deleted that pause.
		if (bMoveIdle && bHasNoiseLocation)
		{
			AIC->MoveToLocation(LastKnownNoiseLocation, StalkAcceptanceRadius);
		}
		break;

	case EGNThreatState::Charge:
		// A charge is a commitment, so this guards on the same idle check: he
		// runs at the spot he last saw you and re-decides on arrival, rather than
		// teleporting his goal every frame. AttackDistance is the acceptance
		// radius, and the proximity kill in TransitionCheck fires at that same
		// distance, so a charge that reaches its destination ends the night.
		if (bMoveIdle && Player)
		{
			AIC->MoveToLocation(Player->GetActorLocation(), AttackDistance);
		}
		break;

	case EGNThreatState::Attack:
		// Terminal — the Blueprint lunge owns this beat.
		break;

	case EGNThreatState::Retreat:
	{
		// Back away from the light, toward the far side of the anchor.
		const FVector AwayFromPlayer = Player
			? (MyLoc - Player->GetActorLocation()).GetSafeNormal2D()
			: FVector(RandStream.FRandRange(-1, 1), RandStream.FRandRange(-1, 1), 0).GetSafeNormal();

		FVector Destination;
		if (FindRetreatDestination(MyLoc, AwayFromPlayer, Destination))
		{
			AIC->MoveToLocation(Destination, -1.0f);
		}
		// Otherwise issue nothing: the path following component keeps whatever
		// request it already had, instead of being handed a fresh hopeless one
		// and standing frozen in the player's face for the whole RetreatDuration.
		break;
	}
	}
}

bool AGNThreat::FindRetreatDestination(const FVector& MyLoc, const FVector& AwayDir, FVector& OutDestination)
{
	UNavigationSystemV1* NavSys = UNavigationSystemV1::GetCurrent(GetWorld());
	if (!NavSys)
	{
		return false;
	}

	// Off a 5 m tower deck the full request lands off every navmesh polygon, so
	// a single projection would fail and BUG-T2 would stand. Walk a ladder of
	// progressively closer requests instead: full, half, quarter.
	const float AttemptScales[] = { 1.0f, 0.5f, 0.25f };

	const FVector SnapExtent(RetreatNavSnapRadius, RetreatNavSnapRadius, RetreatNavSnapRadius);

	for (const float Scale : AttemptScales)
	{
		const FVector Desired = MyLoc + AwayDir * (RetreatDistance * Scale);
		FNavLocation Projected;

		if (NavSys->ProjectPointToNavigation(Desired, Projected, SnapExtent)
			// A projection that had to travel further than the snap radius landed
			// on a different island — usually the deck above. Reject it and keep
			// shortening rather than pathing off the edge.
			&& FVector::Dist(Projected.Location, Desired) <= RetreatNavSnapRadius)
		{
			OutDestination = Projected.Location;
			return true;
		}
	}

	return false;
}

void AGNThreat::TransitionCheck(float DeltaSeconds)
{
	AGNCharacter* Player = GM ? GM->GetPlayerCharacter() : nullptr;
	if (!Player || Player->IsDead())
	{
		return;
	}

	const FVector MyLoc = GetActorLocation();
	const FVector PlayerLoc = Player->GetActorLocation();
	const float DistToPlayer = FVector::Dist(MyLoc, PlayerLoc);
	const float VerticalDelta = FMath::Abs(MyLoc.Z - PlayerLoc.Z);

	// --- Flashlight dilemma (the FNAF4 core) ---
	if (Player->IsFlashlightOn())
	{
		// 3D aim test. This used to call GetSafeNormal2D() on both operands,
		// which zeroed Z and made the beam purely horizontal — on a vertical
		// level, standing on the deck above him with the light on was a scripted
		// instant kill, because FlashlightLethalRange (900) is more than twice the
		// 420 cm deck pitch and the horizontal bearing had nothing to do with
		// where the light was pointing. A 3D cone closes "looking sideways and
		// dying"; FlashlightVerticalLethalRange closes "deliberately aiming down
		// a shaft and dying", which is what the old 900 cm range still allows.
		const FVector ToGrandpa = (MyLoc - PlayerLoc).GetSafeNormal();
		const bool bInBeam = FVector::DotProduct(Player->GetActorForwardVector(), ToGrandpa) > FlashlightBeamDotThreshold
			&& DistToPlayer < Player->GetFlashlightRange();

		if (bInBeam)
		{
			FlashlightExposureTimer += DeltaSeconds;

			// Lethal = the legacy 3D sphere AND within the vertical extent. The
			// sphere already implies VerticalDelta <= FlashlightLethalRange, so at
			// the matching defaults of 900 this is exactly the old test.
			const bool bLethalRange = DistToPlayer <= FlashlightLethalRange
				&& VerticalDelta <= FlashlightVerticalLethalRange;

			if (bLethalRange)
			{
				// LIGHT IN HIS EYES UP CLOSE — instant death lunge.
				SetState(EGNThreatState::Attack);
				return;
			}
			if (FlashlightExposureTimer >= FlashlightScareTime)
			{
				// Beam at range: he shields his face and retreats.
				SetState(EGNThreatState::Retreat);
				return;
			}
		}
		else
		{
			FlashlightExposureTimer = FMath::Max(0.0f, FlashlightExposureTimer - DeltaSeconds);
		}
	}
	else
	{
		FlashlightExposureTimer = 0.0f;
	}

	// --- Proximity kill ---
	// Guarded on state on purpose. Ungated, this fired while he was fleeing, so
	// the flashlight that drove him off — the one thing that saved you — walked
	// you into him. The three hunting states are the only ones where closing to
	// AttackDistance means "he has you".
	const bool bCanKillByProximity =
		State == EGNThreatState::Wander
		|| State == EGNThreatState::Stalk
		|| State == EGNThreatState::Charge;

	if (bCanKillByProximity && DistToPlayer <= AttackDistance)
	{
		// He found you in the dark. Night over.
		SetState(EGNThreatState::Attack);
		return;
	}

	// --- State durations ---
	switch (State)
	{
	case EGNThreatState::Wander:
		if (StateTimer > 16.0f)
		{
			// Nothing heard for a while — Grandpa forgets and drifts.
			LastKnownNoiseLocation = FVector::ZeroVector;
			bHasNoiseLocation = false;
		}
		break;

	case EGNThreatState::Stalk:
		if (StateTimer > 14.0f)
		{
			// Stalking went cold. Give up, return to wandering.
			SetState(EGNThreatState::Wander);
		}
		else if (StateTimer > 2.0f
			&& GetWorld()->GetTimeSeconds() - LastNoiseTime > 3.0f
			&& bHasNoiseLocation
			// Charge must be earned by LOUDNESS, not by elapsed time. This branch
			// used to fire on silence alone — he would commit to a charge at a
			// noise that had already gone cold, 3 s after it stopped, which is the
			// opposite of the GDD's risk gradient. With the gate he only commits
			// when the last thing he heard was at least ChargeHearingThreshold
			// (a sprint, at 1.65). A crouch or a walk keeps him creeping.
			// bChargeOnLoudNoise = false restores the old time-only commit.
			&& (!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold))
		{
			// The noise stopped — he commits to the last heard spot.
			SetState(EGNThreatState::Charge);
		}
		break;

	case EGNThreatState::Charge:
		if (StateTimer > 12.0f)
		{
			SetState(EGNThreatState::Wander);
		}
		// Charge normally ends in Attack via the proximity check above.
		break;

	case EGNThreatState::Retreat:
		if (StateTimer >= RetreatDuration)
		{
			SetState(EGNThreatState::Wander);
		}
		break;

	case EGNThreatState::Attack:
		break;
	}
}
