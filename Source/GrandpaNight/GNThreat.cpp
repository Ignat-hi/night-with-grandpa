// Night with Grandpa — Grandpa AI implementation.

#include "GNThreat.h"

#include "Character/GNCharacter.h"
#include "GNGameUserSettings.h"
#include "GNLog.h"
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
// FFindFloorResult carries an FHitResult BY VALUE (CharacterMovementComponentAsync.h:57)
// and the floor probe below reads its ImpactPoint/Normal, which needs the complete
// struct. Character.h pulls in EngineTypes.h, which only FORWARD-declares FHitResult.
#include "Engine/HitResult.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
// For the v43 mesh swap in BeginPlay: LoadObject<USkeletalMesh>, and
// UPhysicsAsset::SkeletalBodySetups for the body-count read-back that proves the swap did
// not silently drop collision.
#include "Engine/SkeletalMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"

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

// --- Move request observability ------------------------------------------------
//
// All four MoveToLocation calls in UpdateMovement used to discard their return
// value, and that single omission is the most expensive silence in the project.
// MoveToLocation returns EPathFollowingRequestResult::Failed for an actor that
// starts off the navmesh AND for a goal that cannot be reached; neither case
// raises, warns, or asserts. PIE on 2026-09-29 logged exactly one clue —
// `threat nav projection FAILED ... snap_radius=200cm` from the GameMode's
// BeginPlay projection — and then every scripted chase ended
// `chase end ... outcome=Timeout ... threatState=Wander` with no line anywhere
// connecting the two. GrandpaNightGameMode.cpp:1318-1336 now says why, but it can only
// speak for its own projection, at its own moment, from its own call site: it
// cannot see a request that fails later, from mid-night, for a different reason.
// This block closes the gap at the point of failure so the line and the
// consequence are in the same sentence.

/** Fixed name per request outcome, for the same reason as GNThreatStateName
 *  above: a grep across sessions has to land on one string per outcome, and
 *  EPathFollowingRequestResult is a UENUM *namespace* of a plain `enum Type : int`
 *  (PathFollowingComponent.h:153-162), so there is no UEnum wrapper to ask. */
static const TCHAR* GNPathRequestResultName(EPathFollowingRequestResult::Type Result)
{
	switch (Result)
	{
	case EPathFollowingRequestResult::Failed:            return TEXT("Failed");
	case EPathFollowingRequestResult::AlreadyAtGoal:     return TEXT("AlreadyAtGoal");
	case EPathFollowingRequestResult::RequestSuccessful: return TEXT("RequestSuccessful");
	default:                                             return TEXT("Unknown");
	}
}

/** Fixed name per EPathFollowingStatus value — the third such table, and for the
 *  same two reasons as the two above.
 *
 *  WHY this one earns its place: GetMoveStatus() splits `result=Failed` into two
 *  entirely different defects. `Idle` means the component is holding no request
 *  at all, so the request that just failed never took and the agent is standing
 *  still by construction. `Moving`/`Waiting`/`Paused` means it IS holding one
 *  and refusing to act on it, so the request succeeded and the stall is
 *  downstream in path following or movement. Those need opposite investigations
 *  and print identically without this field.
 *
 *  It is a UENUM *namespace* of a plain `enum Type : int`
 *  (PathFollowingComponent.h:33-50), so like EPathFollowingRequestResult there is
 *  no UEnum wrapper to ask. Values: Idle 0, Waiting 1, Paused 2, Moving 3. */
static const TCHAR* GNPathFollowingStatusName(EPathFollowingStatus::Type Status)
{
	switch (Status)
	{
	case EPathFollowingStatus::Idle:    return TEXT("Idle");
	case EPathFollowingStatus::Waiting: return TEXT("Waiting");
	case EPathFollowingStatus::Paused:  return TEXT("Paused");
	case EPathFollowingStatus::Moving:  return TEXT("Moving");
	default:                            return TEXT("Unknown");
	}
}

/** Why the request came out the way it did, once BOTH endpoints have been
 *  tested against the navmesh. This taxonomy is the whole reason the line
 *  exists: `Failed` on its own cannot tell a level that fails to cover the
 *  actor from a target that is not on any polygon, and those two need opposite
 *  fixes — one is level placement, the other is the target. */
enum class EGNNavRequestCause : uint8
{
	Ok,
	AlreadyThere,
	ThreatOffNavmesh,
	GoalOffNavmesh,
	BothOffNavmesh,
	BothOnNavmeshNoPath,
	NoNavSystem,
};

/** Name plus the one sentence that tells the next session which file to open.
 *  A bare `result=Failed` is a symptom; these are causes with owners. */
static void GNNavRequestCauseText(EGNNavRequestCause Cause, const TCHAR*& OutName, const TCHAR*& OutAdvice)
{
	switch (Cause)
	{
	case EGNNavRequestCause::Ok:
		OutName = TEXT("ok");
		OutAdvice = TEXT("the path following component owns this move");
		break;
	case EGNNavRequestCause::AlreadyThere:
		OutName = TEXT("already-there");
		OutAdvice = TEXT("acceptance radius already satisfied, so nothing was requested");
		break;
	case EGNNavRequestCause::ThreatOffNavmesh:
		OutName = TEXT("threat-off-navmesh");
		OutAdvice = TEXT("the START is the fault: no path can start here, so every request from this position fails and he cannot move at all. Fix the level's NavMeshBoundsVolume or this actor's spawn transform - not the AI");
		break;
	case EGNNavRequestCause::GoalOffNavmesh:
		OutName = TEXT("goal-off-navmesh");
		OutAdvice = TEXT("the DESTINATION is the fault: no polygon under the goal, so start position is irrelevant. Fix what the goal is derived from (SpawnAnchor, the noise location, the player position)");
		break;
	case EGNNavRequestCause::BothOffNavmesh:
		OutName = TEXT("both-off-navmesh");
		OutAdvice = TEXT("neither endpoint has a polygon: the navmesh does not cover this part of the level at all, or was never built");
		break;
	case EGNNavRequestCause::BothOnNavmeshNoPath:
		OutName = TEXT("both-on-navmesh-but-no-path");
		OutAdvice = TEXT("both endpoints project, so this is disconnection rather than coverage: separate navmesh islands, a goal inside geometry the walkability filter rejects, or a stale bake");
		break;
	case EGNNavRequestCause::NoNavSystem:
	default:
		OutName = TEXT("no-navigation-system");
		OutAdvice = TEXT("this world has no UNavigationSystemV1 at all, so nothing can be projected or pathed");
		break;
	}
}

/** Probe radius for the three states that do not have a nav radius of their own
 *  (Wander, Stalk, Charge). 200 cm is not a guess: it is the same rung 0 the
 *  GameMode's projection ladder searches (GrandpaNightGameMode.cpp:1390-1391) and the
 *  same 200 the PIE line reported as `snap_radius=200cm`, so `threat_nav=off-mesh`
 *  here means exactly what `FAILED ... snap_radius=200cm` meant there. Deliberately
 *  a constant and not RetreatNavSnapRadius: that knob governs where a RETREAT
 *  destination is allowed to land (GNThreat.h:136-140), and a designer retuning
 *  the retreat snap must not silently redefine what "on the navmesh" means for
 *  Wander. */
static constexpr float GNNavProbeExtentCm = 200.0f;

/** VERTICAL bound on how far a projected move destination may travel in Z, and
 *  separately named so that retuning the horizontal reach above cannot move it.
 *
 *  ⛔ THE BUG THIS WAS WRITTEN FOR IS REFUTED BY THE ENGINE SOURCE, and the
 *  refutation is the reason this constant is split out rather than deleted.
 *  The claim was that a uniform 200 cm cube let a goal on a deck at z=520 project
 *  DOWN onto the ground floor under the querier, so the antagonist "arrived"
 *  500 cm below the player. That cannot happen. Two engine checks stop it, both
 *  measured on this engine tree:
 *
 *    DetourNavMeshQuery.cpp:1291    if (h > localExtents[1])
 *                                       continue;
 *    PImplRecastNavMesh.cpp:2013    && -ModifiedExtent.Z <= ClosestPointDelta.Z
 *                                        && ClosestPointDelta.Z <= ModifiedExtent.Z
 *
 *  `findNearestPoly2D` is "2D" in the sense that it SCORES candidates by
 *  horizontal distance - DetourNavMeshQuery.cpp:1288 `dtVdist2DSqr(referenceLocation,
 *  closestPtPoly)` - but it FILTERS them by the vertical extent at :1291, where
 *  `h = dtAbs(center[1] - closestPtPoly[1])` and Recast's Y axis is UE's Z. A
 *  polygon 520 cm below a goal at z=520 is 520 > 200, so it is skipped before it
 *  can be scored, `PolyRef` stays 0, and ProjectPointToNavMesh returns false.
 *  GNProjectMoveDestination already handles that: it returns false and the caller
 *  issues NO request at all.
 *
 *  So the 200 cm Z slab was already doing this job - by ACCIDENT, as the
 *  numerical coincidence of two independently chosen constants. Three things
 *  reopen the hole without anyone editing a line of this file:
 *
 *    1. RecastNavMesh.h:1287 `GetModifiedQueryExtent` ADDS
 *       `VerticalDeviationFromGroundCompensation` to Extent.Z. That is a config
 *       property (RecastNavMesh.h:986) whose stated purpose is "Value added to
 *       each search height to compensate for error between navmesh polys and
 *       walkable geometry". It is unset in DefaultEngine.ini, so it is 0.0f and
 *       the slab is exactly 200 - but setting it is the documented way to
 *       inflate the slab, and the inflation is invisible from here.
 *    2. GNNavProbeExtentCm was ONE constant for X, Y and Z, so raising the
 *       horizontal reach - which GNProjectMoveDestination's own comment records
 *       as a live, recurring need at 50/74/105/113 cm - would have raised the
 *       VERTICAL snap in lockstep and opened the cross-deck window on any level
 *       whose deck pitch is below the new value. L_TowerNight's is 400 cm.
 *    3. The engine's slab is a safety net, not this project's specification.
 *
 *  200 cm is the project's own number and not a round one chosen here:
 *  GNThreat.h:136-140 states the intent verbatim - "Deliberately tight so a
 *  projection grabs the floor of the deck he is standing on and not the deck
 *  above" - and RetreatNavSnapRadius ships at 200.0f, so this is the value the
 *  codebase already chose for exactly this predicate and has run in the field.
 *
 *  ⛔ NOT TIGHTENED TO AgentStepHeight, and the omission is deliberate. The
 *  configured step height is 45 cm (Config/DefaultEngine.ini:896,
 *  AgentStepHeight=45.000000) and 45 would be physically tighter, but NO
 *  measurement in this project bounds VERTICAL projection travel: the
 *  50/74/105/113 cm figures quoted above are horizontal. Tightening to 45 would
 *  be inventing a vertical number, which is the failure mode this project has
 *  been bitten by repeatedly. UNVERIFIED: the vertical erosion of the walkable
 *  surface on L_ParkNight and L_FactoryNight is unmeasured, so the first PIE
 *  run after this must still show Wander patrolling (walkable=1) and must still
 *  show goal_nav_travel in the 50-113 cm band. If it does not, this constant is
 *  what gets retuned - not the assertion. */
static constexpr float GNNavProbeVerticalSnapCm = 200.0f;

/** How long an IDENTICAL repeat of the same state may be folded into silence.
 *  2 s keeps a persistent fault visible for the whole night at ~30 lines a
 *  minute instead of 60 identical lines a second, which is the failure mode
 *  that makes a log unreadable exactly when it matters. The folded count is
 *  printed on the next line, so a continuous fault is self-reporting: it shows
 *  up as a rising number rather than as nothing. */
static constexpr float GNMoveRequestLogPeriod = 2.0f;

/** Slot for a state's rate-limit record, or INDEX_NONE for a state that issues no
 *  move request (Attack — the Blueprint lunge owns that beat). A switch rather
 *  than the enum's ordinal, for the same reason GNThreatStateName is one:
 *  reordering EGNThreatState must not silently repoint a slot. */
static int32 GNMoveGateIndex(EGNThreatState State)
{
	switch (State)
	{
	case EGNThreatState::Wander:  return 0;
	case EGNThreatState::Stalk:   return 1;
	case EGNThreatState::Charge:  return 2;
	case EGNThreatState::Retreat: return 3;
	default:                      return INDEX_NONE;
	}
}

