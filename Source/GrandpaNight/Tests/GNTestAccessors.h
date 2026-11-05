// Night with Grandpa - test-only accessors for members that are deliberately
// not public API.
//
// WHY THIS FILE EXISTS
// -------------------
// Several automation tests need to do things the shipping code must not be able
// to do:
//
//   * drive Tick() by hand, because a unit test has no world tick and the whole
//     point is to step stamina/battery arithmetic deterministically;
//   * read tunables (peek duration, listen stamina drain) that exist to be
//     asserted against, not called by gameplay.
//
// The three ways to arrange that are all wrong in one direction or another:
//
//   1. Make them public. Then any gameplay code can call Character->Tick(0.1f)
//      and step a possessed pawn outside the engine's tick. That is a real
//      encapsulation regression, not a theoretical one.
//   2. Declare 25 friend classes. It works, it is brittle (a renamed test breaks
//      the build of the class under test), and it scatters test knowledge
//      through a shipping header.
//   3. One friended accessor struct, per class. The header names exactly one
//      extra symbol, the accessor is test-only, and a renamed test changes
//      nothing outside Tests/.
//
// This is (3). The friend declarations are guarded by WITH_DEV_AUTOMATION_TESTS,
// so a Shipping build never even sees the friend.
//
// Nothing here is a stub: every function forwards to a real member, and if a
// member is renamed this file stops compiling rather than silently passing.

#pragma once

#if WITH_DEV_AUTOMATION_TESTS

#include "CoreMinimal.h"

// Real includes, not forward declarations. A forward declaration is enough to
// name a type but NOT to call a member on it, so the inline definitions below
// need the complete type - otherwise every accessor body fails with
// C2027 "use of undefined type 'AGNCharacter'".
#include "Character/GNCharacter.h"
#include "InputActionValue.h"
#include "GrandpaNightGameMode.h"
#include "GNThreat.h"
#include "Perception/AIPerceptionTypes.h"
#include "Perception/AISense_Hearing.h"

struct FGNCharacterTestAccessor
{
	/** Step the character manually. Reaches the protected AActor::Tick override
	 *  that the stamina/battery contracts are written against. */
	static void Tick(AGNCharacter& Character, float DeltaSeconds)
	{
		Character.Tick(DeltaSeconds);
	}

	/** Seconds a single peek may last before it is refused. */
	static float GetPeekMaxDuration(const AGNCharacter& Character)
	{
		return Character.GetPeekMaxDuration();
	}

	/** Stamina per second that listening costs (as opposed to battery). */
	static float GetListenStaminaDrainRate(const AGNCharacter& Character)
	{
		return Character.GetListenStaminaDrainRate();
	}

	/** Drive the real move handler.
	 *
	 *  WHY THE HANDLER AND NOT ONLY THE HELPER. `ComputeCameraRelativeMove` is
	 *  pure and easy to assert, but it is not the thing that moved the player:
	 *  the call site is. A test that only calls the helper stays green if
	 *  HandleMove is reverted to world axes, because the helper is then simply
	 *  unused. This reaches the handler so the assertion can read back the vector
	 *  the engine would actually consume. */
	static void HandleMove(AGNCharacter& Character, const FVector2D& Axis)
	{
		Character.HandleMove(FInputActionValue(Axis));
	}
};

struct FGNGameModeTestAccessor
{
	/** Step the game mode manually, for the terminal-state and dawn-timer
	 *  contracts, which are pure clock arithmetic. */
	static void Tick(AGrandpaNightGameMode& GameMode, float DeltaSeconds)
	{
		GameMode.Tick(DeltaSeconds);
	}

	/** Latch the player character the way BeginPlay does.
	 *
	 *  WHY THIS EXISTS. AGrandpaNightGameMode::BeginPlay resolves its pawn with
	 *  UGameplayStatics::GetPlayerCharacter(this, 0) (GrandpaNightGameMode.cpp:233),
	 *  which resolves through GetFirstLocalPlayerController. Measured 2026-10-01:
	 *  on a synthesized UWorld::CreateWorld(EWorldType::Game) a real
	 *  ULocalPlayer with a possessed pawn does NOT satisfy it - the latch came
	 *  back null, so every contract downstream of it skipped. The alternative
	 *  route, UGameInstance::CreateLocalPlayer, is not merely failing, it trips
	 *  ensureMsgf(IsDedicatedServerInstance()) at GameInstance.cpp:856 and turns
	 *  a documented skip into a counted Result={Fail}.
	 *
	 *  So the headless route is a dead end in both directions, and the contract
	 *  has to be arranged here instead. That is the test's own stated
	 *  preference (2) - "add a test-only setter to Tests/GNTestAccessors.h and
	 *  re-run" - and it turns an UNEXERCISED contract into an exercised one,
	 *  which suppressing the ensure would not have done.
	 *
	 *  It writes the same member BeginPlay writes, so the state under test is the
	 *  shipping state and not a parallel one. */
	static void SetPlayerCharacter(AGrandpaNightGameMode& GameMode, AGNCharacter* const InPlayer)
	{
		GameMode.PlayerCharacter = InPlayer;
	}