/** Fixed size, no allocation, no eviction branch: the set of things worth
 *  rate-limiting here is exactly the four states that request a move, and it
 *  cannot grow without someone adding a state and meeting this array first. */
struct FGNNavRequestGate
{
	const AActor* Threat = nullptr;
	const UWorld* World = nullptr;
	float LastLogTime = -1.0f;
	uint32 Folded = 0;
};

static FGNNavRequestGate GNNavRequestGates[4];

/** Reports the outcome of one AAIController::MoveToLocation call AT the call.
 *
 *  Only observability: this reads state and writes a line. It issues no request,
 *  moves no actor, and cannot change whether Grandpa moves.
 *
 *  @param AcceptanceRadius echoes the radius the request was made with, because
 *         -1 (the "use the default" sentinel passed by Wander and Retreat) and a
 *         real number mean very different things and the log must not flatten them.
 *  @param NavProbeExtent the radius ProjectPointToNavigation is asked to search,
 *         so a reported on/off verdict carries the extent that produced it
 *         instead of looking like a property of the point. */
static void GNLogNavRequest(const AActor& Threat, EGNThreatState State,
	EPathFollowingRequestResult::Type Result, const FVector& Destination,
	float AcceptanceRadius, float NavProbeExtent)
{
	UWorld* const World = Threat.GetWorld();

	// Both endpoints against the same navmesh the request would have used. Two
	// projections is the entire diagnosis — see the taxonomy above. The bool
	// return is the authority; FNavLocation only supplies how far the projection
	// had to travel, which separates "already standing on a polygon" from
	// "snapped 180 cm onto one" and is what makes an off-mesh start legible.
	const FVector ProbeExtent(NavProbeExtent, NavProbeExtent, NavProbeExtent);
	const FVector ThreatLoc = Threat.GetActorLocation();

	UNavigationSystemV1* const NavSys = UNavigationSystemV1::GetCurrent(World);

	FNavLocation ThreatProjected;
	const bool bThreatOnMesh = (NavSys != nullptr)
		&& NavSys->ProjectPointToNavigation(ThreatLoc, ThreatProjected, ProbeExtent);
	const float ThreatTravel = bThreatOnMesh
		? FVector::Dist(ThreatLoc, ThreatProjected.Location)
		: 0.0f;

	FNavLocation GoalProjected;
	const bool bGoalOnMesh = (NavSys != nullptr)
		&& NavSys->ProjectPointToNavigation(Destination, GoalProjected, ProbeExtent);
	const float GoalTravel = bGoalOnMesh
		? FVector::Dist(Destination, GoalProjected.Location)
		: 0.0f;

	// Ordered so the two healthy results claim their cause before the failure
	// taxonomy looks at the mesh: a request that succeeded is `ok` regardless of
	// what the projections say, and folding a success into a mesh complaint
	// would be a lie.
	EGNNavRequestCause Cause = EGNNavRequestCause::Ok;
	if (!NavSys)
	{
		Cause = EGNNavRequestCause::NoNavSystem;
	}
	else if (Result == EPathFollowingRequestResult::AlreadyAtGoal)
	{
		Cause = EGNNavRequestCause::AlreadyThere;
	}
	else if (Result == EPathFollowingRequestResult::RequestSuccessful)
	{
		Cause = EGNNavRequestCause::Ok;
	}
	else if (!bThreatOnMesh && !bGoalOnMesh)
	{
		Cause = EGNNavRequestCause::BothOffNavmesh;
	}
	else if (!bThreatOnMesh)
	{
		Cause = EGNNavRequestCause::ThreatOffNavmesh;
	}
	else if (!bGoalOnMesh)
	{
		Cause = EGNNavRequestCause::GoalOffNavmesh;
	}
	else
	{
		Cause = EGNNavRequestCause::BothOnNavmeshNoPath;
	}

	const TCHAR* CauseName = nullptr;
	const TCHAR* CauseAdvice = nullptr;
	GNNavRequestCauseText(Cause, CauseName, CauseAdvice);

	const TCHAR* const ThreatNavText = (NavSys == nullptr) ? TEXT("no-navsystem")
		: (bThreatOnMesh ? TEXT("on-mesh") : TEXT("off-mesh"));
	const TCHAR* const GoalNavText = (NavSys == nullptr) ? TEXT("no-navsystem")
		: (bGoalOnMesh ? TEXT("on-mesh") : TEXT("off-mesh"));

	// World-keyed, and that is not paranoia. A PIE restart builds a NEW UWorld
	// while this static storage survives the process: keyed by actor alone,
	// night one spends the 2 s budget and night two is silent for the first two
	// seconds of a fault, which is precisely the "it worked yesterday" shape
	// that this line was added to end.
	const int32 Slot = GNMoveGateIndex(State);
	FGNNavRequestGate* const Gate = (Slot != INDEX_NONE) ? &GNNavRequestGates[Slot] : nullptr;
	const float Now = World ? World->GetTimeSeconds() : 0.0f;

	uint32 Folded = 0;
	if (Gate)
	{
		if (Gate->Threat == &Threat && Gate->World == World)
		{
			if ((Now - Gate->LastLogTime) < GNMoveRequestLogPeriod)
			{
				++Gate->Folded;
				return;
			}
			Folded = Gate->Folded;
		}

		Gate->Threat = &Threat;
		Gate->World = World;
		Gate->LastLogTime = Now;
		Gate->Folded = 0;
	}

	// Printed only when something was actually folded, so a clean night never
	// spends a field on a zero. The FString is held in a named local on purpose:
	// `*FString::Printf(...)` would return a pointer into a temporary that died
	// at the end of that statement, and the two UE_LOG calls below read it after.
	const FString FoldedString = (Folded > 0)
		? FString::Printf(TEXT(" folded_since_last_line=%u"), Folded)
		: FString();
	const TCHAR* const FoldedText = *FoldedString;

	// The verbosity token is pasted, not evaluated: UE_LOG expands to
	// UE_LOG_EXPAND_IS_FATAL_##Verbosity (LogMacros.h:101), so it cannot be an
	// expression and the two severities below are two call sites by necessity.
	// The format string is duplicated for the same reason and for a second one:
	// FMsg::Logf static_asserts that the format is a const TCHAR ARRAY
	// (LogMacros.h:72), so it cannot be hoisted into a local either. The two
	// copies stay identical UP TO the trailing %s: the Warning copy takes the
	// diagnostic tail built below and the Verbose copy does not, because that
	// tail is only ever non-empty for a failure. Everything before the last %s
	// is the same string in both and must stay that way, or a session's two
	// severities stop being comparable.
	//
	// Severity is the point of the split: only Failed is a Warning. AlreadyAtGoal
	// and RequestSuccessful are the AI working, and Wander alone issues requests
	// on every idle tick, so logging them at Log would bury the one line that
	// matters under the rhythm of a healthy patrol.
	//
	// --- the stall diagnostic ------------------------------------------------
	// This is the one measurement every previous attempt could not take, and the
	// reason it had to be C++ rather than another script: `-ExecutePythonScript`
	// does not tick the world between samples (world time read 0.0 before and
	// after a 3 s sleep) and the engine requests exit the moment the script
	// returns, so a script watched a frozen world and could never see him move
	// or not move. A C++ line at the moment of failure needs no such window.
	//
	// What is left open, and is the whole reason these fields exist: his capsule
	// bottom is reported at z=17.1 against a navmesh polygon at z=20, and nobody
	// has measured that 2.9 cm. A script reached the reachable subset live
	// (GetMoveStatus `IDLE`, has_pfc true, bWalkableFloor readable), but could
	// not sample the disagreement as a number over time. So print it as a number.
	//
	// Built ONLY for Failed and ONLY after the rate-limit gate above has let this
	// call through: a folded tick still costs exactly what it cost before, two
	// projections and a pointer compare, and a healthy night builds no FString at
	// all. This cannot move anything — it reads the controller, projects a
	// position, and writes one line. In particular it issues no request, sets no
	// movement flag, and touches no floor tolerance.
	FString DiagnosticText;
	// UNCONDITIONAL, AND THAT IS THE POINT. This block used to be gated on
	// `if (Result == EPathFollowingRequestResult::Failed)`, which made the whole
	// diagnostic structurally unreachable for this defect: the stall produced
	// SUCCESSFUL requests, so the one field that would have named the cause -
	// `capsule_bottom_z`, `bottom_vs_mesh`, `walkable`, `floor_normal_z` - could
	// never be built or printed. A diagnostic that only fires on the failure it
	// is meant to explain is not a diagnostic. It stays in its own scope because
	// it declares a dozen locals whose names would otherwise leak into the log
	// call below; only the gate is gone, not the structure.
	{
		// One pair of casts serves every read below. Threat is `const AActor&` and
		// a free function, so nothing on ACharacter/APawn is reachable without
		// them: GetController, GetNavAgentLocation, GetCharacterMovement and
		// GetCapsuleComponent are all members, not free functions.
		const APawn* const ThreatPawn = Cast<APawn>(&Threat);
		const ACharacter* const ThreatCharacter = Cast<ACharacter>(&Threat);

		// GetController lives on APawn (Pawn.h:264), not AActor — the controller
		// relationship is a pawn/AI concept. A pawn that is not AI-possessed has
		// none, and every controller-derived field below degrades to n/a rather
		// than to a fabricated 0.
		AAIController* const AIC = ThreatPawn
			? Cast<AAIController>(ThreatPawn->GetController())
			: nullptr;
		UPathFollowingComponent* const PFC = AIC
			? AIC->GetPathFollowingComponent()
			: nullptr;

		// Named, not the int, for the same reason the two tables above exist.
		const TCHAR* const MoveStatusText = AIC
			? GNPathFollowingStatusName(AIC->GetMoveStatus())
			: TEXT("no-controller");
		// 0/1 not true/false: a grep across sessions has to land on one token,
		// and `move=Idle partial=0` is what the eye scans for.
		const TCHAR* const PartialPathText = AIC
			? (AIC->HasPartialPath() ? TEXT("1") : TEXT("0"))
			: TEXT("n/a");

		// Three positions, deliberately NOT collapsed into one. ThreatLoc is the
		// actor origin (the capsule CENTRE for ACharacter). GetNavAgentLocation()
		// is the agent's own navigation reference — APawn.h:336 returns
		// GetActorLocation() - BaseEyeHeight, and BaseEyeHeight is 64 for a pawn
		// (Pawn.cpp:90), which is NOT the 98 half-height the constructor's
		// InitCapsuleSize call sets. So the two are 34 cm apart BY CONSTRUCTION
		// and their difference is not evidence of anything. What is evidence is
		// that value against the mesh: GetCurrentNavLocation() is the path
		// following
		// component's own projection of him onto a polygon, and printing it next
		// to the projection above is the comparison nobody has.
		//
		// GetCurrentNavLocation() does refresh a `mutable FNavLocation` cache
		// (PathFollowingComponent.h:746) and is therefore not a pure read — but
		// what it refreshes is a projection of where he already is. It moves
		// nothing, and calling it cannot make the stall better or worse.
		FNavLocation CurrentNav;
		if (PFC)
		{
			CurrentNav = PFC->GetCurrentNavLocation();
		}

		// Hoisted for the same reason as the capsule bottom: this is one of the two
		// numbers the line exists to compare, so it is read once. It is an inline
		// arithmetic expression (Pawn.h:336), not a query, so re-reading it could
		// not drift — but four call sites for one value is how a future edit ends
		// up printing two different quantities under the same field name.
		const FVector NavAgentLoc = ThreatPawn
			? ThreatPawn->GetNavAgentLocation()
			: FVector::ZeroVector;

		// FNavLocation default-constructs to the world origin, so printing
		// nav_mesh=(0.0,0.0,0.0) for "no component" would be indistinguishable
		// from a real projection onto the park gazebo. Say n/a instead of lying.
		const FString NavMeshText = PFC
			? FString::Printf(TEXT(" nav_mesh=(%.0f,%.0f,%.0f)"),
				CurrentNav.Location.X, CurrentNav.Location.Y, CurrentNav.Location.Z)
			: FString(TEXT(" nav_mesh=n/a"));
		const FString NavAgentText = ThreatPawn
			? FString::Printf(TEXT(" nav_agent=(%.0f,%.0f,%.0f)"),
				NavAgentLoc.X, NavAgentLoc.Y, NavAgentLoc.Z)
			: FString(TEXT(" nav_agent=n/a"));

		// The z=17.1-vs-z=20 disagreement, as a number rather than an inference.
		// %+.1f keeps the sign explicit: "below the mesh" and "above the mesh"
		// are opposite diagnoses and a bare magnitude hides which one happened.
		const UCapsuleComponent* const Capsule = ThreatCharacter
			? ThreatCharacter->GetCapsuleComponent()
			: nullptr;
		const UCharacterMovementComponent* const CharMove = ThreatCharacter
			? ThreatCharacter->GetCharacterMovement()
			: nullptr;

		// Named once and reused, because this is the number the whole line exists
		// for and reading it three times invites the three copies to drift.
		// GetComponentLocation() is the capsule ORIGIN, so subtracting the SCALED
		// half-height is what turns it into the bottom — the surface that has to
		// agree with the mesh, not the centre of the capsule 96 cm above it.
		const float CapsuleBottomZ = Capsule
			? (Capsule->GetComponentLocation().Z - Capsule->GetScaledCapsuleHalfHeight())
			: 0.0f;
		const FString BottomVsMeshText = (Capsule && PFC)
			? FString::Printf(TEXT(" capsule_bottom_z=%.1f bottom_vs_mesh=%+.1fcm"),
				CapsuleBottomZ, CapsuleBottomZ - CurrentNav.Location.Z)
			: FString(TEXT(" capsule_bottom_z=n/a bottom_vs_mesh=n/a"));

		// Same rule as nav_mesh above: a 0.0 printed for "could not measure"
		// would be read as "they agree exactly", which is the one conclusion this
		// line must never manufacture.
		const FString AgentVsMeshText = (PFC && ThreatPawn)
			? FString::Printf(TEXT(" agent_vs_mesh=%.1fcm"),
				FVector::Dist(NavAgentLoc, CurrentNav.Location))
			: FString(TEXT(" agent_vs_mesh=n/a"));

		// The floor, or the absence of one. bWalkableFloor is a 1-bit bitfield
		// (CharacterMovementComponentAsync.h:41) and a bitfield must not be
		// handed to a varargs %d — hence the explicit ternary, not the raw read.
		// IsWalkableFloor() would AND in bBlockingHit and hide the case that
		// matters most here: a real blocking hit whose normal the walkability
		// filter rejected. The two numbers that explain WHY it was rejected are
		// the impact point and the surface normal, so both go in.
		const FString FloorText = CharMove
			? FString::Printf(TEXT(" walkable=%d floor_impact_z=%.1f floor_normal_z=%.2f"),
				CharMove->CurrentFloor.bWalkableFloor ? 1 : 0,
				CharMove->CurrentFloor.HitResult.ImpactPoint.Z,
				CharMove->CurrentFloor.HitResult.Normal.Z)
			: FString(TEXT(" walkable=n/a floor_impact_z=n/a floor_normal_z=n/a"));

		DiagnosticText = FString::Printf(TEXT(" move=%s partial=%s actor=(%.0f,%.0f,%.0f)%s%s%s%s%s"),
			MoveStatusText, PartialPathText,
			ThreatLoc.X, ThreatLoc.Y, ThreatLoc.Z,
			*NavAgentText, *NavMeshText, *AgentVsMeshText,
			*FloorText, *BottomVsMeshText);
	}

	if (Result == EPathFollowingRequestResult::Failed)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] threat move request state=%s result=%s dest=(%.0f,%.0f,%.0f) ")
			TEXT("dist=%.0fcm accept=%.1fcm threat_nav=%s threat_nav_travel=%.0fcm ")
			TEXT("goal_nav=%s goal_nav_travel=%.0fcm probe=%.0fcm cause=%s — %s%s%s"),
			GNThreatStateName(State), GNPathRequestResultName(Result),
			Destination.X, Destination.Y, Destination.Z,
			FVector::Dist(ThreatLoc, Destination), AcceptanceRadius,
			ThreatNavText, ThreatTravel, GoalNavText, GoalTravel, NavProbeExtent,
			CauseName, CauseAdvice, FoldedText, *DiagnosticText);
	}
	else
	{
		// LOG, NOT VERBOSE, and it now carries the same diagnostic as the failure
		// branch. Two changes, one reason. Verbose meant a healthy request printed
		// nothing unless someone first raised the category by hand, so the default
		// run produced exactly ONE move-request line for a whole six-hour night and
		// looked like a machine that had stopped asking. And the stall this
		// instrument exists to catch is a SUCCESSFUL request that moves nobody, so
		// the failure branch would never have seen it even at Warning.
		//
		// A stationary agent is now the loudest thing in the log, which is
		// correct: a predator that is not moving is the bug.
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] threat move request state=%s result=%s dest=(%.0f,%.0f,%.0f) ")
			TEXT("dist=%.0fcm accept=%.1fcm threat_nav=%s threat_nav_travel=%.0fcm ")
			TEXT("goal_nav=%s goal_nav_travel=%.0fcm probe=%.0fcm cause=%s - %s%s%s"),
			GNThreatStateName(State), GNPathRequestResultName(Result),
			Destination.X, Destination.Y, Destination.Z,
			FVector::Dist(ThreatLoc, Destination), AcceptanceRadius,
			ThreatNavText, ThreatTravel, GoalNavText, GoalTravel, NavProbeExtent,
			CauseName, CauseAdvice, FoldedText, *DiagnosticText);
	}

}


/** Projects a move destination onto the navmesh BEFORE the request is made.
 *
 *  AAIController::MoveToLocation does not do this for us. AIController.h's
 *  bProjectDestinationToNavigation parameter defaults to FALSE, so the engine
 *  hands the raw point straight to the pathfinder, and the query it builds
 *  sets bRequireNavigableEndLocation(true) (NavigationSystemTypes.h:47). A
 *  random Wander point therefore has to land on a polygon by luck, and it
 *  usually does not: the walkable surface is eroded by the agent radius, with
 *  walkableRadius = ceil(AgentRadius / CellSize) = ceil(44/38) = 2 voxels x
 *  38 cm = 76 cm. Measured goals sat 50, 74, 105 and 113 cm outside it, which
 *  is exactly the goal_nav_travel range in the failure logs, and every one of
 *  those requests came back Failed.
 *
 *  GNNavProbeExtentCm is used deliberately instead of letting the engine do the
 *  projection. The engine projects with INVALID_NAVEXTENT, which
 *  NavigationSystem.cpp:2194 resolves to FNavDataConfig::DefaultQueryExtent, a
 *  hardcoded (50, 50, 250) from NavigationTypes.h:17-18. 50 cm of horizontal
 *  reach cannot reach a 105 cm goal, so flipping
 *  bProjectDestinationToNavigation=true is NOT sufficient: measured live in
 *  PIE it still returned Failed for 3 of 4 goals, while this projection
 *  returned RequestSuccessful for 4 of 4 (_staging/nav_proof_report.txt).
 *
 *  @return false when nothing was within reach, in which case the caller must
 *          issue NO request at all -- handing the path following component a
 *          hopeless request is the failure the Retreat branch already
 *          documents (see UpdateMovement). */

/** The nav-probe seams. Three numbers and one bool, all world-free.
 *
 *  ⛔ WHY A NAMESPACE AND NOT FRIENDS. The obvious door is an accessor struct in
 *  Tests/GNTestAccessors.h, which is what UpdateWanderAnimHysteresis and
 *  ReportNoise use. That file is not this change's to edit, and a friend of
 *  AGNThreat would need a GNThreat.h edit for a shipping-API door that only a
 *  test uses. A namespace-scope seam declared in one translation unit and
 *  forward-declared in the other needs no header at all: same module, same
 *  change, no public surface widened. That is the whole reason it is shaped this
 *  way, and the reason it is not a static.
 *
 *  NOTHING HERE IS STUBBED. QueryExtent returns the literal vector the shipping
 *  projection passes to ProjectPointToNavigation, and AcceptsProjection is the
 *  literal predicate that decides whether the result is used. If either stops
 *  being what the shipping path uses, this file and
 *  Tests/GNThreatPerceptionTests.cpp stop describing the same function - which
 *  is the failure the tests are there to catch. */
namespace GNThreatNavProbe
{
	/** The vertical snap budget, in cm. The one number a cross-floor projection
	 *  has to beat to be refused. Exposed so the test can assert it against the
	 *  project's own declared snap (RetreatNavSnapRadius) and against the level's
	 *  deck pitch, rather than letting it drift into a restated literal. */
	float VerticalSnapBudgetCm()
	{
		return GNNavProbeVerticalSnapCm;
	}

	/** The exact extent the shipping projection asks the nav system for.
	 *
	 *  NOT a cube. That is the whole of the decoupling: X and Y come from the
	 *  horizontal reach constant and Z comes from the vertical snap budget, so
	 *  the two can never be retuned as one. */
	FVector QueryExtent()
	{
		return FVector(GNNavProbeExtentCm, GNNavProbeExtentCm, GNNavProbeVerticalSnapCm);
	}

	/** Whether a projection that returned `Projected` for the goal `Desired` may
	 *  be used as a move destination.
	 *
	 *  HORIZONTAL travel is unbounded ON PURPOSE. It has to be: the walkable
	 *  surface is eroded by the agent radius (76 cm at 44 radius over a 38 cm
	 *  cell) and the measured goals sat 50, 74, 105 and 113 cm outside it, all
	 *  of them on the very floor the querier stands on. A rule that rejected on
	 *  horizontal travel would reintroduce the exact "Failed for 3 of 4 goals"
	 *  regression documented at GNProjectMoveDestination.
	 *
	 *  VERTICAL travel is the entire content of the rule, because a projection
	 *  that had to change floors is indistinguishable, to everything downstream,
	 *  from a projection that succeeded. FindRetreatDestination has applied this
	 *  same rejection since it shipped - it tests `FVector::Dist(Projected.Location,
	 *  Desired) <= RetreatNavSnapRadius` and its own comment says why: "A
	 *  projection that had to travel further than the snap radius landed on a
	 *  different island - usually the deck above." This is the three hunting
	 *  states - Wander, Stalk, Charge - finally getting that rule. */
	bool AcceptsProjection(const FVector& Desired, const FVector& Projected)
	{
		return FMath::Abs(Projected.Z - Desired.Z) <= GNNavProbeVerticalSnapCm;
	}
}

/** One rate-limited line per stall, saying which of the two refusals it was and
 *  how far the projection had to travel when it was refused off-floor.
 *
 *  ⛔ WHY THIS EXISTS AT ALL, because the bug it reports is SILENT. Before it,
 *  every refusal in GNProjectMoveDestination returned a bare false and the
 *  GNLogNavRequest call sat INSIDE the `if` that guards the request - so a
 *  querier that could not reach the player's floor emitted no line, issued no
 *  move, and simply stood there while the chase contact test counted the gap up
 *  to LoseDistanceCm. On L_TowerNight that reads from the outside as
 *  "CHASE_2 ended LosesHim", which is a gameplay outcome, when the actual cause
 *  was a refused projection. That confusion is the expensive part of this bug,
 *  and it is why the fix reports as well as refuses.
 *
 *  Reuses GNMoveRequestLogPeriod so it folds on the same terms as the request
 *  log: the folded count is printed on the next line, so a persistent refusal
 *  self-reports as a rising number instead of as silence. */
static void GNNoteNavSnapRefusal(const AActor& Threat, const FVector& Desired,
	float VerticalTravel, bool bProjectedOffFloor)
{
	// PER WORLD, not per process. These used to be plain process-wide statics, so
	// a refusal in the editor world (or in an earlier PIE/test world whose clock
	// had already run) folded the FIRST `nav snap refused` line of the next
	// world's run - the one line the instrument exists to print. That is the same
	// mistake case 6 in AGENTS.md section 3 names: the instrument reports silence
	// where there was a refusal. The sibling FGNNavRequestGate carries its world
	// per gate for the same reason.
	// The pointer comparison alone is not enough: a fresh UWorld can land on a
	// freed world's address, so a clock that moved BACKWARDS is treated as a new
	// world too and restarts the throttle.
	static const UWorld* LastWorld = nullptr;
	static float LastLogTime = -1.0f;
	static uint32 Folded = 0;

	const UWorld* const World = Threat.GetWorld();
	const float Now = World ? World->GetTimeSeconds() : 0.0f;
	const bool bNewWorld = (World != LastWorld) || (Now < LastLogTime);
	if (bNewWorld)
	{
		LastWorld = World;
		LastLogTime = -1.0f;
		Folded = 0;
	}
	// The first refusal in a world always prints, because that line is exactly
	// the one the old process-wide statics swallowed.
	if (!bNewWorld && Now - LastLogTime < GNMoveRequestLogPeriod)
	{
		++Folded;
		return;
	}
	LastLogTime = Now;

	UE_LOG(LogGNLog, Warning,
		TEXT("[GNLog] nav snap refused reason=%s desired_z=%.1f travel_z=%.1f "
			 "snap_cm=%.1f folded=%u"),
		bProjectedOffFloor ? TEXT("projected-off-floor") : TEXT("no-polygon-in-slab"),
		Desired.Z, VerticalTravel, GNNavProbeVerticalSnapCm, Folded);
	Folded = 0;
}