	/** Evaluate the chase gates for one step, without running the rest of the
	 *  GameMode's clock.
	 *
	 *  WHY THIS EXISTS. The contact latch (bChaseContactEstablished) lives in
	 *  UpdateChase, which the GameMode's Tick calls along with the dawn clock,
	 *  the hour boundary and the terminal-state machine. A test about one
	 *  branch should drive one branch: ticking the whole mode would let a dawn
	 *  boundary or a terminal transition end the night mid-assertion and
	 *  report it as a chase failure. This calls the real function the runtime
	 *  calls, not a copy of its arithmetic. */
	static void UpdateChase(AGrandpaNightGameMode& GameMode, float DeltaSeconds)
	{
		GameMode.UpdateChase(DeltaSeconds);
	}

	/** Move the latched threat, for the gate tests. One setter rather than
	 *  reaching into the actor from each test. */
	static void MoveThreat(AGNThreat& Threat, const FVector& Location)
	{
		Threat.SetActorLocation(Location, /*bSweep=*/false, /*OutSweepHitResult=*/nullptr,
			ETeleportType::TeleportPhysics);
	}

	/** Forget the latched threat, to exercise the "he failed to adopt or spawn"
	 *  path. A headless world cannot produce a null Threat any other way: the
	 *  GameMode spawns its own when a level placed none
	 *  (GrandpaNightGameMode.cpp:985). */
	static void ClearThreat(AGrandpaNightGameMode& GameMode)
	{
		GameMode.Threat = nullptr;
	}
};

/** FRIEND DECLARED at GNThreat.h, next to the other WITH_DEV_AUTOMATION_TESTS
 *  friends. One struct per class, as the header's own rationale describes.
 *
 *  It used to live inside GNThreatAnimHysteresisTests.cpp, because the friend
 *  declaration is only a DECLARATION of the name at namespace scope. That works
 *  for exactly one file - a second file needing the same accessor would define
 *  the type again and collide. The perception contracts need it too, so it is
 *  here now, and the anim file was reduced to using it. */
struct FGNThreatTestAccessor
{
	/** Step the real wander-animation gate with the path status supplied by hand. */
	static void UpdateWanderAnimHysteresis(AGNThreat& Threat, float DeltaSeconds, bool bMoveIdle)
	{
		Threat.UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle);
	}

	/** Deliver a hearing stimulus to the antagonist's perception handler.
	 *
	 *  WHY THIS EXISTS. OnPerceptionUpdated (GNThreat.cpp:1266) is where every
	 *  escalation in the game happens - Wander -> Stalk on a walk, Wander/Stalk
	 *  -> Charge on a sprint - and it is private, so it was untestable. Three of
	 *  the five antagonist states had never been observed executing, and from the
	 *  outside "never observed" is indistinguishable from "does not work". The
	 *  unattended PIE runs could not close the gap because a player that never
	 *  moves emits no noise at all.
	 *
	 *  The stimulus is SYNTHESISED, and the test that uses this has to say so:
	 *  this bypasses UAISense_Hearing's distance and occlusion pipeline and
	 *  delivers the handler exactly what the hearing sense would have handed it.
	 *  What it proves is the LOUDNESS GATE - that the crouch/walk/sprint ladder
	 *  in GAMEPLAY_LOOP.md 3.5 holds against live product values - and not the
	 *  perception pipeline, which is the engine's and not ours.
	 *
	 *  A public SetState would have been the wrong door: it lets a test promote
	 *  him by fiat, which verifies nothing at all.
	 *
	 *  ⛔ AND IT MUST BE BUILT WITH THE SENSE-TAKING CONSTRUCTOR. The obvious
	 *  three-field version -
	 *      FAIStimulus S; S.Strength = L; S.bSuccessfullySensed = true;
	 *  - does not compile: `bSuccessfullySensed` is PROTECTED in 5.8, alongside
	 *  `bExpired` (AIPerceptionTypes.h:178 initialises both in the ctor init
	 *  list, which reads like visibility but is not). There is no public setter;
	 *  `MarkNoLongerSensed()` only goes the other way. The five-argument
	 *  constructor takes a UAISense and DEFAULTS its FResult to SensingSucceeded
	 *  (:172), which is exactly the "successfully sensed" the handler gates on
	 *  first at :1273. */
	static void ReportNoise(AGNThreat& Threat, AActor* Source, float Loudness,
		const FVector& Location)
	{
		UAISense_Hearing* const Sense = NewObject<UAISense_Hearing>(GetTransientPackage());
		FAIStimulus Stimulus(*Sense, Loudness, Location, Threat.GetActorLocation(),
			FAIStimulus::SensingSucceeded, NAME_None);
		Threat.OnPerceptionUpdated(Source, Stimulus);
	}
};

#endif // WITH_DEV_AUTOMATION_TESTS