static bool GNProjectMoveDestination(const AActor& Threat, const FVector& Desired,
	FVector& OutDestination)
{
	UNavigationSystemV1* const NavSys = UNavigationSystemV1::GetCurrent(Threat.GetWorld());
	if (!NavSys)
	{
		return false;
	}

	// SPLIT EXTENTS, not a cube, and taken from the seam the test reads so the two
	// can never describe different functions. The horizontal reach this projection
	// needs and the vertical snap the tower must not cross are different quantities
	// with different failure modes; binding them to one constant is what let a
	// horizontal retune silently become a cross-floor one - see the note on
	// GNNavProbeVerticalSnapCm, case 2.
	FNavLocation Projected;
	if (!NavSys->ProjectPointToNavigation(Desired, Projected,
		GNThreatNavProbe::QueryExtent()))
	{
		// The engine refused: no polygon anywhere in the slab. Correct, and worth
		// one line, because it is indistinguishable at the call site from the case
		// below and the two have opposite gameplay meanings.
		GNNoteNavSnapRefusal(Threat, Desired, 0.0f, /*bProjectedOffFloor=*/false);
		return false;
	}

	// The engine accepted a projection. Verify it landed on the floor the goal
	// named. On today's engine this is redundant with the query's own Z filter,
	// and it stays anyway - see GNNavProbeVerticalSnapCm case 1 for the config
	// knob that would otherwise make it load-bearing without warning.
	if (!GNThreatNavProbe::AcceptsProjection(Desired, Projected.Location))
	{
		GNNoteNavSnapRefusal(Threat, Desired,
			Projected.Location.Z - Desired.Z, /*bProjectedOffFloor=*/true);
		return false;
	}

	OutDestination = Projected.Location;
	return true;
}


/** Yaw that lands the authored face on the actor's nose.  MEASURED - do not re-derive.
 *
 *  THE MEASUREMENT, and it is an orientation measurement, not a position one.
 *  _staging/build/face_azimuth_measure.py spawns a SkeletalMeshActor at IDENTITY transform
 *  carrying GN_Grandpa, so whatever frame SkeletalMeshComponent.get_bone_transform returns IS the
 *  rig frame and no frame assumption is needed.  It then reads each bone's ROTATION - its three
 *  local axes - which is the quantity a yaw claim needs and which a bone-position list can never
 *  supply, because a rotation about Z leaves a vertical spine vertical.
 *
 *  RESULT: the rig's face points at azimuth +90.000 deg in its own frame, from two independent
 *  routes that agree to 0.000 deg.
 *    ROUTE A  the Blender->UE map solved from 20 bone positions: the winner is a Y-MIRROR
 *             (x,y) -> (x,-y) at psi=0 with mean residual 0.00000 cm over 20 bones and a
 *             5.06e9x separation from the runner-up.  A rotation cannot fit this data at all -
 *             psi=0 keeps X but cannot flip Y, psi=+/-90 sends X to -Y - which is why an earlier
 *             rotation-only fit scattered across 306.87 deg and nearly read as a broken instrument.
 *             Blender's forward is -Y (foot_L's toes, head (10,-3,10) -> tail (10,-20,3)), so under
 *             that mirror -Y becomes +Y: +90.000 deg.
 *    ROUTE B  the rig's own bone axes, from orientation alone.  Every one of the 24 bones runs
 *             along its own local -Y (minimum purity 0.9999), and a design-tail route and a
 *             measured-child route agree 19/19.  The four forward-bearing bones - foot_L, foot_R
 *             (toes) and head, jaw (chin) - each read +90.000 deg, spread 0.000 deg.
 *  CONTROLS: pelvis->head 63.00 cm and pelvis->jaw 78.50 cm both match Blender exactly (0.00 cm
 *  delta), and both are rotation invariant, so they test the instrument rather than the idea.
 *
 *  WHY -90 AND NOT +90.  UE wants a character to face its own +X.  The rig faces +90, so the
 *  component must turn it by -90: 90 + (-90) = 0, which is his nose.  This is also the textbook
 *  Blender-import correction, for the same reason - a Blender character faces -Y and needs -90 of
 *  yaw in UE - which is why the sign error here was so easy to make and so cheap to miss.
 *
 *  WHY IT IS APPLIED IN BeginPlay AND ASSIGNED RATHER THAN COMPOSED.  Both facts are measured.
 *  Spawning the two actors side by side on this build:
 *      plain AGNThreat            CharacterMesh0 relative_rotation.yaw =  90.0
 *      BP_Threat_C instance       CharacterMesh0 relative_rotation.yaw = 180.0
 *  A Blueprint instance re-initialises its components from the Blueprint archetype AFTER the
 *  native constructor has run, so a relative rotation written in the constructor is discarded on
 *  BP_Threat - the one antagonist the game ever spawns.  The committed +90 therefore never reached
 *  the shipping actor: it produced 90 on a bare C++ actor and left BP_Threat_C on its authored
 *  180.  That is also why the pre-fix and post-fix face hunts are geometrically IDENTICAL at
 *  az 090/180/270 and differ only in exposure.
 *  BeginPlay runs after the construction script, so it is the first frame on which a write can
 *  stick.  And it writes an ABSOLUTE yaw instead of AddLocalRotation, which makes a second
 *  application a no-op rather than another +90 - the constructor's own comment reasoned that
 *  AddLocalRotation is not idempotent and so must not be re-applied, which was correct about the
 *  function and wrong about the fix: the problem was never the second call, it was that the first
 *  call did not survive.
 *
 *  MEASURED BEFORE THIS CHANGE, on BP_Threat_C: rel_yaw 180.0, so the face rendered at
 *  90 + 180 = 270 deg actor-local - 90 deg off his nose, on his right.  That is a defect, so the
 *  compensation is KEPT and its sign and mechanism CORRECTED; it is not reverted.
 */
static constexpr float GNFaceYawCompensationDeg = -90.0f;

/** Lands the mesh component's yaw on GNFaceYawCompensationDeg.  Safe with a null mesh.
 *
 *  ASSIGNS rather than composes, and keeps the authored pitch and roll.  Assignment is what makes
 *  this safe to call from a path that can run more than once.
 */
static void GNApplyFaceYawCompensation(AActor& Threat)
{
	// Named ThreatMesh for the reason ApplyEndoskeletonCollision names it: a local
	// called `Mesh` would be a C4458 shadow of ACharacter::Mesh.
	USkeletalMeshComponent* const ThreatMesh =
		Cast<USkeletalMeshComponent>(Threat.GetComponentByClass(USkeletalMeshComponent::StaticClass()));
	if (!ThreatMesh)
	{
		// LogGNLog, not LogTemp: this is the one diagnostic that says the face
		// compensation did not run, and the project's receipts capture by
		// category. A LogTemp line is invisible to them.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] threat face yaw SKIPPED: no USkeletalMeshComponent on %s"),
			*Threat.GetName());
		return;
	}

	const FRotator Authored = ThreatMesh->GetRelativeRotation();
	FRotator Corrected = Authored;
	Corrected.Yaw = GNFaceYawCompensationDeg;
	ThreatMesh->SetRelativeRotation(Corrected);
}


AGNThreat::AGNThreat()
{
	PrimaryActorTick.bCanEverTick = true;

	// 98, not 96: +4 cm of standing height (192 -> 196 cm), asked for 2026-11-23.
	//
	// This one number is the WHOLE height change, and it is the reason the mesh follows for
	// free. The mesh component's scale is derived at BeginPlay as
	//   TargetHeightCm = 2 * GetScaledCapsuleHalfHeight()      (the block below)
	//   Scale          = TargetHeightCm / MeshHeightCm          = 196 / 325.1 = 0.60289
	// so raising the capsule raises the RENDERED height by exactly the same amount, with the
	// feet still on the ground. The feet clause is the ORIGIN half of that derivation, and it
	// was wrong before RV07-F2: mapping the half-height alone matches the SPAN but not its
	// placement, because a mesh's bounds origin is not its pivot (v43's sits 9.48 cm above its
	// lowest point). The same BeginPlay block therefore also derives the component's relative
	// Z as -(Bounds.Origin.Z * Scale), which lands the scaled bottom on the capsule bottom at
	// any scale. Nothing about the mesh, its weights or the cloth bind is
	// touched -- the 325.1 cm asset is unchanged and the 0.5906 -> 0.60289 factor absorbs it.
	//
	// The scale is a COMPONENT scale, not an actor scale, so movement speed and the AI's turn
	// rates are unaffected; the collision extent and the rendered figure move together, which
	// is the whole point.
	GetCapsuleComponent()->InitCapsuleSize(44.0f, 98.0f);

	ApplyEndoskeletonCollision();

	// The face-yaw compensation is deliberately NOT applied here.  It used to be, and that was the
	// defect: a Blueprint instance re-initialises its components from the Blueprint archetype after
	// the native constructor runs, so this write was discarded on BP_Threat_C -- measured 180.0 on
	// the Blueprint instance against 90.0 on a bare AGNThreat.  It is applied in BeginPlay instead,
	// which is the first frame that runs after the construction script.  See
	// GNFaceYawCompensationDeg above for the measurement and the receipt.

	Perception = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT("Perception"));
	HearingConfig = CreateDefaultSubobject<UAISenseConfig_Hearing>(TEXT("HearingConfig"));
	// Reads the member rather than repeating the literal, so there is one source
	// of truth. NOTE: at constructor time this is still the C++ default — a
	// Blueprint's override does not exist yet. That is why BeginPlay re-applies
	// it; see the comment there.
	HearingConfig->HearingRange = HearingRange;
	HearingConfig->SetMaxAge(HearingMaxAge);

	// --- THE AFFILIATION GATE. This three-line block is the entire reason the
	// escalation ladder was dead at runtime, and it is here because of a DEFAULT,
	// not a bug in our thresholds.
	//
	// The chain, from the engine source:
	//
	//   AIPerceptionTypes.h:217-224  FAISenseAffiliationFilter declares all three
	//     of bDetectEnemies / bDetectNeutrals / bDetectFriendlies as
	//     `= false`. There is no initialiser that sets them true anywhere.
	//   AIPerceptionTypes.h:226  GetAsFlags() shifts each of those false bits into
	//     a uint8, so an untouched filter yields AffiliationFlags == 0.
	//   AISense_Hearing.cpp:42  the per-listener digest is built from
	//     `SenseConfig.DetectionByAffiliation.GetAsFlags()` - i.e. from the SENSE
	//     CONFIG's filter, not from the component's, which is why assigning this on
	//     the wrong object would have been a silent no-op.
	//   AISense_Hearing.cpp:157  every noise event then fails
	//     `ShouldSenseTeam(...) == false` and is `continue`d.
	//
	// So the sense was configured, registered and dominant, the player emitted
	// loudness through ReportNoiseEvent, and the engine threw all of it away one
	// line before our handler. A 360 s PIE night measured `threat state -> Wander`
	// exactly once and zero Stalk / zero Charge, with the loudness values all
	// present in the log (walk 0.5500 x2, sprint 1.6500) because emission and
	// discard are different code paths.
	//
	// WHY ALL THREE, AND NOT SetGenericTeamId:
	// With all three set, GetAsFlags() returns 1|2|4 == 7, which is exactly
	// DetectAllFlags() (AIPerceptionTypes.h:229). ShouldSenseTeam then
	// short-circuits on its FIRST clause, `AffiliationFlags == AllFlags`
	// (AIPerceptionTypes.h:234), and returns true without ever consulting a team
	// ID. Assigning a team would therefore be a no-op for this gate: with
	// FGenericTeamId::AttitudeSolverImpl unset, GetAttitude() returns Neutral
	// (GenericTeamAgentInterface.h:52), so NoTeam-vs-NoTeam would have passed a
	// bDetectNeutrals-only filter too - but it would depend on the absence of a
	// global attitude solver to keep working. AllFlags does not.
	//
	// SIGHT IS DELIBERATELY UNTOUCHED. GDD.md:74 - he hunts by sound and is nearly
	// blind (cataracts in both eyes). Nothing in this module configures
	// UAISenseConfig_Sight at all (zero references, measured), so there is no
	// sight channel for "detect all" to accidentally open: this filter governs
	// HEARING only.
	HearingConfig->DetectionByAffiliation.bDetectEnemies = true;
	HearingConfig->DetectionByAffiliation.bDetectNeutrals = true;
	HearingConfig->DetectionByAffiliation.bDetectFriendlies = true;

	Perception->ConfigureSense(*HearingConfig);
	Perception->bAutoActivate = true;
	// Hearing is Grandpa's world. Sight config intentionally absent.
	Perception->SetDominantSense(UAISense_Hearing::StaticClass());

	StimuliSource = CreateDefaultSubobject<UAIPerceptionStimuliSourceComponent>(TEXT("StimuliSource"));

	GetCharacterMovement()->MaxWalkSpeed = WanderSpeed;
	GetCharacterMovement()->bCanWalkOffLedges = false;
	GetCharacterMovement()->JumpZVelocity = 0.0f;

	// bAlwaysCheckFloor WAS TRIED HERE AND REVERTED. Recording it because the
	// reasoning behind it was correct and the instrument that disproved it is
	// still in this file.
	//
	// The stall is real and measured: the capsule settles with its bottom at
	// z ~ 17.3 while the navmesh polygon is at z = 20, and the diagnostic below
	// reports walkable=0 with floor_normal_z=-1.00 - a DOWNWARD-facing surface,
	// i.e. the underside of something, not the ground he is standing on. The
	// symptom of a character standing still on the ground while reporting
	// MOVEMENT 'Falling' is exactly what CharacterMovement does when it never
	// accepts a floor, and bAlwaysCheckFloor is documented as the remedy
	// (CharacterMovementComponent.h:1040-1046).
	//
	// IT MADE THINGS STRICTLY WORSE, and this is measured, not inferred. With the
	// flag set, a live PIE run had him fall out of the world: two samples four
	// seconds apart read z = -133,236 cm and z = -154,570 cm, a 21,333 cm drop in
	// four seconds and still accelerating, with the world-bounds check never
	// destroying him. Telporting him to genuinely open park - the same column the
	// player character stands on all night, with only SM_Ground_Park beneath, at
	// the correct standing height of 104 cm for a 96 cm half-capsule on that
	// mesh's z = 7.1 top - did not help: he was at z = -1,229 cm one second later
	// and z = -54,562 cm twelve seconds later. The player stood motionless at
	// z = 101.28 cm on that identical mesh throughout.
	//
	// So forcing the floor check is not the fix; it is a second, louder defect.
	// The pre-existing behaviour was bad but CONTAINED - stuck in place at
	// z = 113.3, never leaving the level (nav_patrol_report.txt) - and falling
	// out of the world is strictly worse than not moving, because the antagonist
	// is then gone from the night entirely.
	//
	// WHAT IS ACTUALLY WRONG, as far as it is now measured:
	//   * BP_Threat_C_0 is placed at the park origin, and (53,-106) sits UNDER
	//     both SM_Gazebo (world footprint +-395 cm, z 0..506) and SM_Carousel
	//     (+-387 cm, z 0..540). The player's column at (2100,-2100) has exactly
	//     ONE actor under it: SM_Ground_Park, top face z = 7.1 cm.
	//   * The navmesh is baked at z = 20 across the whole island while
	//     SM_Ground_Park's collision top is z = 7.1 cm. That 12.9 cm
	//     disagreement is between the Recast polygon and the surface the capsule
	//     actually stands on, and it is the number to explain next.
	//   * He is not the only thing at that column; nothing else is standing
	//     there, which is why only he is affected.
	//
	// The fix belongs to the spawn placement and to that Z disagreement, not to
	// a movement flag. The diagnostic above stays, because without it every one
	// of these facts was invisible.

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

	// THE PROFILE IS NAMED, AND THE NAME IS THE CONTRACT.
	//
	// This used to apply the engine's "PhysicsActor" profile and then narrow six
	// channels by hand. The table was right but the name was not: any write
	// through SetCollisionResponseToChannel calls InvalidateCollisionProfileName
	// (BodyInstance.cpp:565-567), so the component reported "Custom" - a name that
	// says nothing and is indistinguishable from any other ad-hoc table. The table
	// now lives in Config/DefaultEngine.ini as the profile "GN_Endoskeleton", and
	// this call is the only write on the success path.
	//
	// WHY THE COMPONENT PROFILE IS THE RIGHT LEVER FOR A SKELETAL MESH. The
	// per-bone body instances do not read this component's profile name; the
	// ENGINE intersects their response container with the component's at
	// filter-build time: FBodyInstance::BuildBodyFilterData takes
	// UseChannel = SkelMeshComp->GetCollisionObjectType() and
	// UseResponse = CreateMinContainer(body responses,
	// SkelMeshComp->BodyInstance.CollisionResponses) (BodyInstance.cpp:4816-4844;
	// CreateMinContainer is a per-channel FMath::Min, PhysUtils.cpp:249-257). The
	// generator's bodies are all-Block by default (FBodyInstance's ctor leaves
	// CollisionProfileName at Custom, BodyInstance.cpp:397, and the response
	// container defaults to all-Block, CollisionProfile.cpp:390), so the
	// component's table is what narrows them.
	//
	// The profile itself is PhysicsActor's semantics written down:
	// CollisionEnabled=QueryAndPhysics (the header note at GNThreat.h:518-530
	// explains why QueryOnly cannot obstruct), ObjectTypeName="PhysicsBody" (the
	// honest type for a physics-asset-driven mesh; the engine maps it onto every
	// limb body's filter at BodyInstance.cpp:4842), and the channels the profile
	// does not list (Vehicle, Destructible) stay at the engine default, ECR_Block
	// (FillProfileData starts every profile from the all-Block container,
	// CollisionProfile.cpp:676) - exactly where the old hand-written table left
	// them.
	//
	// WHY A FALLBACK AND NOT A HARD FAILURE. Deleting one ini line must not turn
	// the antagonist's collision off silently. With the name missing,
	// SetCollisionProfileName logs "COLLISION PROFILE [...] is not found" and
	// invalidates the name (BodyInstance.cpp:4511-4513), leaving the mesh on the
	// inherited "CharacterMesh" defaults - QueryOnly, Pawn=Ignore - which cannot
	// obstruct the player at all. So the fallback re-creates the measured table by
	// hand; the BeginPlay line then reads profile=Custom, which is the visible
	// receipt that this branch ran.
	static const FName GNEndoskeletonProfileName(TEXT("GN_Endoskeleton"));
	FCollisionResponseTemplate EndoTemplate;
	if (UCollisionProfile::Get()->GetProfileTemplate(GNEndoskeletonProfileName, EndoTemplate))
	{
		ThreatMesh->SetCollisionProfileName(GNEndoskeletonProfileName);
	}
	else
	{
		ThreatMesh->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);

		// The narrowed table, for the fallback path only. One interaction added,
		// none removed:
		//
		//   Pawn -> BLOCK is the entire point of this change. It is what makes a limb
		//   rod stop the player's R34/H82 capsule (GNCharacter.cpp:55) during a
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
		//   profile has no Camera override, BaseEngine.ini:3112), so the mesh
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
}

void AGNThreat::BeginPlay()
{
	Super::BeginPlay();

	// ============================================================================================
	// THE MESH SWAP TO v43. Read this before moving it, because the ORDER is load-bearing.
	// ============================================================================================
	// WHY v43. GN_Grandpa spends 466,490 of its 483,228 triangles in the top 20 cm of the head
	// (96.54%); v43 spends 15,960 (31.3%). At the jumpscare framing that is ~0.27 px per
	// triangle edge on the shipped mesh against ~1.48 on v43 -- and the two defects the extra
	// density was hiding are the jaw rod BISECTING the face and the mask reading as a flat
	// photo card. Both are on screen today. The density loss is not visible at that framing.
	//
	// WHY HERE, AND NOT AFTER ApplyEndoskeletonCollision(). SetSkeletalMesh() rebuilds the
	// component's physics from the MESH's PhysicsAsset and resets the body instance, so a swap
	// placed after the collision setup would discard the channel table that call just wrote.
	// This is the same class of ordering constraint as the re-apply itself (see below), and
	// it is why the seam sits between Super::BeginPlay() and ApplyEndoskeletonCollision().
	//
	// ⛔ AND WHY THE PHYSICS ASSET MUST ALREADY BE ON v43, WHICH IS WHY IT IS NOT DONE HERE.
	// ApplyEndoskeletonCollision() (below) is ONE named-profile write: SetCollisionProfileName.
	// The six-entry channel table is now the profile's config row. It creates NO bodies. v43
	// shipped with NO PhysicsAsset of its own -- MEASURED pre-swap: GN_Grandpa.mesh_physics_asset
	// = GN_Grandpa_PhysicsAsset, GN_Grandpa_v43.mesh_physics_asset = None, i.e. 2 bodies -> 0 --
	// so this swap taken alone would have removed the antagonist's collision with NO log line
	// and NO failing test, because nothing in the suite asserted a body count.
	// GN_Grandpa_PhysicsAsset was therefore assigned to v43 in the editor FIRST, and
	// NightWithGrandpa.Threat.MeshKeepsCollisionBodies is the gate that keeps it that way.
	// Both meshes share GN_Grandpa_Skeleton, so the asset assigns to v43 directly and its
	// pelvis/spine_03 bodies resolve against the same bone table.
	//
	// WHY A BeginPlay SWAP AND NOT A UPROPERTY. BP_Threat is a Blueprint asset that this lane
	// must not write (SHA256-pinned), and a default-property on the C++ class would be
	// overridden by the Blueprint's own mesh assignment the moment the BP child exists -- which
	// is precisely how the committed +90 yaw compensation failed to reach the shipping actor
	// (Research/face_yaw_verdict_2026-10-03.md:87-98). A BeginPlay write runs AFTER the
	// Blueprint's construction script, so it is the only seam that reaches BP_Threat_C.
	//
	// THE COST, STATED: it is invisible to an EDITOR-world capture, because BeginPlay does not
	// run there. The same trap is recorded at Research/face_yaw_verdict_2026-10-03.md:109-111.
	// Every acceptance capture for this change is PIE, without exception.
	//
	// ⛔ NOT THE -90 YAW COMPENSATION. That already lives in this actor and is already correct
	// for v43: measured on v43 itself, Route A +90.000 deg and Route B +90.000 deg from bone
	// orientation, agreement 0.000, spread 0.000, decisive
	// (_staging/build/face_azimuth_measure_GN_Grandpa_v43.json, verdict.route_*). The rig frame
	// lives on the shared GN_Grandpa_Skeleton, so both meshes measure identically and the
	// compensation transfers. It was measured rather than assumed, because v43's authored facing
	// had never been measured before this.
	//
	// THE GUARD. A soft pointer that is already set to v43 is left alone, so the swap cannot
	// double-apply if a designer sets the mesh in the Blueprint, and a second BeginPlay (PIE
	// restart) does not re-enter. It also logs, because a mesh swap that silently failed would
	// be indistinguishable from a mesh swap that worked.
	{
		static const TCHAR* const DesiredMeshPath =
			TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");
		USkeletalMeshComponent* const MeshComp = GetMesh();
		if (MeshComp == nullptr)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] threat mesh swap skipped: no mesh component"));
		}
		else if (MeshComp->GetSkeletalMeshAsset() != nullptr &&
			MeshComp->GetSkeletalMeshAsset()->GetPathName() == DesiredMeshPath)
		{
			// Already v43 -- either the Blueprint set it, or BeginPlay ran twice. Say so
			// rather than re-swapping, so the log distinguishes the two.
			UE_LOG(LogGNLog, Display,
				TEXT("[GNLog] threat mesh already v43, not swapping again"));
		}
		else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))
		{
			const FString Before = MeshComp->GetSkeletalMeshAsset()
				? MeshComp->GetSkeletalMeshAsset()->GetName() : TEXT("<none>");
			MeshComp->SetSkeletalMesh(V43);
			// The body count is read back HERE rather than assumed, because SetSkeletalMesh is
			// exactly the call that silently drops it. GetPhysicsAsset() is
			// SkinnedMeshComponent.h:2205 and the array is the public
			// UPhysicsAsset::SkeletalBodySetups (PhysicsAsset.h:213).
			const UPhysicsAsset* const After = MeshComp->GetPhysicsAsset();
			const int32 Bodies = After ? After->SkeletalBodySetups.Num() : 0;
			UE_LOG(LogGNLog, Display,
				TEXT("[GNLog] threat mesh swapped %s -> GN_Grandpa_v43; physics bodies now %d"),
				*Before, Bodies);
			if (Bodies == 0)
			{
				// ⛔ WARNING, NOT ERROR, AND THE SEVERITY IS LOAD-BEARING -- MEASURED.
				// This line was Error first. UE's automation framework fails a test that logs an
				// Error while it runs, so a per-actor Error here failed EVERY test that spawns
				// an AGNThreat -- measured 11 of them, including CapsuleSizes,
				// MeshBlocksPawnOnly, ProfileSurvivesBeginPlayReapply, five GNThreat.Anim tests
				// and WalkStalksAndSprintCharges. None of those is about physics: they were
				// failed by a stranger's log line, which is the same failure mode as an
				// over-broad assertion, only louder.
				//
				// The fault is ASSET-level, not actor-level: it is decided by which PhysicsAsset
				// v43 carries, and that has exactly one right owner --
				// NightWithGrandpa.GNThreat.Collision.GrandpaMeshesCarryPhysics, which asserts
				// it on the asset with no world and fails deterministically. This line stays as
				// the runtime receipt, and stays a Warning so it informs without commandeering
				// every test that happens to spawn a threat.
				UE_LOG(LogGNLog, Warning,
					TEXT("[GNLog] threat mesh swap left ZERO collision bodies. v43 has no "
						 "PhysicsAsset of its own; assign GN_Grandpa_PhysicsAsset to it or the "
						 "antagonist will pass through the player. Gated by "
						 "GNThreat.Collision.GrandpaMeshesCarryPhysics."));
			}
		}
		else
		{
			// Warning for the same reason as the zero-body line above: a per-actor Error fails
			// every unrelated test that spawns a threat. "v43 does not load" is also caught
			// deterministically by GrandpaMeshesCarryPhysics, which loads this exact path.
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] threat mesh swap could not load %s; staying on %s"),
				DesiredMeshPath,
				MeshComp->GetSkeletalMeshAsset() ? *MeshComp->GetSkeletalMeshAsset()->GetName()
												  : TEXT("<none>"));
		}	}

	// THE MESH IS 1.70x TOO BIG, AND THAT IS AN ASSET DEFECT MEASURED IN FOUR PLACES.
	//
	// w94 reimported this rig to remove a 100x metre->cm bake (626d964) and the
	// reimport landed at the wrong size. Measured 2026-11-08 by loading the assets
	// and reading USkeletalMesh::GetBounds() (receipt _staging/w95_mesh_cmp.json):
	//   GN_Grandpa_v43   BoxExtent.Z 162.554 -> 325.1 cm tall, Bounds.Origin.Z 172.03
	//   GN_Grandpa       BoxExtent.Z  95.830 -> 191.7 cm tall   (same character)
	//   the FBX          authored for 187.6 cm (Research/w94_anim_fix_2026-11-07.md)
	//   THIS ACTOR       InitCapsuleSize(44, 98) -> 196 cm       (constructor)
	// Actor and component scale at runtime were both 1.0, so nothing compensated.
	// In PIE the result was a figure whose head sat above a 300 cm frame aimed at
	// his chest, and a jumpscare that framed his shins rather than his face.
	//
	// SO THE CORRECTION IS DERIVED, NEVER TYPED, AND IT HAS TWO HALVES. The factor is
	// recomputed from the asset's own bounds against this actor's capsule height, which
	// buys two things a hard-coded 0.59 cannot:
	//   * it repairs the asset that ships today (325.1 -> 196) without carrying a
	//     constant that would silently shrink a correct one, and
	//   * if the asset is ever reimported at the right size the factor becomes 1.0
	//     on its own instead of turning a 1.9 m antagonist into a 1.1 m one.
	// The half that was missing until RV07-F2: matching the SPAN is not the same as
	// landing the span. The bounds origin is not the pivot - v43's sits 172.03 cm up
	// its own axis, 9.48 cm above the mesh's lowest point - so with the component at
	// the authored -96 and only the scale written, the rendered Z span was
	// [-90.28, +105.72] against the 196 cm capsule's [-98, +98]: the whole body floated
	// 7.72 cm, feet off the floor and head above the collision top. The Z offset is
	// therefore derived too:
	//   RelZ = -(Bounds.Origin.Z * Scale) = -(172.03 * 0.60289) = -103.715
	// which puts the scaled bottom at -Scale*Extent.Z (the capsule bottom) and the top
	// at +Scale*Extent.Z (the capsule top) for any asset and any capsule size, including
	// a correct reimport at scale 1.0 (RelZ = -origin, bottom = -extent). X and Y are
	// left exactly as authored: there is no second measurement to derive them from.
	// Scale lives on the COMPONENT, not the actor: scaling the actor would scale the
	// capsule and the movement speed with it, and 196 cm of collision is correct.
	// Gated by NightWithGrandpa.GNThreat.Mesh.RenderedHeightMatchesTheCapsule, which
	// is proven load-bearing by deleting this block. That test checks the SPAN only;
	// the placement half has no assertion (RV07-F2) and is a render-gate item.
	{
		USkeletalMeshComponent* const MeshComp = GetMesh();
		const USkeletalMesh* const MeshAsset = MeshComp ? MeshComp->GetSkeletalMeshAsset() : nullptr;
		const UCapsuleComponent* const Capsule = GetCapsuleComponent();
		if (MeshComp != nullptr && MeshAsset != nullptr && Capsule != nullptr)
		{
			const FBoxSphereBounds MeshBounds = MeshAsset->GetBounds();
			const double MeshHeightCm = 2.0 * MeshBounds.BoxExtent.Z;
			const double TargetHeightCm = 2.0 * Capsule->GetScaledCapsuleHalfHeight();
			if (MeshHeightCm > 1.0 && TargetHeightCm > 1.0)
			{
				const double Scale = TargetHeightCm / MeshHeightCm;
				MeshComp->SetRelativeScale3D(FVector(Scale));

				const FVector AuthoredRel = MeshComp->GetRelativeLocation();
				const double RelZ = -MeshBounds.Origin.Z * Scale;
				MeshComp->SetRelativeLocation(FVector(AuthoredRel.X, AuthoredRel.Y, RelZ));

				UE_LOG(LogGNLog, Display,
					TEXT("[GNLog] threat mesh scale %.4f: mesh %.1f cm -> capsule %.1f cm, "
						 "origin_z %.2f -> rel_z %.2f"),
					Scale, MeshHeightCm, TargetHeightCm, MeshBounds.Origin.Z, RelZ);
			}
		}
	}

	// Re-apply the endoskeleton collision here, and the reason is MECHANICAL, not
	// symmetry with the hearing re-apply further down.
	//
	// In a constructor, UPrimitiveComponent::SetCollisionProfileName only records
	// the name: it takes the ThreadContext.ConstructedObject == this branch and
	// calls SetCollisionProfileNameDeferred (PrimitiveComponentPhysics.cpp:1402-
	// 1407). UPrimitiveComponent::PostInitProperties then calls
	// ApplyDeferredCollisionProfileName (PrimitiveComponent.cpp:1808-1814), which
	// runs SetCollisionProfileName -> LoadProfileData and reads the table out of
	// the profile (BodyInstance.cpp:683-690, :699-718, :4487-4547). So the NAMED
	// profile is carried by the class default object without this call - the
	// headless test asserts exactly that - but the FALLBACK path's six channel
	// writes are exactly what that deferred re-read would discard, and a Blueprint
	// construction script can clobber either path. This call is what actually
	// lands the table on every instance.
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
	//   [GNLog] threat collision profile=GN_Endoskeleton enabled=3 objectType=5
	//          pawn=2 worldStatic=0 physicsBody=0
	// profile=Custom here means Config/DefaultEngine.ini's GN_Endoskeleton row was
	// not found and the hand-written fallback in ApplyEndoskeletonCollision ran.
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

	// APPLY, then read back.  BeginPlay is the first point at which this write can survive: a
	// Blueprint construction script on BP_Threat has already run by now, and that script (or the
	// archetype) is what silently discarded the constructor's version.
	//
	// `grep "\[GNLog\] threat face yaw"` in Saved/Logs is the receipt, and it reads the component
	// back rather than echoing the constant.  Expected line on a healthy spawn:
	//   [GNLog] threat face yaw applied=1 rel_yaw=-90.000
	// rel_yaw 180 means BP_Threat's authored 180 came back, i.e. something after BeginPlay
	// re-applied the archetype; anything else means the yaw did not land.
	if (USkeletalMeshComponent* const FaceMesh = GetMesh())
	{
		GNApplyFaceYawCompensation(*this);

		const FRotator RelRot = FaceMesh->GetRelativeRotation();
		const float RelYaw = RelRot.Yaw;
		// Wrapped to [-180,180) before comparing, so a stored 270 is not read as a failure
		// when it is the same rotation as -90.
		float WrappedYaw = FMath::Fmod(RelYaw + 180.0f, 360.0f);
		if (WrappedYaw < 0.0f)
		{
			WrappedYaw += 360.0f;
		}
		WrappedYaw -= 180.0f;

		// KINDA_NUMERIC, not Epsilon: the expected value is written to a float
		// property and read back through a rotator, so exact equality is the wrong
		// question. 0.5 deg is far tighter than the 90 deg error this is detecting
		// and far looser than float rounding.
		const bool bApplied = FMath::Abs(WrappedYaw - GNFaceYawCompensationDeg) < 0.5f;
		UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat face yaw applied=%d rel_yaw=%.3f"),
			bApplied ? 1 : 0, RelYaw);
		if (!bApplied)
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] threat face yaw LOST: mesh rel_yaw=%.3f, expected %.1f. ")
				TEXT("Something after BeginPlay overwrote the SkeletalMesh component's relative ")
				TEXT("rotation - the face will render 90 deg off his nose."),
				RelYaw, GNFaceYawCompensationDeg);
		}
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
		// Idle, because this is now the STANDSTILL row. Wander plays the walk
		// cycle whenever he is actually patrolling - see UpdateMovement, which
		// switches between the two off the path following component's status.
		AnimWander = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"));
	}
	if (!AnimPatrol)
	{
		// The patrol gait. Same asset as Stalk and Retreat, deliberately: there is
		// one walk cycle on disk and three states that need it, which is also what
		// the walk pins in the design say (Wander/Stalk/Retreat -> Walk).
		AnimPatrol = ResolveDefault(TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"));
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

	// Difficulty + phase, BEFORE the first SetState so the very first state's
	// speed is the resolved one, and before the hearing re-apply below so the
	// perception digest is rebuilt from the resolved range (that block's own
	// comment explains why ConfigureSense has to be re-issued at all).
	ApplyDifficultyProfile();

	// The START STATE comes from the phase row, not from a literal. Wander for
	// Phases 1-3 (the shipped behaviour, so Normal on the Park is a no-op) and
	// Retreat for Phase 4 — AI_TUNING §D.3's "retreat-looping at the door". A
	// literal here would leave FGNDifficultyPhaseEscalation::StartState with no
	// consumer, which is the decorative-field shape this project keeps finding.
	SetState(AppliedStartState);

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

	// MaxAge gets the same re-apply for the same reason, and it is a difficulty
	// field (Preset.HearingMaxAgeSeconds): the constructor wrote it from the CDO
	// default, which is the Normal value, so without this line a harder preset's
	// shorter memory would be stored in `HearingMaxAge` and never reach the
	// sense. SetMaxAge is the AISenseConfig setter (AISenseConfig.h:48-49); the
	// following ConfigureSense carries it into the digest.
	HearingConfig->SetMaxAge(HearingMaxAge);

	// The affiliation filter, for exactly the reason HearingRange is re-applied
	// here and not only in the constructor: BP_Threat is written onto the
	// instance AFTER the native constructor, so a Blueprint that carried the
	// engine's default all-false filter would silently restore it. The filter is
	// baked into the digest at AISense_Hearing.cpp:42 and the ConfigureSense below
	// rebuilds that digest through OnListenerConfigUpdated
	// (AIPerceptionComponent.cpp:154), so it has to be re-issued in the same place.
	// Full derivation of why these three flags are false by default is on the
	// constructor block above.
	HearingConfig->DetectionByAffiliation.bDetectEnemies = true;
	HearingConfig->DetectionByAffiliation.bDetectNeutrals = true;
	HearingConfig->DetectionByAffiliation.bDetectFriendlies = true;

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

EGNSceneId AGNThreat::ResolveSceneFromWorld() const
{
	// The level name is the only phase signal that exists in BOTH the editor and
	// a packaged build. There is no GameMode at runtime on this project, and the
	// cutscene endpoint already keys its three-way level mapping off exactly this
	// string (GNCutsceneEndpoint.cpp:164-185), so the two cannot drift.
	//
	// The name-to-phase mapping itself lives in UGNDifficultyProfile so this is
	// not a third hand-written copy of it; the PIE-prefix and package-path
	// normalisation is documented there.
	const UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		return EGNSceneId::ParkNight;
	}
	return UGNDifficultyProfile::SceneFromMapName(World->GetMapName());
}

void AGNThreat::ApplyDifficultyProfile()
{
	// BeginPlay's entry point: hand the resolution whatever the process has.
	// GetGNSettings() is null-guarded at the source (GNGameUserSettings.cpp:827-844,
	// the GEngine check at :838) because UGameUserSettings::GetGameUserSettings()
	// dereferences GEngine unconditionally (GameUserSettings.cpp:1123-1126), so
	// this call is safe in a commandlet and in a headless fixture as well as in
	// the game.
	ApplyDifficultyProfile(UGNGameUserSettings::GetGNSettings());
}

void AGNThreat::ApplyDifficultyProfile(const UGNGameUserSettings* Settings)
{
	// ------------------------------------------------------------------
	// Which preset? The settings object owns the selection; the table owns the
	// default. Both halves are named here and neither is a literal in the branch.
	// ------------------------------------------------------------------
	// UGNGameUserSettings::DifficultyPreset is the persisted choice and the only
	// writer of it is SetDifficultyPreset (which clamps). When no settings object
	// exists — commandlet, dedicated server, headless fixture — the documented
	// default applies, and that is Normal: the shipped night, so an environment
	// that never chose a difficulty gets the game as it always was.
	const EGNDifficulty Difficulty = (Settings != nullptr)
		? Settings->GetDifficultyPreset()
		: UGNDifficultyProfile::GetDefaultDifficulty();

	ApplyDifficultyValues(Difficulty, ResolveSceneFromWorld());
}

void AGNThreat::ApplyDifficultyValues(EGNDifficulty Difficulty, EGNSceneId Scene)
{
	AppliedDifficulty = Difficulty;
	AppliedScene = Scene;

	const FGNDifficultyPreset& Preset = UGNDifficultyProfile::GetPresetRef(Difficulty);
	// The phase row's sixth field — the state the phase opens in. It is not a
	// multiplier, so it is carried rather than applied: BeginPlay enters it.
	AppliedStartState = UGNDifficultyProfile::GetPhaseEscalationRef(Scene).StartState;

	// ------------------------------------------------------------------
	// The phase row scales exactly five axes (AI_TUNING.md §D.2); the preset's
	// thresholds and timers move by difficulty only. Every value below is
	// written from the TABLE, never read back from the member it wrote, so a
	// second call cannot compound a multiplier.
	// ------------------------------------------------------------------
	// Perception
	StalkHearingThreshold = Preset.StalkHearingThreshold;
	ChargeHearingThreshold = Preset.ChargeHearingThreshold;
	HearingRange = UGNDifficultyProfile::ScaleHearingRange(AppliedScene, Preset.HearingRangeCm);
	HearingMaxAge = Preset.HearingMaxAgeSeconds;

	// Movement (the phase speed scale applies to all three)
	WanderSpeed = UGNDifficultyProfile::ScaleSpeed(AppliedScene, Preset.WanderSpeedCmPerSec);
	StalkSpeed = UGNDifficultyProfile::ScaleSpeed(AppliedScene, Preset.StalkSpeedCmPerSec);
	ChargeSpeed = UGNDifficultyProfile::ScaleSpeed(AppliedScene, Preset.ChargeSpeedCmPerSec);

	// Radii
	AttackDistance = UGNDifficultyProfile::ScaleAttackDistance(AppliedScene, Preset.AttackDistanceCm);
	StalkAcceptanceRadius = Preset.StalkAcceptanceRadiusCm;
	WanderRadius = UGNDifficultyProfile::ScaleWanderRadius(AppliedScene, Preset.WanderRadiusCm);
	RetreatDistance = Preset.RetreatDistanceCm;

	// Flashlight
	FlashlightLethalRange = Preset.FlashlightLethalRangeCm;
	FlashlightVerticalLethalRange = Preset.FlashlightVerticalLethalRangeCm;
	FlashlightBeamDotThreshold = Preset.FlashlightBeamDotThreshold;
	FlashlightScareTime = UGNDifficultyProfile::ScaleFlashlightScareTime(
		AppliedScene, Preset.FlashlightScareTimeSeconds);

	// Timers
	RetreatDuration = Preset.RetreatDurationSeconds;
	WanderForgetTime = Preset.WanderForgetTimeSeconds;
	StalkGiveUpTime = Preset.StalkGiveUpTimeSeconds;
	StalkCommitDelay = Preset.StalkCommitDelaySeconds;
	NoiseSilenceWindow = Preset.NoiseSilenceWindowSeconds;
	ChargeTimeout = Preset.ChargeTimeoutSeconds;

	// One line, so a PIE run and a packaged run both say which row was applied
	// and at what phase — the same reason every other resolution in this file
	// logs. `[GNLog]` and not LogTemp: the project's receipts capture by
	// category and a LogTemp line is invisible to them.
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] threat difficulty preset=%s phase=%d speed=%.1f hearing=%.1f attack=%.1f scare=%.2f wander_radius=%.1f"),
		*UGNDifficultyProfile::GetPresetId(Difficulty).ToString(),
		static_cast<int32>(AppliedScene),
		ChargeSpeed, HearingRange, AttackDistance, FlashlightScareTime, WanderRadius);

	// The hearing config is NOT touched here. BeginPlay re-applies it from the
	// resolved HearingRange and HearingMaxAge in the block below this call, and
	// ConfigureSense rebuilds the sense digest there; re-issuing it twice in one
	// BeginPlay would be the duplicated-ownership shape this project keeps
	// finding. A caller that reaches this function AFTER BeginPlay (a test
	// driving a preset switch) has to re-apply the sense itself — which is why
	// the consumer seam for that case is the UPROPERTY, not this function.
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

void AGNThreat::BeginStagedHold(const FVector& MarkLocation, float FaceYawDeg)
{
	// See the header for why this is not SetThreatEnabled and not SetState.
	// bEnabled stays TRUE on purpose: hiding the actor would also stop the cloth
	// and the anim, and the pose is the whole point of the hold.
	bStagedHold = true;
	StagedMark = MarkLocation;
	StagedYaw = FaceYawDeg;

	// The two AI levers SetThreatEnabled uses when disabling, minus the hide.
	// Deactivate is NOT the state suspension on its own -
	// OnPerceptionUpdated guards on bStagedHold for that - but it keeps any real
	// hearing stimulus from being filed while the pose is held.
	if (Perception)
	{
		Perception->Deactivate();
	}

	if (AAIController* AIC = Cast<AAIController>(GetController()))
	{
		if (UPathFollowingComponent* PFC = AIC->GetPathFollowingComponent())
		{
			PFC->PauseMove();
		}
	}

	// Dead stop before the teleport, so no carried velocity or in-flight path
	// resumes when the hold is released and drags him off the mark.
	GetCharacterMovement()->StopMovementImmediately();

	// TeleportPhysics, the same form the GameMode's own threat projection uses
	// (GrandpaNightGameMode.cpp:1643-1652): the mark is the actor
	// (capsule-centre) location, not a floor point.
	SetActorLocation(StagedMark, /*bSweep=*/false, /*OutSweepHitResult=*/nullptr,
		ETeleportType::TeleportPhysics);
	SetActorRotation(FRotator(0.0f, StagedYaw, 0.0f), ETeleportType::TeleportPhysics);

	// The STANDSTILL sequence, played explicitly: SetState(Wander) early-outs
	// when the state already is Wander (see its definition) and would not
	// replay the idle.
	PlayAnim(AnimWander, /*bLooping=*/true);

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] threat staged hold BEGIN mark=(%.1f,%.1f,%.1f) yaw=%.1f"),
		StagedMark.X, StagedMark.Y, StagedMark.Z, StagedYaw);
}

void AGNThreat::EndStagedHold()
{
	if (!bStagedHold)
	{
		// Idempotent by the flag: the endpoint releases on every exit, and more
		// than one of those can run on a single teardown.
		UE_LOG(LogGNLog, Verbose,
			TEXT("[GNLog] threat staged hold RELEASE applied=0 reason=not-staged"));
		return;
	}
	bStagedHold = false;

	if (Perception)
	{
		Perception->Activate();
	}

	if (AAIController* AIC = Cast<AAIController>(GetController()))
	{
		if (UPathFollowingComponent* PFC = AIC->GetPathFollowingComponent())
		{
			PFC->ResumeMove();
		}
	}

	// A pre-cut noise must not promote him on release. The hold can outlast the
	// 3 s Stalk -> Charge commit in TransitionCheck, so a stale timestamp
	// plus a remembered location would fire the instant TransitionCheck runs
	// again - a staged cutscene would hand the night a charge it never heard.
	StateTimer = 0.0f;
	bHasNoiseLocation = false;
	LastKnownNoiseLocation = FVector::ZeroVector;
	LastNoiseLoudness = 0.0f;
	LastNoiseTime = -1000.0f;

	// And the Wander idle/walk hysteresis starts from zero rather than from
	// pre-cut accumulators, so the first post-release frame cannot flip the
	// sequence off a stale total.
	WanderMovingSeconds = 0.0f;
	WanderIdleSeconds = 0.0f;

	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat staged hold RELEASE applied=1"));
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
	// switch below: TriggerDeath (GNCharacter.cpp:2294) calls
	// GM->NotifyPlayerDied (GNCharacter.cpp:2348) -> FinishNight(false)
	// (GrandpaNightGameMode.cpp:2219) -> SetThreatEnabled(false)
	// (GrandpaNightGameMode.cpp:2941) -> SetThreatEnabled(false), whose
	// SetActorHiddenInGame(true) hides him. Playing the sequence after the
	// switch therefore handed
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
		// kill routes pass through — the lethal beam at :2257-2263 and the proximity
		// check at :2308-2310 — so wiring the player here is what makes the death beat
		// reachable at all. Calling GM->NotifyPlayerDied() directly, as this
		// used to, ended the night while leaving bDead false: the player kept
		// walking, kept emitting footstep noise that drew Grandpa to a corpse,
		// and OnDeath() never fired, so the Blueprint death presentation had no
		// hook to hang on.
		//
		// TriggerDeath() calls GM->NotifyPlayerDied() itself (GNCharacter.cpp:2348),
		// so the call below is normally a no-op — GrandpasNightGameMode::
		// NotifyPlayerDied is guarded by bNotifiedDeath
		// (GrandpaNightGameMode.cpp:2841-2846) and OnNightFailed() cannot fire twice.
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
		// (ChargeTimeout) and GDD.md:231 puts a 20-second chase in it, so a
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
	// bStagedHold is part of the gate because the component's Deactivate is not
	// the suspension on this engine: UAIPerceptionComponent overrides neither
	// Activate nor Deactivate, so the listener stays registered with the
	// perception system and this handler is still reachable. A staged cutscene
	// must not have him promote behind the camera.
	if (!bEnabled || bStagedHold || !IsValid(Actor))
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

	// --- STAGED HOLD: re-pin and stop the AI dead ----------------------------
	// Return BEFORE StateTimer and before UpdateMovement/TransitionCheck, so the
	// state machine cannot advance during the cut. The teleport is re-applied
	// every tick because it defeats both gravity (a character with no floor
	// falls) and any residual move the path following component still holds.
	if (bStagedHold)
	{
		SetActorLocation(StagedMark, /*bSweep=*/false, /*OutSweepHitResult=*/nullptr,
			ETeleportType::TeleportPhysics);
		SetActorRotation(FRotator(0.0f, StagedYaw, 0.0f), ETeleportType::TeleportPhysics);
		return;
	}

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
	// was live in Stalk and Charge, and in Retreat it survived even after this
	// very comment claimed it fixed - the branch re-issued unconditionally while
	// saying it did not. Wander has always guarded on it; all four moving states
	// use bMoveIdle now.
	// THE COMPONENT IS NULLABLE, and the same file already treats it that way
	// (:456 on GetMoveStatus, :1492 before GetCurrentNavLocation). The stock
	// AAIController creates one as an optional default subobject
	// (AIController.cpp:44), but a custom/test controller may suppress it, and a
	// null dereference in Tick is not a diagnostic. With no path following there
	// is no movement to update, so no-opping is the whole correct behaviour.
	const UPathFollowingComponent* const PFC = AIC->GetPathFollowingComponent();
	if (PFC == nullptr)
	{
		return;
	}
	const EPathFollowingStatus::Type PathStatus = PFC->GetStatus();
	const bool bMoveIdle = (PathStatus == EPathFollowingStatus::Idle);

	// --- THE WANDER ROW PLAYS A REAL GAIT, NOT IDLE -------------------------------------
	//
	// For about a year `AnimWander` was bound to the IDLE sequence and nobody
	// noticed, because he never moved: a stationary predator standing in the rain
	// IS idle, so the binding looked right. Both causes of the stillness are now
	// fixed and verified (bForceRebuildOnLoad so all four levels bake, and the
	// spawn moved out from under the Carousel), and a live PIE session shows ~11
	// move requests per run with `walkable=1` and `contact=` changing across a
	// chase. He is patrolling, and he is still holding the idle pose while he does
	// it - sliding across a park in a standing rest pose.
	//
	// The project's own design says otherwise: the walk pins are
	// Wander/Stalk/Retreat -> Walk. Wander IS the patrolling state, so the walk
	// cycle belongs on it, and that is the whole of the correction.
	//
	// Idle is kept for the stationary case rather than deleted, because a
	// predator that never stops moving is as wrong as one that never starts. The
	// switch below therefore picks per locomotion, on a HYSTERESIS band rather
	// than a single threshold: path status alone flaps every time a leg completes
	// and a new one is issued, and swapping the sequence on each flap restarts the
	// animation and reads as a stutter. 0.6 s inside and 1.2 s outside keeps one
	// leg of travel from being enough to change the pose.
	//
	// It is driven off the path following component's status rather than measured
	// velocity, because the same signal decides whether a move request is issued
	// and therefore whether his legs are turning at all. CharacterMovement reports
	// an INTENDED velocity even when a pawn is blocked, so velocity would claim
	// locomotion that never happens - which is precisely how a 141 cm 'walk' was
	// once mistaken for a 2069 cm one.
	if (State == EGNThreatState::Wander && AnimWander && AnimPatrol)
	{
		UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle);
	}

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

		// Projected, not raw: this random point is off the walkable surface
		// almost every time, and an unprojected goal cannot be pathed to. See
		// GNProjectMoveDestination for the whole chain, and for why the engine's
		// own bProjectDestinationToNavigation flag is not enough.
		FVector Destination;
		if (GNProjectMoveDestination(*this, RandPoint, Destination))
		{
			// The result is captured as an argument, so the request is issued exactly
			// once, at exactly the same point in the frame as before — this observes
			// the call, it does not add one.
			GNLogNavRequest(*this, State, AIC->MoveToLocation(Destination, -1.0f),
				Destination, -1.0f, GNNavProbeExtentCm);
		}
		// Otherwise issue nothing and keep whatever the path following component
		// already had, rather than restarting a move that cannot be planned.
		break;
	}

	case EGNThreatState::Stalk:
		// Creep toward the last heard noise, stop short — listen again. The
		// guard is what makes "stop short and listen" an actual beat: he commits
		// to one spot, walks it, and only picks a new one once he has arrived and
		// gone idle. Re-issuing every frame deleted that pause.
		if (bMoveIdle && bHasNoiseLocation)
		{
			// Projected for the same reason Wander is: a noise location can land
			// inside a prop, and an unprojectable goal fails the path query.
			FVector Destination;
			if (GNProjectMoveDestination(*this, LastKnownNoiseLocation, Destination))
			{
				GNLogNavRequest(*this, State, AIC->MoveToLocation(Destination, StalkAcceptanceRadius),
					Destination, StalkAcceptanceRadius, GNNavProbeExtentCm);
			}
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
			// Projected like the other two states. A player capsule centre is a
			// valid point to aim at, but the acceptance radius is AttackDistance,
			// so the goal must still be a polygon the pathfinder can end on.
			const FVector PlayerLoc = Player->GetActorLocation();
			FVector Destination;
			if (GNProjectMoveDestination(*this, PlayerLoc, Destination))
			{
				GNLogNavRequest(*this, State, AIC->MoveToLocation(Destination, AttackDistance),
					Destination, AttackDistance, GNNavProbeExtentCm);
			}
		}
		break;

	case EGNThreatState::Attack:
		// Terminal — the Blueprint lunge owns this beat.
		break;

	case EGNThreatState::Retreat:
	{
		// THE GUARD THIS BRANCH WAS MISSING. The hoisted comment above claimed
		// all four moving states shared it; Retreat did not, and it re-issued on
		// every tick - FindRetreatDestination costs a ladder of projections, and
		// RequestMove on a non-idle component aborts, resets and replans
		// (PathFollowingComponent.cpp:385-404; there is no same-goal early-out).
		// The destination also tracks the player's live position, so at 60 Hz the
		// goal itself changed every frame. The observable was the flee stuttering
		// on the spot instead of covering RetreatDistance.
		// The destination is computed INSIDE the guard so the null-player random
		// fallback direction is not drawn per frame either.
		if (!bMoveIdle)
		{
			break;
		}

		// Back away from the light, toward the far side of the anchor.
		const FVector AwayFromPlayer = Player
			? (MyLoc - Player->GetActorLocation()).GetSafeNormal2D()
			: FVector(RandStream.FRandRange(-1, 1), RandStream.FRandRange(-1, 1), 0).GetSafeNormal();

		FVector Destination;
		if (FindRetreatDestination(MyLoc, AwayFromPlayer, Destination))
		{
			// Probe extent is the Retreat snap radius, not GNNavProbeExtentCm,
			// because FindRetreatDestination above already projected this very
			// destination at exactly that extent. The `goal_nav` this reports is
			// therefore not a fresh opinion but a re-measurement of the decision
			// that produced Destination, which is the point: when this line and
			// FindRetreatDestination disagree, the level moved under him.
			GNLogNavRequest(*this, State, AIC->MoveToLocation(Destination, -1.0f),
				Destination, -1.0f, RetreatNavSnapRadius);
		}
		// Otherwise issue nothing this tick: a failed projection is never handed
		// to the PFC as a replacement request, and with the component idle it is
		// simply re-measured on the next tick.
		break;
	}
	}
}

/**
 * The extracted hysteresis gate. See GNThreat.h for why it is public and what
 * the one-token bug it replaced actually did to the animation.
 *
 * GetCurrentAnimSequence() is the project's own read-back for this question
 * (GNThreat.h:334-344, whose doc comment says UAnimSingleNodeInstance::CurrentAsset
 * is private and unreachable from the MCP property bridge).
 * USkeletalMeshComponent has no GetAnimation(), so this is the accessor, not a
 * convenience.
 */
bool AGNThreat::UpdateWanderAnimHysteresis(float DeltaSeconds, bool bMoveIdle)
{
	if (!bMoveIdle)
	{
		WanderIdleSeconds = 0.0f;
		WanderMovingSeconds += DeltaSeconds;
	}
	else
	{
		WanderMovingSeconds = 0.0f;
		WanderIdleSeconds += DeltaSeconds;
	}

	const bool bWasPatrolling = (GetCurrentAnimSequence() == AnimPatrol);
	// The OFF delay must be gated on IDLE time and the ON delay on MOVING time.
	// The shipped code read WanderMovingSeconds in BOTH arms, so
	// WanderIdleSeconds was written above and read nowhere.
	const bool bShouldPatrol = bWasPatrolling
		? (WanderIdleSeconds < WanderIdleAnimDelay)
		: (WanderMovingSeconds >= WanderMovingAnimDelay);

	if (bShouldPatrol == bWasPatrolling)
	{
		return false;
	}

	PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true);
	return true;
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
		//
		// ⛔ AND THE FIRST OPERAND WAS STILL WRONG UNTIL 2026-12-06. It read
		// `GetActorForwardVector()`, which is YAW-ONLY, while the visible spot is a
		// child of the first-person camera and the camera sets its world rotation
		// from `OwningPawn->GetViewRotation()` when `bUsePawnControlRotation` is
		// true (`CameraComponent.cpp:418-460`). Controller PITCH never reaches the
		// actor (`bUseControllerRotationPitch` is false, `Pawn.cpp:98`), so pitching
		// down over a deck edge moved the visible spot off him while this dot kept
		// scoring the horizontal bearing - the exact "aiming lies to the player"
		// failure `GNThreat.h:107-111` exists to prevent.
		//
		// `GetViewRotation()` is the SAME source the camera uses: controller
		// rotation when controlled, actor rotation when not (`Pawn.cpp:360-380`), so
		// a possessed pawn scores where the light actually points and a headless
		// fixture keeps the actor-forward answer it always had.
		const FVector AimDirection = Player->GetViewRotation().Vector();
		const FVector ToGrandpa = (MyLoc - PlayerLoc).GetSafeNormal();
		const bool bInBeam = FVector::DotProduct(AimDirection, ToGrandpa) > FlashlightBeamDotThreshold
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

			// A HELD BEAM PINS HIM IN RETREAT, BUT IT MUST NOT SPEND THE DORMANCY.
			// SetState(Retreat) is a no-op once the state already is Retreat, so it
			// never resets StateTimer on the following beamed frames - and the
			// duration switch below is `return`ed before on every one of them. The
			// timer therefore kept growing during the hold, and the frame the player
			// released the light he dropped straight to Wander: zero dormancy, on a
			// value GNThreat.h:128-130 defines as "after a retreat, Grandpa is dormant
			// this long before hunting again". Reset while beamed so the full
			// RetreatDuration starts when the light goes off.
			if (State == EGNThreatState::Retreat)
			{
				StateTimer = 0.0f;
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
	//
	// D3: AND A HIDDEN PLAYER IS NOT FOUND BY PROXIMITY. The antagonist is
	// hearing-only (this file's own perception design), so "hidden" must mean
	// "not heard" - and the one thing that would otherwise find a silent body
	// standing 150 cm away is this sphere. He still tracks a breath or an
	// exhale inside the cover (OnPerceptionUpdated refreshes the fix at any
	// loudness) and a Stalker still creeps to that point; he just does not kill
	// what he cannot perceive. The flashlight lethal path is moot while hidden
	// (the torch is forced off on entry) and keeps its own IsFlashlightOn guard
	// as the single entry condition.
	const bool bCanKillByProximity =
		(State == EGNThreatState::Wander
			|| State == EGNThreatState::Stalk
			|| State == EGNThreatState::Charge)
		&& !Player->IsHiding();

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
		if (StateTimer > WanderForgetTime)
		{
			// Nothing heard for a while — Grandpa forgets and drifts.
			LastKnownNoiseLocation = FVector::ZeroVector;
			bHasNoiseLocation = false;
		}
		break;

	case EGNThreatState::Stalk:
		if (StateTimer > StalkGiveUpTime)
		{
			// Stalking went cold. Give up, return to wandering.
			SetState(EGNThreatState::Wander);
		}
		else if (StateTimer > StalkCommitDelay
			&& GetWorld()->GetTimeSeconds() - LastNoiseTime > NoiseSilenceWindow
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
		if (StateTimer > ChargeTimeout)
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
