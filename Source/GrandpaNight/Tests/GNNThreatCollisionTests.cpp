// Night with Grandpa — unit tests for Grandpa's collision design.
//
// WHAT THIS FILE COVERS, AND WHAT IT DELIBERATELY DOES NOT
// -------------------------------------------------------
// Four contracts, in the order they matter:
//
//   1. The engine's "PhysicsActor" profile really is QueryAndPhysics + PhysicsBody
//      and really does block both Pawn and WorldStatic. This is what makes it a
//      usable BASE, and the WorldStatic half is also what proves the narrowing in
//      AGNThreat::ApplyEndoskeletonCollision is doing real work rather than
//      restating the profile. World-free: reads UCollisionProfile directly.
//   2. Grandpa's movement capsule is R 44 / half-height 96, and the player's is
//      R 34 / half-height 82. Needs a world — see the fixture.
//   3. His mesh's profile and the whole channel table, as BeginPlay leaves it.
//      Needs a world.
//   4. That table is restored by a BeginPlay-style re-apply after something
//      external has clobbered it. Needs a world.
//
// ⛔ THIS FILE DOES NOT TEST THE PHYSICS ASSET. It asserts the PROFILE, never the
// number of bodies. `GN_Grandpa_PhysicsAsset.uasset` currently holds 2 bodies
// (pelvis, spine_03) and the rebuild to 11 lives in
// `_staging\build\rebuild_physics.py`, which has to run IN THE EDITOR. Two
// reasons the profile tests cannot stand in for it:
//
//   * The C++ class never assigns a USkeletalMesh to GetMesh(). BP_Threat does.
//     A spawned AGNThreat therefore has a mesh with NO PhysicsAsset and therefore
//     ZERO collision bodies, before or after the rebuild. There is nothing here
//     to count.
//   * Even once 11 bodies exist, they are the DATA. These tests are the
//     COMPONENT CONTRACT that makes those data able to do anything at all. The
//     second half of PHYSICS_REBUILD.md 6.3 is the proof: with CharacterMesh —
//     QueryOnly, Pawn=Ignore — 11 perfect bodies still do not stop the player.
//
//   So a green run of this file means "the profile is right". It does NOT mean
//   "the physics is fixed". The two-step gate is in the summary that accompanied
//   this file; the short form is: (1) run this suite, (2) then run
//   rebuild_physics.py in the editor and confirm PHYSICS_REBUILD.md 7 V1 reports
//   11 bodies, (3) then do the PIE walk-into-the-arm test from 7 V2, which is the
//   only assertion in the whole chain that can observe all three at once.
//
// WHAT IS NOT COVERED HERE, AND WHY
// ---------------------------------
//   * PossessedBy's `SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore)` on the
//     capsule (GNThreat.cpp:304). That needs a controller, and a controller needs
//     an AI system and a navmesh — a level, not a unit test. It is a PIE
//     regression, not a unit assertion.
//   * Whether a limb rod actually stops the player's capsule in the solver. That
//     needs two physics bodies and a swept move, i.e. a running game. This file
//     asserts the configuration that makes it possible.
//   * Chaos Cloth (todo #9). The PhysicsBody=Ignore entry in the table is argued
//     from PHYSICS_REBUILD.md 3.3's own overlap figures, but cloth has no
//     collision system in this project yet, so nothing can be asserted.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED 5.8.3 HEADER
// -----------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4297-4302
//
//     #define IMPLEMENT_SIMPLE_AUTOMATION_TEST( TClass, PrettyName, TFlags ) \
//         IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE(TClass, FAutomationTestBase, \
//             PrettyName, TFlags, __FILE__, __LINE__) \
//         namespace { TClass TClass##AutomationTestInstance( TEXT(#TClass) ); }
//
// …which expands through the macro at :4121-4150. That one is where the two
// static_asserts live, and they are the reason the flag choice below is not
// arbitrary:
//
//   :4127  static_assert(!!((TFlags) & EAutomationTestFlags_ApplicationContextMask),
//              "AutomationTest has no application flag. It shouldn't run.")
//   :4128-4134  static_assert( one of exactly-one-of
//              SmokeFilter | EngineFilter | ProductFilter | PerfFilter |
//              StressFilter | NegativeFilter, from EAutomationTestFlags_FilterMask )
//
// and the masks, quoted:
//
//   :144  EAutomationTestFlags_ApplicationContextMask = EditorContext |
//         ClientContext | ServerContext | CommandletContext | ProgramContext
//   :149  EAutomationTestFlags_FilterMask = SmokeFilter | EngineFilter |
//         ProductFilter | PerfFilter | StressFilter | NegativeFilter
//
// So: at least one application context (chosen below) and EXACTLY ONE filter
// flag. ProductFilter, not EngineFilter, because these assert a PROJECT design
// decision rather than engine behaviour — the same call GNAudioDirectorTests.cpp:89-92
// makes. EditorContext | CommandletContext because the whole file is headless by
// construction and needs nothing from a game window or a LocalPlayer, so
// ClientContext is deliberately absent. It does NOT set NonNullRHI (:105), so it
// stays runnable under a null-RHI commandlet.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:32 already puts the flat
// module root on the include path (PublicIncludePaths.Add("GrandpaNight")), which
// is why this file writes "GNThreat.h" and not "../GNThreat.h" — the argument is
// made at length in GNNitMathTests.cpp:27-39 and applies identically here.
// Everything included below is in Core, CoreUObject or Engine, all of which are
// already PUBLIC dependencies (Build.cs:14-16). The module's existing tests
// establish that pattern, so no new symbol and no new link dependency is
// introduced.
//
// NOT YET EXECUTED. This file was written in a pass where the build was off
// limits, so it has been compiled by nothing and run by nothing. Every engine
// API it calls has been read out of the installed 5.8.3 source and the citation
// is in the comment at the call site, but a citation is not a compile.
//
// UNVERIFIED: that this file compiles. What would settle it: build the module
// (GrandpaNight.Build.cs needs no change) and run
//   Automation RunTests NightWithGrandpa.GNThreat.Collision
// The three world-backed tests are the ones to watch — FScopedTestWorld is
// modelled on CQTest's ActorTestSpawner, but it was transcribed from source
// rather than executed, and a first run is what proves the transcription.
// UNVERIFIED: that FScopedTestWorld builds a world with a non-null physics scene
// in this project's editor and commandlet configurations. What would settle it:
// the same run — if IsUsable() is false the tests do not fail, they SKIP with a
// warning naming the reason, so a skipped run is itself the signal to
// investigate rather than a pass.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// "GNThreat.h" resolves against GrandpaNight.Build.cs:32 (see the file header).
#include "GNThreat.h"
// "Character/GNCharacter.h" — the same module root, one level down. GNCharacter
// lives in Source/GrandpaNight/Character/, NOT in Source/GrandpaNight/; that
// mistake is on PHYSICS_REBUILD.md's refuted list and is not repeated here.
#include "Character/GNCharacter.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "PhysicsEngine/PhysicsAsset.h"
// The three types the collision-ENABLEMENT assertions need, none of which PhysicsAsset.h
// pulls in on its own. All three verified present in this engine tree:
//   BodyInstance.h:1274        FBodyInstance::GetCollisionEnabled(bool), ECollisionEnabled
//   BodySetupEnums.h:39-40     EBodyCollisionResponse::BodyCollision_{Enabled,Disabled}
//   AggregateGeom.h:23/:72     FKAggregateGeom, GetElementCount()
// CollisionReponse and AggGeom are reached THROUGH USkeletalBodySetup:
// UBodySetup : UBodySetupCore (BodySetup.h:148) and UBodySetup::AggGeom (BodySetup.h:159),
// with UBodySetupCore::CollisionReponse at BodySetupCore.h:41.
#include "PhysicsEngine/BodyInstance.h"
#include "BodySetupEnums.h"
#include "PhysicsEngine/AggregateGeom.h"
// USkeletalBodySetup is only FORWARD declared by PhysicsAsset.h:21, and the gate reads
// BodySetup->BoneName off every entry of UPhysicsAsset::SkeletalBodySetups.
#include "PhysicsEngine/SkeletalBodySetup.h"
// For the mesh-keeps-its-bodies gate: USkeletalMesh and USkeleton::GetReferenceSkeleton(),
// which is the authority on whether a body's bone name resolves against this mesh.
#include "Animation/Skeleton.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNNThreatCollisionTestPrivate
{
	// Quoted in the file header. Exactly one filter (ProductFilter, AutomationTest.h:133),
	// at least one application context (:144).
	static constexpr EAutomationTestFlags GNThreatCollisionTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/**
	 * A throwaway UWorld, built the way Epic's own harness builds one.
	 *
	 * The sequence is taken from
	 * Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93
	 * and :13-30, which is the engine's blessed headless pattern and the reason
	 * this is not invented:
	 *
	 *   :83  FWorldContext& WorldContext = GEngine->CreateNewWorldContext(EWorldType::Game);
	 *   :84  UWorld* Result = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
	 *   :86  Result->AddToRoot();
	 *   :87  WorldContext.SetCurrentWorld(Result);
	 *   :89  Result->InitializeActorsForPlay(FURL());
	 *   :90  check(Result->GetPhysicsScene() != nullptr);
	 *
	 * UWorld::CreateWorld's eight-argument form is World.h:3375 and
	 * UWorld::InitializeActorsForPlay is World.h:3958.
	 *
	 * ONE ORDERING DEVIATION, and it is deliberate: CQTest creates the world
	 * CONTEXT first, this creates the WORLD first. UWorld::CreateWorld is called
	 * with bInformEngineOfWorld = false, and with that flag it never touches a
	 * context (World.cpp:2817-2862 contains no CreateNewWorldContext and no
	 * SetCurrentWorld), so the only ordering constraint is that the context must
	 * exist before SetCurrentWorld. Creating the world first means that if it
	 * fails there is no context to clean up, instead of a context that this
	 * destructor cannot reach because it early-outs on a null World.
	 *
	 * AddToRoot is called explicitly even though CreateWorld's bAddToRoot defaults
	 * to true and has therefore already done it (World.cpp:2859-2862).
	 * UObjectBaseUtility::AddToRoot is guarded on !IsRooted(), so the second call
	 * is a no-op rather than a double-registration.
	 *
	 * bDeferBeginPlay is the other addition, and it exists for test 4.
	 *
	 * ⛔ THIS COMMENT WAS WRONG UNTIL 2026-09-28 AND THE FIX BELOW IS THE POINT.
	 * It used to claim that InitializeActorsForPlay alone was enough, because
	 * "AActor::PostActorConstruction only dispatches BeginPlay when
	 * World->AreActorsInitialized() is true (Actor.cpp:4436-4529)". That is not
	 * the condition. The actual line is
	 *
	 *     Actor.cpp:4509
	 *         bool bRunBeginPlay = !bDeferBeginPlayAndUpdateOverlaps
	 *                              && (BeginPlayCallDepth > 0 || World->HasBegunPlay());
	 *
	 * — World->HasBegunPlay(), NOT AreActorsInitialized(). And
	 * InitializeActorsForPlay sets bStartup and bActorsInitialized
	 * (World.cpp:6020-6021) and never touches bBegunPlay: that flag belongs to
	 * UWorld::BeginPlay, which a hand-built test world never calls. So a fixture
	 * that stopped at InitializeActorsForPlay produced a world where every
	 * spawned actor had components, had been route-initialized, and had NOT run
	 * BeginPlay — and because HasActorBegunPlay() then reads false, it did so
	 * silently: no warning, no assert, and every assertion written against
	 * something BeginPlay leaves behind quietly reading the constructor's value
	 * instead. That is three of the twenty-two failures in this wave, and it is
	 * the same defect in three separate fixtures.
	 *
	 * THE FIX is one line: UWorld::SetBegunPlay(true), which is public
	 * (World.h:1323 public:, :1325 UE_API void SetBegunPlay(bool)) and is exactly
	 * the flag PostActorConstruction reads (World.cpp:4947-4959 is a setter plus
	 * an OnBeginPlay broadcast — it deliberately does not walk the actor list,
	 * because for actors spawned AFTER this point the check at Actor.cpp:4509
	 * does the work).
	 *
	 * UWorld::BeginPlay() is the wrong door here. World.h:3969-3971 says of it:
	 * "If this is called on a world with no game mode, it will execute world
	 * callbacks but will not set BegunPlay to true" — a test world has no
	 * AuthorityGameMode, so the call this fixture used to want would have
	 * silently done nothing for the one flag that matters.
	 *
	 * bDeferBeginPlay therefore means what its name says — DEFER BeginPlay, not
	 * defer actor initialization. InitializeActorsForPlay still runs, so
	 * AreActorsInitialized() is true and the level's actors have been
	 * route-initialized; only bBegunPlay stays false. That is a strictly better
	 * window for test 4 than the old one, because it is the real window a
	 * Blueprint construction script writes into: post-init has run, BeginPlay
	 * has not. AActor::DispatchBeginPlay is public (Actor.h:2134-2136) and has no
	 * HasBegunPlay guard of its own (Actor.cpp:4738-4767), so the test can still
	 * close the window by hand.
	 *
	 * Teardown follows CQTest's order, including the AreActorsInitialized() guard
	 * on the RouteEndPlay sweep — in a deferred world the actors never began play,
	 * so routing EndPlay at them would be wrong. DestroyWorld is called with
	 * bTriggerWorldDestroyCallbacks = false rather than CQTest's true: the
	 * callbacks broadcast to editor-side listeners, and a unit test has no
	 * business reaching them.
	 *
	 * If the world cannot be built, IsUsable() is false and the caller is
	 * expected to SKIP LOUDLY (see SkipWithReason) rather than to pass quietly.
	 * There is no configuration of this fixture in which "no world" and "the
	 * design is correct" are the same outcome.
	 */
	struct FScopedTestWorld
	{
		FScopedTestWorld(const TCHAR* InDebugName, const bool bInDeferBeginPlay)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();

			// The context must exist before SetCurrentWorld, and only now that the
			// world is known good.
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			// Both calls, in this order, and both are load-bearing.
			//
			// 1. InitializeActorsForPlay sets bActorsInitialized and route-
			//    initializes the level (World.cpp:6020-6043), which is what makes
			//    AreActorsInitialized() true.
			// 2. SetBegunPlay(true) sets the flag AActor::PostActorConstruction
			//    actually gates BeginPlay on — World->HasBegunPlay() at
			//    Actor.cpp:4509. Step 1 alone does NOT do this; see the long
			//    comment above. Omitting step 2 is what made HasActorBegunPlay()
			//    read false and left three tests asserting pre-BeginPlay values.
			World->InitializeActorsForPlay(FURL());

			if (!bInDeferBeginPlay)
			{
				World->SetBegunPlay(true);
			}
		}

		~FScopedTestWorld()
		{
			if (World == nullptr)
			{
				return;
			}

			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : FActorRange(World))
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
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			World = nullptr;
		}

		FScopedTestWorld(const FScopedTestWorld&) = delete;
		FScopedTestWorld& operator=(const FScopedTestWorld&) = delete;

		/**
		 * Usable means a world exists and it has a physics scene. The physics
		 * scene is the condition CQTest checks at ActorTestSpawner.cpp:90 and the
		 * precondition for any component to own a body at all, so a world without
		 * one cannot verify anything about collision — deferred BeginPlay or not.
		 * CreateWorld builds it via InitWorld, not InitializeActorsForPlay
		 * (World.h:3346), which is why this check is unconditional.
		 */
		bool IsUsable() const
		{
			return World != nullptr && World->GetPhysicsScene() != nullptr;
		}

		/** One line naming what is missing, so a skipped test is self-explaining. */
		FString UnusableReason() const
		{
			if (World == nullptr)
			{
				return FString::Printf(TEXT("no UWorld could be created for %s (GEngine null?)"), DebugName);
			}
			return FString::Printf(TEXT("%s has no physics scene, so no component in it can own a body"), DebugName);
		}

		/** The name this world was built under, used only in skip messages. */
		const TCHAR* DebugName;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/**
	 * Skips a test loudly. Returns true so RunTest can `return true` and the suite
	 * stays green, but it registers a WARNING, which the automation report shows
	 * next to the test name — the difference between "passes" and "was never
	 * checked" has to be visible in the log, not in a comment.
	 */
	static bool SkipWithReason(FAutomationTestBase& Test, const FString& Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("SKIPPED, NOT VERIFIED: %s. This needs a headless UWorld with a physics scene; ")
			TEXT("see FScopedTestWorld in this file. A skipped assertion is not a passing one."),
			*Reason));
		return true;
	}

	/**
	 * The full table, read off a live component. Shared by tests 3 and 4 so the
	 * two cannot drift apart and so a failure names the channel that moved.
	 *
	 * FAutomationTestBase::TestEqual reports "expected X, got Y"; the What string
	 * therefore carries the channel and the reason it is that value, which is
	 * what makes the report readable without this file open.
	 */
	static void ExpectNarrowedEndoskeletonTable(FAutomationTestBase& Test, const USkeletalMeshComponent* Mesh)
	{
		// ⛔ THE PROFILE *NAME* IS NOT THE CONTRACT, AND ASSERTING IT WAS A TEST
		// BUG. This used to read
		//
		//     TestEqual("profile is PhysicsActor", Mesh->GetCollisionProfileName(),
		//               UCollisionProfile::PhysicsActor_ProfileName);
		//
		// and it failed with "expected PhysicsActor, got Custom" — correctly,
		// because Custom is what the engine *intends* at this point. Overriding a
		// single channel invalidates the profile name, by design:
		//
		//     BodyInstance.cpp:571   FBodyInstance::SetResponseToChannel
		//     BodyInstance.cpp:573       if (CollisionResponses.SetResponse(...))
		//     BodyInstance.cpp:574           InvalidateCollisionProfileName();
		//     BodyInstance.cpp:564   void FBodyInstance::InvalidateCollisionProfileName()
		//     BodyInstance.cpp:566       CollisionProfileName = UCollisionProfile::CustomCollisionProfileName;
		//
		// ApplyEndoskeletonCollision (GNThreat.cpp:110) sets the PhysicsActor
		// profile and then narrows five individual channels — which is the whole
		// point of the function. So the name is Custom from the moment the
		// narrowing lands, and it stays Custom forever after. Asserting
		// PhysicsActor here asserted something the engine deliberately un-sets,
		// which is a test that can only ever fail.
		//
		// What replaces it is STRICTLY STRONGER: the object type below still
		// pins the PhysicsActor half of the profile, and the per-channel
		// assertions pin the other half channel by channel, including the
		// un-narrowed channels that must still equal what PhysicsActor declares.
		// The name adds nothing those do not already cover.
		Test.TestEqual(TEXT("the profile NAME reads Custom after narrowing, because SetResponseToChannel "
			"invalidates it by design (BodyInstance.cpp:564-570) — and that is the documented outcome, not a defect"),
			Mesh->GetCollisionProfileName(), UCollisionProfile::CustomCollisionProfileName);

		// FAutomationTestBase::TestEqual has NO generic overload for enums
		// (AutomationTest.h:1985-2003 lists int32, int64, SIZE_T, float, double,
		// FVector, FTransform, FRotator, FColor, FLinearColor, TCHAR*,
		// FStringView, FString, FUtf8StringView, FText, FName — and nothing
		// else), so every enum comparison below is cast to int32 explicitly
		// rather than relying on the enum-to-integral conversion picking an
		// overload. The cast also makes a failure message unambiguous.
		//
		// QueryAndPhysics, not QueryOnly. EngineTypes.h:1811-1812 documents
		// QueryOnly as "Only used for spatial queries (raycasts, sweeps, and
		// overlaps). Cannot be used for simulation (rigid body, constraints)",
		// and the intersection matrix at EngineTypes.h:1884 resolves
		// QueryAndPhysics x QueryOnly to QueryOnly. A QueryOnly limb body
		// against the player's QueryAndPhysics capsule therefore produces no
		// contact constraint at all — it is detectable and it cannot obstruct.
		Test.TestEqual(TEXT("collision enabled is QueryAndPhysics, or the limbs cannot push"),
			static_cast<int32>(Mesh->GetCollisionEnabled()),
			static_cast<int32>(ECollisionEnabled::QueryAndPhysics));

		Test.TestEqual(TEXT("object type is PhysicsBody, which is what PhysicsActor declares"),
			static_cast<int32>(Mesh->GetCollisionObjectType()),
			static_cast<int32>(ECC_PhysicsBody));

		// The one channel the whole change exists for.
		Test.TestEqual(TEXT("Pawn -> Block, so a limb rod stops the player's capsule"),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_Pawn)),
			static_cast<int32>(ECR_Block));

		// The narrowing. Each of these is IGNORE on purpose; the reasons are in
		// ApplyEndoskeletonCollision and are not repeated here.
		Test.TestEqual(TEXT("WorldStatic -> Ignore, the R44/H96 movement capsule owns level geometry"),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_WorldStatic)),
			static_cast<int32>(ECR_Ignore));
		Test.TestEqual(TEXT("WorldDynamic -> Ignore, same reason as WorldStatic"),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_WorldDynamic)),
			static_cast<int32>(ECR_Ignore));
		Test.TestEqual(TEXT("Visibility -> Ignore, unchanged from CharacterMesh so no trace behaviour shifts"),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_Visibility)),
			static_cast<int32>(ECR_Ignore));
		Test.TestEqual(TEXT("Camera -> Ignore, the player's capsule already blocks Camera"),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_Camera)),
			static_cast<int32>(ECR_Ignore));
		Test.TestEqual(TEXT("PhysicsBody -> Ignore, or the animated skeleton collides with its own 11 bodies"),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_PhysicsBody)),
			static_cast<int32>(ECR_Ignore));

		// THE REPLACEMENT FOR THE PROFILE-NAME ASSERTION, and it is a superset of
		// it. Rather than asking "does this component still call itself
		// PhysicsActor" — a question the engine has already answered "no" on
		// purpose — this asks the question that actually matters: is every
		// channel of this table equal to the PhysicsActor template, with the
		// five documented narrowings applied and NOTHING ELSE moved?
		//
		// A named-profile assertion can only ever say the profile was assigned.
		// This says the resulting table is the one the design intends, and it
		// fails if a sixth channel is narrowed by accident, which is the failure
		// a name check cannot see at all. UCollisionProfile::Get() is
		// CollisionProfile.h:199 and GetProfileTemplate(FName,
		// FCollisionResponseTemplate&) is :219; the template struct is
		// CollisionProfile.h:44-69. This is the same call the world-free base
		// test at the top of this file makes, so the two cannot drift.
		UCollisionProfile* const Profiles = UCollisionProfile::Get();
		FCollisionResponseTemplate PhysicsActorTemplate;
		if (Test.TestNotNull(TEXT("UCollisionProfile::Get() resolves, so the template can be read"), Profiles)
			&& Profiles->GetProfileTemplate(UCollisionProfile::PhysicsActor_ProfileName, PhysicsActorTemplate))
		{
			// ⚠ A LOCAL NAME TABLE, NOT UEnum::GetValueAsString. This module cannot
			// link that: GrandpaNightGameMode.h:314 records that
			// UEnum::GetValueAsString resolves StaticEnum<T>(), "which does not
			// link in this module" — the same reason GNTerminalStateName there is
			// a hand-rolled switch. A failure message naming a channel is worth
			// eight lines of table; a second translation unit that will not link is
			// not worth anything.
			auto ChannelName = [](ECollisionChannel Channel) -> const TCHAR*
			{
				switch (Channel)
				{
				case ECC_WorldStatic:  return TEXT("WorldStatic");
				case ECC_WorldDynamic: return TEXT("WorldDynamic");
				case ECC_Pawn:         return TEXT("Pawn");
				case ECC_Visibility:   return TEXT("Visibility");
				case ECC_Camera:       return TEXT("Camera");
				case ECC_PhysicsBody:  return TEXT("PhysicsBody");
				case ECC_Vehicle:      return TEXT("Vehicle");
				case ECC_Destructible: return TEXT("Destructible");
				default:               return TEXT("<other channel>");
				}
			};

			// The five channels ApplyEndoskeletonCollision narrows, and the one it
			// must not touch. Spelled out rather than looped so a failure message
			// names the channel without a printf.
			struct FNarrowed { ECollisionChannel Channel; const TCHAR* Reason; };
			static const FNarrowed Narrowed[] =
			{
				{ ECC_WorldStatic, TEXT("the movement capsule owns level geometry") },
				{ ECC_WorldDynamic, TEXT("same reason as WorldStatic") },
				{ ECC_Visibility,   TEXT("unchanged trace behaviour") },
				{ ECC_Camera,       TEXT("the player's capsule already blocks Camera") },
				{ ECC_PhysicsBody,  TEXT("the skeleton must not collide with its own bodies") },
			};

			for (const FNarrowed& Entry : Narrowed)
			{
				Test.TestTrue(
					*FString::Printf(TEXT("narrowed channel %s is Ignore, and nothing else about it moved - %s"),
						ChannelName(Entry.Channel), Entry.Reason),
					Mesh->GetCollisionResponseToChannel(Entry.Channel) == ECR_Ignore);
			}

			// And the channels the narrowing must leave exactly as PhysicsActor
			// declares them. This is the half the per-channel list above cannot
			// state, because "Pawn -> Block" is also the PhysicsActor default -
			// only reading the template proves it was inherited rather than typed.
			static const ECollisionChannel MustInherit[] =
			{
				// ECC_WorldPawn was here and is gone: there is no such channel in
				// ECollisionChannel, and the intent - "Pawn must be inherited from
				// the PhysicsActor template" - is already covered by ECC_Pawn.
				ECC_Pawn, ECC_Vehicle, ECC_Destructible, ECC_Visibility
			};
			for (const ECollisionChannel Channel : MustInherit)
			{
				// Visibility is deliberately in BOTH lists on purpose: it is one of
				// the five the design narrows, so if the two lists ever disagree
				// this is where it shows, rather than as a mysterious failure in
				// the other direction.
				const bool bDeliberatelyNarrowed = (Channel == ECC_Visibility);
				const ECollisionResponse Expected = bDeliberatelyNarrowed
					? ECR_Ignore
					: PhysicsActorTemplate.ResponseToChannels.GetResponse(Channel);

				Test.TestEqual(
					*FString::Printf(TEXT("channel %s is whatever the PhysicsActor template declares%s"),
						ChannelName(Channel),
						bDeliberatelyNarrowed ? TEXT(", except the one this design narrows on purpose") : TEXT("")),
					static_cast<int32>(Mesh->GetCollisionResponseToChannel(Channel)),
					static_cast<int32>(Expected));
			}
		}

		// ACharacter::BeginPlay leaves this false (Character.cpp:132 sets it in
		// the constructor and nothing in this project turns it back on). It is
		// asserted rather than left implicit because the temptation to "just turn
		// it on" is the obvious next thing someone will try, and it is wrong:
		// blocking comes from the Pawn response, not from an overlap
		// notification, so enabling it would only buy overlap bookkeeping that
		// nothing consumes.
		Test.TestFalse(TEXT("Generate Overlap Events stays off; blocking does not need it"),
			Mesh->GetGenerateOverlapEvents());
	}
}

// ===========================================================================
// 1. The base profile. World-free, and it runs first because if PhysicsActor
//    stops being what BaseEngine.ini:3113 says, every other test here is
//    asserting against a fiction.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatPhysicsActorBaseProfileTest,
	"NightWithGrandpa.GNThreat.Collision.PhysicsActorIsTheRightBase",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatPhysicsActorBaseProfileTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	// UCollisionProfile::Get() is CollisionProfile.h:199 and
	// GetProfileTemplate(FName, FCollisionResponseTemplate&) is :219. The
	// template struct is CollisionProfile.h:44-69.
	UCollisionProfile* const Profiles = UCollisionProfile::Get();
	if (!TestNotNull(TEXT("UCollisionProfile::Get() is reachable"), Profiles))
	{
		return false;
	}

	FCollisionResponseTemplate Template;
	const bool bFound = Profiles->GetProfileTemplate(UCollisionProfile::PhysicsActor_ProfileName, Template);
	if (!TestTrue(TEXT("the PhysicsActor profile exists"), bFound))
	{
		return false;
	}

	TestEqual(TEXT("PhysicsActor CollisionEnabled is QueryAndPhysics"),
		static_cast<int32>(Template.CollisionEnabled.GetValue()),
		static_cast<int32>(ECollisionEnabled::QueryAndPhysics));
	TestEqual(TEXT("PhysicsActor ObjectType is PhysicsBody"),
		static_cast<int32>(Template.ObjectType.GetValue()),
		static_cast<int32>(ECC_PhysicsBody));

	// FCollisionResponseContainer::GetResponse is EngineTypes.h:1762. The
	// profile's empty CustomResponses means every channel takes the default,
	// which is ECR_Block (FCollisionResponseTemplate's ctor, EngineTypes.h:1428,
	// with the note at :1748), so both of these hold — and the WorldStatic one is
	// the assertion that makes AGNThreat::ApplyEndoskeletonCollision's narrowing
	// load-bearing rather than decorative.
	TestEqual(TEXT("PhysicsActor blocks Pawn, so it is sufficient for the fix on its own"),
		static_cast<int32>(Template.ResponseToChannels.GetResponse(ECC_Pawn)),
		static_cast<int32>(ECR_Block));
	TestEqual(TEXT("PhysicsActor also blocks WorldStatic, which is over-broad and is why the table narrows it"),
		static_cast<int32>(Template.ResponseToChannels.GetResponse(ECC_WorldStatic)),
		static_cast<int32>(ECR_Block));

	// The profile the constructor is replacing, so the regression this whole
	// change exists to fix is pinned by a test rather than by a comment.
	// BaseEngine.ini:3112, verbatim:
	//   +Profiles=(Name="CharacterMesh",CollisionEnabled=QueryOnly,
	//     ObjectTypeName="Pawn",CustomResponses=((Channel="Pawn",
	//     Response=ECR_Ignore),(Channel="Vehicle",Response=ECR_Ignore),
	//     (Channel="Visibility",Response=ECR_Ignore)),...)
	FCollisionResponseTemplate CharacterMesh;
	if (TestTrue(TEXT("the CharacterMesh profile exists"), Profiles->GetProfileTemplate(TEXT("CharacterMesh"), CharacterMesh)))
	{
		TestEqual(TEXT("CharacterMesh is QueryOnly, as ACharacter leaves the mesh (Character.cpp:130-131)"),
			static_cast<int32>(CharacterMesh.CollisionEnabled.GetValue()),
			static_cast<int32>(ECollisionEnabled::QueryOnly));
		TestEqual(TEXT("CharacterMesh ignores Pawn, which is the blocker PHYSICS_REBUILD.md 6.3 was filed for"),
			static_cast<int32>(CharacterMesh.ResponseToChannels.GetResponse(ECC_Pawn)),
			static_cast<int32>(ECR_Ignore));
	}

	// And the player's capsule profile, which is what the limb bodies have to
	// block. BaseEngine.ini:3110:
	//   +Profiles=(Name="Pawn",CollisionEnabled=QueryAndPhysics,
	//     ObjectTypeName="Pawn",CustomResponses=((Channel="Visibility",
	//     Response=ECR_Ignore)),...)
	FCollisionResponseTemplate PawnProfile;
	if (TestTrue(TEXT("the Pawn profile exists"), Profiles->GetProfileTemplate(UCollisionProfile::Pawn_ProfileName, PawnProfile)))
	{
		TestEqual(TEXT("the player's capsule is QueryAndPhysics, so the limb bodies must be too"),
			static_cast<int32>(PawnProfile.CollisionEnabled.GetValue()),
			static_cast<int32>(ECollisionEnabled::QueryAndPhysics));
		TestEqual(TEXT("the player's capsule blocks PhysicsBody, so a PhysicsActor-typed limb body is filtered against it"),
			static_cast<int32>(PawnProfile.ResponseToChannels.GetResponse(ECC_PhysicsBody)),
			static_cast<int32>(ECR_Block));
	}

	return true;
}

// ===========================================================================
// 2. The two capsules. Needs a world, because a Character is an Actor and an
//    Actor cannot be NewObject'd — it needs a ULevel as its Outer.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatCapsuleSizesTest,
	"NightWithGrandpa.GNThreat.Collision.CapsuleSizes",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatCapsuleSizesTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	FScopedTestWorld World(TEXT("GNNThreatCapsuleSizes"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	// UWorld::SpawnActor template form, World.h:3788-3802. Always supply a
	// transform; the default overload takes a nullable pointer (World.h:3765) and
	// a null FVector is not a position anyone wants to reason about.
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
	{
		return false;
	}

	// Assert that BeginPlay really ran, so a world that silently failed to
	// initialize cannot turn every later assertion into a no-op that passes.
	TestTrue(TEXT("BeginPlay has run on the spawned threat (else the collision table was never applied)"),
		Grandpa->HasActorBegunPlay());

	const UCapsuleComponent* const GrandpaCapsule = Grandpa->GetCapsuleComponent();
	if (!TestNotNull(TEXT("the threat has a capsule"), GrandpaCapsule))
	{
		return false;
	}

	// GNThreat.cpp:44 — InitCapsuleSize(44.0f, 96.0f). UCapsuleComponent's
	// accessor pair is CapsuleComponent.h:202 and :208.
	TestEqual(TEXT("Grandpa capsule radius is 44"), GrandpaCapsule->GetScaledCapsuleRadius(), 44.0f);
	TestEqual(TEXT("Grandpa capsule HALF-height is 96"), GrandpaCapsule->GetScaledCapsuleHalfHeight(), 96.0f);

	// Stated separately and deliberately: 96 is the half-height, so 192 is the
	// TOTAL. PHYSICS_REBUILD.md 6.3 records that an earlier audit read 192 as a
	// half-height and was wrong by 2x; this assertion exists so that mistake
	// cannot be reintroduced silently.
	TestEqual(TEXT("Grandpa capsule total height is 192, NOT a half-height of 192"),
		GrandpaCapsule->GetScaledCapsuleHalfHeight() * 2.0f, 192.0f);

	// The other half of the pair, so the asymmetry the design leans on is pinned:
	// a 192 cm antagonist against a 164 cm child, with the child's capsule
	// 10 cm narrower.
	AGNCharacter* const Player = World.World->SpawnActor<AGNCharacter>(FVector(500.0f, 0.0f, 0.0f), FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("an AGNCharacter spawned"), Player))
	{
		return false;
	}

	const UCapsuleComponent* const PlayerCapsule = Player->GetCapsuleComponent();
	if (!TestNotNull(TEXT("the player has a capsule"), PlayerCapsule))
	{
		return false;
	}

	// GNCharacter.cpp:23 — InitCapsuleSize(34.0f, 82.0f).
	TestEqual(TEXT("player capsule radius is 34"), PlayerCapsule->GetScaledCapsuleRadius(), 34.0f);
	TestEqual(TEXT("player capsule HALF-height is 82"), PlayerCapsule->GetScaledCapsuleHalfHeight(), 82.0f);
	TestEqual(TEXT("player capsule total height is 164"),
		PlayerCapsule->GetScaledCapsuleHalfHeight() * 2.0f, 164.0f);

	// The property the whole blocking design depends on: the player's capsule
	// must be a simulation participant, or nothing can ever stop it.
	TestEqual(TEXT("the player's capsule collision is QueryAndPhysics, so a limb body can stop it"),
		static_cast<int32>(PlayerCapsule->GetCollisionEnabled()),
		static_cast<int32>(ECollisionEnabled::QueryAndPhysics));
	TestEqual(TEXT("the player's capsule object type is Pawn"),
		static_cast<int32>(PlayerCapsule->GetCollisionObjectType()),
		static_cast<int32>(ECC_Pawn));

	Grandpa->Destroy();
	Player->Destroy();
	return true;
}

// ===========================================================================
// 3. The table, as BeginPlay leaves it.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatMeshCollisionTableTest,
	"NightWithGrandpa.GNThreat.Collision.MeshBlocksPawnOnly",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatMeshCollisionTableTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	FScopedTestWorld World(TEXT("GNNThreatMeshCollisionTable"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
	{
		return false;
	}

	TestTrue(TEXT("BeginPlay has run (else the re-apply never happened)"), Grandpa->HasActorBegunPlay());

	const USkeletalMeshComponent* const Mesh = Grandpa->GetMesh();
	if (!TestNotNull(TEXT("the threat has a mesh"), Mesh))
	{
		return false;
	}

	ExpectNarrowedEndoskeletonTable(*this, Mesh);

	// The two-step gate, REPORTED rather than asserted, and the distinction is the
	// point. This is a spawned C++ AGNThreat, whose GetMesh() has no USkeletalMesh
	// assigned — the asset is BP_Threat's business — so it owns no collision
	// bodies at all, whatever the physics asset says. Asserting "zero" would be a
	// false failure the day someone assigns a mesh in C++, and asserting
	// "eleven" would be a lie today. So the number is printed where a reader of
	// the automation log will see it, and the gate is stated in the message:
	// this suite is about the PROFILE, and the body count lives behind
	// _staging\build\rebuild_physics.py.
	//
	// USkinnedMeshComponent::GetPhysicsAsset() is SkinnedMeshComponent.h:2205
	// and the body array is the public UPhysicsAsset::SkeletalBodySetups
	// (PhysicsAsset.h:213).
	const UPhysicsAsset* const PhysicsAsset = Mesh->GetPhysicsAsset();
	const int32 BodyCount = PhysicsAsset ? PhysicsAsset->SkeletalBodySetups.Num() : 0;
	AddInfo(FString::Printf(
		TEXT("collision bodies visible to this test: %d. This suite asserts the PROFILE ONLY. ")
		TEXT("The 11-body rebuild is a separate gate: run _staging\\build\\rebuild_physics.py in the ")
		TEXT("editor, confirm PHYSICS_REBUILD.md 7 V1 reports 11, then do the PIE walk-into-the-arm ")
		TEXT("test from 7 V2. A green run here is NOT evidence that the physics is fixed."),
		BodyCount));

	Grandpa->Destroy();
	return true;
}

// ===========================================================================
// 4. The re-apply. This is the one that would have caught the deferred-profile
//    wipe described in AGNThreat::BeginPlay: a constructor-time channel table is
//    discarded by UPrimitiveComponent::PostInitProperties, and only the BeginPlay
//    call actually lands it.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatCollisionSurvivesReapplyTest,
	"NightWithGrandpa.GNThreat.Collision.ProfileSurvivesBeginPlayReapply",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatCollisionSurvivesReapplyTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	// Deferred: the actor must exist with its collision settled from the
	// constructor, and must NOT have begun play yet. That is the window a
	// Blueprint construction script writes into.
	FScopedTestWorld World(TEXT("GNNThreatCollisionSurvivesReapply"), /*bInDeferBeginPlay=*/true);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
	{
		return false;
	}

	TestFalse(TEXT("the deferred world really did withhold BeginPlay (else this test proves nothing)"),
		Grandpa->HasActorBegunPlay());

	USkeletalMeshComponent* const Mesh = Grandpa->GetMesh();
	if (!TestNotNull(TEXT("the threat has a mesh"), Mesh))
	{
		return false;
	}

	// STEP 1 — the constructor's own result, before BeginPlay.
	//
	// ⛔ THREE ASSERTIONS HERE USED TO BE WRONG, ALL FROM ONE ENGINE FACT.
	//
	//   1. "the constructor's profile NAME survives PostInitProperties"
	//      — asserted PhysicsActor, observed Custom.
	//   2. "the constructor's channel table does NOT survive — WorldStatic is
	//      back to Block" — asserted Block, observed Ignore.
	//   3. STEP 2's "the simulated Blueprint override took (profile is now
	//      NoCollision)" — asserted NoCollision, observed Custom.
	//
	// (1) and (3) are the same thing, and they are THE SAME RULE AS
	// ExpectNarrowedEndoskeletonTable: narrowing a single channel renames the
	// profile to Custom, by design —
	//     BodyInstance.cpp:571  FBodyInstance::SetResponseToChannel
	//     BodyInstance.cpp:574      InvalidateCollisionProfileName();
	//     BodyInstance.cpp:566          CollisionProfileName = ...CustomCollisionProfileName;
	// AGNThreat's constructor calls ApplyEndoskeletonCollision (GNThreat.cpp:46),
	// which sets PhysicsActor and then narrows five channels, so the name is
	// Custom from the moment construction finishes. And (3) is self-defeating as
	// written: the very next line, SetCollisionResponseToChannel(ECC_Pawn,
	// ECR_Ignore), is itself a narrowing, so it invalidates the NoCollision name
	// the assertion two lines above just set. The NAME is not a stable witness
	// of anything here.
	//
	// (2) is a different matter, and it is a REPORT rather than a rewrite.
	// GNThreat.cpp:177-183 documents that the constructor's channel table is
	// thrown away by UPrimitiveComponent::PostInitProperties re-reading the
	// profile, which would put WorldStatic back to Block. On 5.8.3 it does not:
	// the narrowed table survives, so WorldStatic reads Ignore. That is the
	// value the design wants and the value STEP 4 asserts, so the safer state is
	// the one observed — but the comment and the engine now disagree, and that
	// is a finding for whoever owns GNThreat.cpp, not something a test should
	// pin as a contract. It is reported below rather than asserted, because a
	// test that asserts an engine-ordering detail the engine has since stopped
	// honouring only produces a failure that has to be re-litigated.
	//
	// What IS asserted here, and what is the part that actually matters: the
	// constructor got as far as producing a component with the right
	// CollisionEnabled and the right object type, and STEP 4 proves the table
	// ends up narrowed regardless of the starting state.
	TestEqual(TEXT("the constructor's QueryAndPhysics survives PostInitProperties"),
		static_cast<int32>(Mesh->GetCollisionEnabled()),
		static_cast<int32>(ECollisionEnabled::QueryAndPhysics));
	TestEqual(TEXT("the constructor's PhysicsBody object type survives PostInitProperties"),
		static_cast<int32>(Mesh->GetCollisionObjectType()),
		static_cast<int32>(ECC_PhysicsBody));
	AddInfo(FString::Printf(
		TEXT("pre-BeginPlay state: profile name '%s' (Custom is CORRECT here - narrowing renames it, ")
		TEXT("BodyInstance.cpp:564-570), WorldStatic=%d, Pawn=%d. GNThreat.cpp:177-183 predicts ")
		TEXT("WorldStatic=Block (0) from a PostInitProperties profile re-read; 5.8.3 observed %d. ")
		TEXT("See the report: production comment and engine disagree, and the observed value is the ")
		TEXT("narrowed one this design wants."),
		*Mesh->GetCollisionProfileName().ToString(),
		static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_WorldStatic)),
		static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_Pawn)),
		static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_WorldStatic))));

	// STEP 2 — clobber it the way a Blueprint's construction script would, and
	// prove the clobber took. Without this assertion the test could pass with a
	// no-op in the middle and prove nothing. Asserted on the CHANNEL, which is
	// the stable witness — see (3) above for why the profile name cannot be.
	Mesh->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
	Mesh->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	TestEqual(TEXT("the simulated Blueprint override took (CollisionEnabled is now NoCollision)"),
		static_cast<int32>(Mesh->GetCollisionEnabled()),
		static_cast<int32>(ECollisionEnabled::NoCollision));
	TestEqual(TEXT("the simulated Blueprint override took (Pawn is now Ignore)"),
		static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_Pawn)),
		static_cast<int32>(ECR_Ignore));

	// STEP 3 — close the window. AActor::DispatchBeginPlay is public
	// (Actor.h:2134-2136) and is what PostActorConstruction would have called had
	// the world been initialized (Actor.cpp:4526-4530).
	Grandpa->DispatchBeginPlay();

	TestTrue(TEXT("BeginPlay has now run"), Grandpa->HasActorBegunPlay());

	// STEP 4 — the design is authoritative again, in full. This is also the
	// idempotence check, without a fabricated second call: in a real PIE session
	// the constructor applies the table and BeginPlay applies it again, and this
	// run is exactly that pair — STEP 1 read the post-constructor state, STEP 4
	// reads the post-BeginPlay state, and both are asserted against the same
	// expectations. ApplyEndoskeletonCollision is private, so there is no third
	// application to make and none is invented.
	ExpectNarrowedEndoskeletonTable(*this, Mesh);

	Grandpa->Destroy();
	return true;
}

// ===========================================================================
// 5. THE MESH SWAP MUST NOT COST THE ANTAGONIST ITS COLLISION.
// ===========================================================================

// ⛔ WHY THIS TEST EXISTS AT ALL, since the suite above already counts bodies and says so.
//
// FGNNThreatCollisionProfileIsNarrowed (the test above) deliberately REPORTS the body count
// instead of asserting it, and says why in its own message: "This suite asserts the PROFILE
// ONLY... A green run here is NOT evidence that the physics is fixed." That was the right
// call for the test's scope. The consequence is that NOTHING in the project asserted a body
// count -- and ApplyEndoskeletonCollision() (GNThreat.cpp) is seven writes, one profile plus
// a six-entry channel table, which creates NO bodies at all.
//
// So the v43 mesh swap was one line away from silently taking the antagonist from 2 bodies to
// 0: SetSkeletalMesh() rebuilds the component's bodies from the MESH's PhysicsAsset, v43
// shipped with none of its own (measured pre-swap: GN_Grandpa.mesh_physics_asset =
// GN_Grandpa_PhysicsAsset, GN_Grandpa_v43.mesh_physics_asset = None), and no log line, no
// assert and no test would have said so. This is that missing assert.
//
// IT IS ASSERTED, NOT REPORTED, and that is the whole difference between this test and the one
// above. It is written to be RED on a mesh with no PhysicsAsset and GREEN on one with bodies,
// which is the property that makes it a gate rather than a log line.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatMeshKeepsCollisionBodiesTest,
	"NightWithGrandpa.GNThreat.Collision.MeshKeepsCollisionBodies",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatMeshKeepsCollisionBodiesTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	// The world is NOT deferred here: the mesh swap lives in BeginPlay (GNThreat.cpp, between
	// Super::BeginPlay() and ApplyEndoskeletonCollision()), so a deferred world would withhold
	// the very call under test and this would pass vacuously on a mesh that never got swapped.
	FScopedTestWorld World(TEXT("GNNThreatMeshKeepsCollisionBodies"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(
		FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
	{
		return false;
	}
	TestTrue(TEXT("BeginPlay ran, so the mesh swap was actually exercised"),
		Grandpa->HasActorBegunPlay());

	USkeletalMeshComponent* const Mesh = Grandpa->GetMesh();
	if (!TestNotNull(TEXT("the threat has a mesh"), Mesh))
	{
		Grandpa->Destroy();
		return false;
	}

	USkeletalMesh* const MeshAsset = Mesh->GetSkeletalMeshAsset();

	// The bare C++ actor ships no mesh of its own -- BP_Threat owns that -- so with no asset
	// there is nothing to assert a body count ON. That is a skip with a reason, not a pass and
	// not a failure: the claim under test is about the MESH, and a mesh that was never assigned
	// has no opinion about physics.
	if (!TestNotNull(TEXT(
			"the threat has a USkeletalMesh asset (BP_Threat assigns it; a bare C++ actor does not)"),
		MeshAsset))
	{
		AddInfo(TEXT("SKIPPED the body count: no skeletal mesh asset on this actor. This test "
					 "gates the MESH, so it needs one."));
		Grandpa->Destroy();
		return true;
	}

	// GetPhysicsAsset() is SkinnedMeshComponent.h:2205 and the body array is the public
	// UPhysicsAsset::SkeletalBodySetups (PhysicsAsset.h:213).
	const UPhysicsAsset* const PhysicsAsset = Mesh->GetPhysicsAsset();
	const int32 BodyCount = PhysicsAsset ? PhysicsAsset->SkeletalBodySetups.Num() : 0;

	// ⛔ ADDED 2026-10-04: PRESENCE IS NOT ENABLEMENT.
	//
	// `BodyCount >= 1` is satisfied by a body that blocks nothing. The engine's own read of
	// the per-body switch is BodyInstance.cpp:4789-4804:
	//
	//     if (USkeletalMeshComponent* SkelMeshComp = Cast<USkeletalMeshComponent>(InOwnerComp))
	//     {
	//       ...
	//       else if (InSetup->CollisionReponse == EBodyCollisionResponse::BodyCollision_Disabled)
	//       {
	//         UseResponse.SetAllChannels(ECR_Ignore);
	//         UseCollisionEnabled = ECollisionEnabled::PhysicsOnly;
	//       }
	//
	// `InSetup->CollisionReponse` is `UBodySetupCore::CollisionReponse` (BodySetupCore.h:41,
	// spelled without the 's' in the engine). A body carrying BodyCollision_Disabled therefore
	// sets EVERY channel to ECR_Ignore and demotes itself to PhysicsOnly -- it stops blocking
	// the player outright -- while remaining a present entry in SkeletalBodySetups whose BoneName
	// resolves against the skeleton. Both of the assertions above pass. That is the shape of
	// defect this project keeps meeting: a check that is satisfied by the presence of a thing
	// rather than by the thing doing its job.
	//
	// A NOTE ON THE OLD SUSPICION, because it is worth not repeating. The flag
	// `bDisableCollisionsByDefault` does exist, but it is NOT what used to be feared and it is
	// not a property of a saved asset at all:
	//   * it is a member of `FPhysAssetCreateParams` (PhysicsAssetUtils.h:113), a GENERATION-time
	//     parameter, and it is DEFAULTED TRUE by the engine (PhysicsAssetUtils.h:56) -- so
	//     "the generator sets it true" describes stock behaviour, not a choice made here;
	//   * its only effect is PhysicsAssetUtils.cpp:124-130, `PhysAsset->DisableCollision(i,
	//     BodyIndex)` for every body against the body just created, which fills
	//     `UPhysicsAsset::CollisionDisableTable` (PhysicsAsset.h:261). That table is SELF-vs-SELF
	//     -- adjacent bones of one asset not colliding with each other, which is the desired
	//     default for a ragdoll. It does not and cannot disable the body's collision with the
	//     world, which is what the antagonist's collision with the player comes from.
	// It is still reported below, because a reader who has seen the flag mentioned deserves to
	// see its real size and its real meaning rather than have it silently dropped.
	//
	// The flag that DOES gate world collision is `CollisionReponse`, and that is what this
	// block asserts.
	int32 BodiesWithCollision = 0;
	int32 BodiesDisabled = 0;
	TArray<FString> DisabledBoneNames;
	TArray<FString> ShapelessBoneNames;
	if (PhysicsAsset != nullptr)
	{
		for (const USkeletalBodySetup* const BodySetup : PhysicsAsset->SkeletalBodySetups)
		{
			if (BodySetup == nullptr)
			{
				continue;
			}
			const FString BoneNameStr = BodySetup->BoneName.ToString();
			if (BodySetup->CollisionReponse == EBodyCollisionResponse::BodyCollision_Disabled)
			{
				++BodiesDisabled;
				DisabledBoneNames.AddUnique(BoneNameStr);
			}
			else
			{
				++BodiesWithCollision;
			}
			// A body with no simple geometry generates no shapes, so it blocks nothing even
			// with CollisionReponse enabled. AggGeom is BodySetup.h:159; GetElementCount() is
			// AggregateGeom.h:72.
			if (BodySetup->AggGeom.GetElementCount() <= 0)
			{
				ShapelessBoneNames.AddUnique(BoneNameStr);
			}
		}
	}

	AddInfo(FString::Printf(
		TEXT("mesh=%s physics_asset=%s bodies=%d"),
		*MeshAsset->GetName(),
		PhysicsAsset ? *PhysicsAsset->GetName() : TEXT("<NONE>"),
		BodyCount));
	AddInfo(FString::Printf(
		TEXT("collision_enablement: with_collision=%d disabled=%d shapeless=%d "
		     "collision_disable_table=%d (self-vs-self, NOT world collision)"),
		BodiesWithCollision, BodiesDisabled, ShapelessBoneNames.Num(),
		PhysicsAsset ? PhysicsAsset->CollisionDisableTable.Num() : 0));
	if (DisabledBoneNames.Num() > 0)
	{
		AddInfo(FString::Printf(TEXT("bodies with CollisionReponse=BodyCollision_Disabled: %s"),
		                        *FString::Join(DisabledBoneNames, TEXT(","))));
	}
	if (ShapelessBoneNames.Num() > 0)
	{
		AddInfo(FString::Printf(TEXT("bodies with an EMPTY AggGeom: %s"),
		                        *FString::Join(ShapelessBoneNames, TEXT(","))));
	}

	// THE ASSERTION. One body is the floor, not two: the design target is the two that
	// GN_Grandpa_PhysicsAsset carries (pelvis, spine_03), but the claim that must hold for any
	// future mesh swap is only that the antagonist is not made into a ghost.
	TestTrue(FString::Printf(
		TEXT("%s resolves to a PhysicsAsset with at least ONE skeletal body (found %d) -- a mesh "
			 "with no PhysicsAsset gives the antagonist no collision at all, and SetSkeletalMesh "
			 "would have dropped it silently: ApplyEndoskeletonCollision writes a profile and a "
			 "channel table and creates NO bodies"),
*MeshAsset->GetName(), BodyCount),
		BodyCount >= 1);

	// ⛔ AND NOW THE ASSERTION THAT ACTUALLY MATTERS, RUNTIME-SIDE. Added 2026-10-04.
	//
	// This test is the one that HAS a live USkeletalMeshComponent, so it is the only place in
	// the project that can read the enablement the physics scene itself uses rather than
	// inferring it from the asset. `GetBodyInstance` is
	// USkeletalMeshComponent::GetBodyInstance(FName, bool, int32), SkeletalMeshComponent.h:2017.
	// `FBodyInstance::GetCollisionEnabled(bool)` is BodyInstance.h:1274.
	//
	// Three separate ways a body can be present, resolvable, non-zero in the count, and inert
	// are asserted, because any one of them alone would leave the antagonist a ghost:
	//   * no runtime FBodyInstance was ever created for it;
	//   * CollisionReponse == BodyCollision_Disabled, which BodyInstance.cpp:4800-4804 turns
	//     into SetAllChannels(ECR_Ignore) + ECollisionEnabled::PhysicsOnly;
	//   * an empty AggGeom, which generates no shapes at all (BodySetup.h:159).
	if (PhysicsAsset != nullptr)
	{
		int32 BodiesWithShapes = 0;
		TArray<FString> NoInstance;
		TArray<FString> NoCollisionAtRuntime;
		for (const USkeletalBodySetup* const BodySetup : PhysicsAsset->SkeletalBodySetups)
		{
			if (BodySetup == nullptr)
			{
				continue;
			}
			const FString BoneNameStr = BodySetup->BoneName.ToString();
			if (BodySetup->AggGeom.GetElementCount() > 0)
			{
				++BodiesWithShapes;
			}
			const FBodyInstance* const Body = Mesh->GetBodyInstance(BodySetup->BoneName);
			if (Body == nullptr)
			{
				NoInstance.AddUnique(BoneNameStr);
				continue;
			}
			if (Body->GetCollisionEnabled() == ECollisionEnabled::NoCollision)
			{
				NoCollisionAtRuntime.AddUnique(BoneNameStr);
			}
		}

		const FString PhysName = PhysicsAsset->GetName();
		AddInfo(FString::Printf(
			TEXT("runtime: with_shapes=%d no_instance=%d no_collision=%d"),
			BodiesWithShapes, NoInstance.Num(), NoCollisionAtRuntime.Num()));

		TestEqual(FString::Printf(
			TEXT("every body in %s instantiated a runtime FBodyInstance (missing %d: %s) -- a body "
				 "with no instance is a body the physics scene never created"),
			*PhysName, NoInstance.Num(), *FString::Join(NoInstance, TEXT(","))),
			NoInstance.Num(), 0);

		TestEqual(FString::Printf(
			TEXT("no body in %s reports ECollisionEnabled::NoCollision at runtime (offending %d: "
				 "%s). BodyInstance.cpp:4800-4804 turns CollisionReponse=BodyCollision_Disabled "
				 "into SetAllChannels(ECR_Ignore) + PhysicsOnly, which is present-and-inert: the "
				 "body count stays >= 1 and the antagonist stops blocking the player"),
			*PhysName, NoCollisionAtRuntime.Num(), *FString::Join(NoCollisionAtRuntime, TEXT(","))),
			NoCollisionAtRuntime.Num(), 0);

		TestTrue(FString::Printf(
			TEXT("%s has at least one body that actually carries collision geometry (%d of %d do) "
				 "-- AggGeom is BodySetup.h:159 and an empty one generates no shapes"),
			*PhysName, BodiesWithShapes, BodyCount),
			BodiesWithShapes >= 1);
	}

	// And the bodies must be real: a PhysicsAsset whose body bones are absent from this mesh's
	// skeleton creates nothing at runtime while reporting a non-zero count here. The skeleton is
	// the one that owns the ref pose, so it is the authority on whether the bone names resolve.
	const USkeleton* const Skeleton = MeshAsset->GetSkeleton();
	if (TestNotNull(TEXT("the mesh has a skeleton"), Skeleton))
	{
		TArray<FName> Missing;
		if (PhysicsAsset != nullptr)
		{
			for (const USkeletalBodySetup* const BodySetup : PhysicsAsset->SkeletalBodySetups)
			{
				if (BodySetup == nullptr)
				{
					continue;
				}
				const FName BoneName = BodySetup->BoneName;
				// FindBoneIndex returns a plain int32 INDEX (FReferenceSkeleton), not an
				// FMeshBoneIndex, so the check is INDEX_NONE rather than !IsValid().
				if (Skeleton->GetReferenceSkeleton().FindBoneIndex(BoneName) == INDEX_NONE)
				{
					Missing.Add(BoneName);
				}
			}
		}
		TestEqual(FString::Printf(
			TEXT("every body bone in %s resolves against %s -- a body naming a bone the mesh does "
				 "not have is a body that never simulates"),
			PhysicsAsset ? *PhysicsAsset->GetName() : TEXT("<none>"),
			*Skeleton->GetName()),
			Missing.Num(), 0);
	}

	Grandpa->Destroy();
	return true;
}

// ===========================================================================
// 6. v43 SPECIFICALLY CARRIES ITS PHYSICS. This one cannot skip.
// ===========================================================================

// ⛔ WHY A SECOND, WORLD-FREE TEST, when the one above already counts bodies.
//
// The one above runs on a spawned AGNThreat, and a BARE C++ actor ships no USkeletalMesh --
// BP_Threat assigns that -- so with no mesh asset it takes the SKIP branch and reports nothing.
// That is honest but it is not a gate: a test that skips on the very configuration it is
// guarding cannot fail, and the configuration being guarded is "which mesh asset does the
// antagonist resolve to".
//
// So the claim is asserted where it is decidable with no world at all: on the MESH ASSET. It is
// written to be RED on v43 as it shipped and GREEN only once GN_Grandpa_PhysicsAsset is
// assigned to it, which is the ordering the swap depends on -- the physics asset goes on FIRST,
// then GNThreat::BeginPlay swaps the mesh, because SetSkeletalMesh rebuilds the component's
// bodies from the mesh's asset and ApplyEndoskeletonCollision creates none.
//
// MEASURED PRE-SWAP, the state this test was written against:
//     GN_Grandpa      .physics_asset = GN_Grandpa_PhysicsAsset   (2 bodies)
//     GN_Grandpa_v43  .physics_asset = None                       (0 bodies)
// so this was RED for v43 before the assignment and for exactly one reason.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatGrandpaMeshesCarryPhysicsTest,
	"NightWithGrandpa.GNThreat.Collision.GrandpaMeshesCarryPhysics",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatGrandpaMeshesCarryPhysicsTest::RunTest(const FString& Parameters)
{
	// BOTH meshes, and the shipped one is asserted too rather than only v43. A gate that only
	// watches the new asset would be satisfied by deleting the old one, and the shipped mesh is
	// still referenced by anything that does not go through BeginPlay.
	static const TCHAR* const MeshPaths[] = {
		TEXT("/Game/GN_Character/GN_Grandpa.GN_Grandpa"),
		TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"),
	};

	for (const TCHAR* const MeshPath : MeshPaths)
	{
		USkeletalMesh* const Mesh = LoadObject<USkeletalMesh>(nullptr, MeshPath);
		if (!TestNotNull(FString::Printf(TEXT("%s loads"), MeshPath), Mesh))
		{
			continue;
		}

		const UPhysicsAsset* const PhysicsAsset = Mesh->GetPhysicsAsset();
		const int32 BodyCount = PhysicsAsset ? PhysicsAsset->SkeletalBodySetups.Num() : 0;

		// ⛔ ADDED 2026-10-04: PRESENCE IS NOT ENABLEMENT, same hole as the sibling gate.
		//
		// This test is deliberately WORLD-FREE (see the block comment above), so it cannot read
		// `FBodyInstance::GetCollisionEnabled` the way MeshKeepsCollisionBodies does -- there is
		// no instantiated component here, by design. What it CAN read is the AUTHORED state,
		// and that is where the defect lives: `UBodySetupCore::CollisionReponse`
		// (BodySetupCore.h:41) is what BodyInstance.cpp:4796/:4800 branch on when the physics
		// state is built, so a body authored BodyCollision_Disabled is inert from the moment it
		// is created, in this world or any other. Asserted here so the world-free gate is not
		// satisfiable by an asset that blocks nothing.
		//
		// `CollisionDisableTable` is reported, NOT asserted, and the reason matters:
		// `bDisableCollisionsByDefault` defaults to true in FPhysAssetCreateParams
		// (PhysicsAssetUtils.h:56) and fills that table via DisableCollision (PhysicsAssetUtils.cpp
		// :124-130), which is SELF-vs-SELF -- adjacent bones of this asset not colliding with
		// each other. That is correct ragdoll behaviour and must not fail a gate.
		int32 BodiesWithCollision = 0;
		int32 BodiesWithShapes = 0;
		int32 BodiesDisabled = 0;
		TArray<FString> DisabledBoneNames;
		TArray<FString> ShapelessBoneNames;
		if (PhysicsAsset != nullptr)
		{
			for (const USkeletalBodySetup* const BodySetup : PhysicsAsset->SkeletalBodySetups)
			{
				if (BodySetup == nullptr)
				{
					continue;
				}
				const FString BoneNameStr = BodySetup->BoneName.ToString();
				if (BodySetup->CollisionReponse == EBodyCollisionResponse::BodyCollision_Disabled)
				{
					++BodiesDisabled;
					DisabledBoneNames.AddUnique(BoneNameStr);
				}
				else
				{
					++BodiesWithCollision;
				}
				if (BodySetup->AggGeom.GetElementCount() > 0)
				{
					++BodiesWithShapes;
				}
				else
				{
					ShapelessBoneNames.AddUnique(BoneNameStr);
				}
			}
		}

		AddInfo(FString::Printf(TEXT("%s: physics_asset=%s bodies=%d skeleton=%s"),
			*Mesh->GetName(),
			PhysicsAsset ? *PhysicsAsset->GetName() : TEXT("NONE"),
			BodyCount,
			Mesh->GetSkeleton() ? *Mesh->GetSkeleton()->GetName() : TEXT("none")));
		AddInfo(FString::Printf(
			TEXT("%s: collision_enablement with_collision=%d disabled=%d with_shapes=%d "
			     "shapeless=%d collision_disable_table=%d (self-vs-self, NOT world collision)"),
			*Mesh->GetName(), BodiesWithCollision, BodiesDisabled, BodiesWithShapes,
			ShapelessBoneNames.Num(),
			PhysicsAsset ? PhysicsAsset->CollisionDisableTable.Num() : 0));
		if (DisabledBoneNames.Num() > 0)
		{
			AddInfo(FString::Printf(TEXT("%s: bodies authored CollisionReponse=BodyCollision_Disabled: %s"),
			                        *Mesh->GetName(), *FString::Join(DisabledBoneNames, TEXT(","))));
		}

		// Bound to a named FString first: *Mesh->GetName() dereferences a TEMPORARY, and UE's
		// format checker (FormatStringSanErrors.inl X(SNeedsDereferencedWideString)) rejects
		// that at compile time -- it cannot tell a temporary from an lvalue.
		const FString MeshName = Mesh->GetName();

		TestTrue(FString::Printf(
			TEXT("%s carries a PhysicsAsset with at least ONE skeletal body (found %d). v43 shipped "
				 "with none: swapping the mesh without assigning GN_Grandpa_PhysicsAsset first "
				 "would have taken the antagonist from 2 bodies to 0 with no log line and no "
				 "failing test, because ApplyEndoskeletonCollision writes a collision profile and "
				 "a channel table and creates no bodies at all"),
			*MeshName, BodyCount),
BodyCount >= 1);

		// ⛔ AND THE ENABLEMENT HALF, authored-state side. Same date and same reason as the
		// sibling gate: `BodyCount >= 1` is compatible with an antagonist that blocks nothing.
		// This test is WORLD-FREE by design (see the block comment above), so there is no
		// instantiated component here and `FBodyInstance::GetCollisionEnabled` cannot be read.
		// What CAN be read is the authored state, and that is where the defect lives:
		// `UBodySetupCore::CollisionReponse` (BodySetupCore.h:41) is what
		// BodyInstance.cpp:4796/:4800 branch on when the physics state is built, so a body
		// authored BodyCollision_Disabled is inert from the moment it is created.
		TestTrue(FString::Printf(
			TEXT("%s: at least one body is authored with collision ENABLED (%d of %d). "
			     "BodyInstance.cpp:4800-4804 maps CollisionReponse=BodyCollision_Disabled to "
			     "SetAllChannels(ECR_Ignore) + PhysicsOnly, so a fully-disabled asset satisfies "
			     "BodyCount >= 1 and stops colliding with the player. Offending bones: %s"),
			*MeshName, BodiesWithCollision, BodyCount,
			*FString::Join(DisabledBoneNames, TEXT(","))),
			BodiesWithCollision >= 1);

		TestTrue(FString::Printf(
			TEXT("%s: at least one body carries collision geometry (%d of %d have a non-empty "
			     "AggGeom, BodySetup.h:159); a body with no shapes generates none. Shapeless: %s"),
			*MeshName, BodiesWithShapes, BodyCount,
			*FString::Join(ShapelessBoneNames, TEXT(","))),
			BodiesWithShapes >= 1);

		// The bodies must name bones this mesh actually has, or they exist on paper only.
		const USkeleton* const Skeleton = Mesh->GetSkeleton();
		if (TestNotNull(FString::Printf(TEXT("%s has a skeleton"), *MeshName), Skeleton)
			&& PhysicsAsset != nullptr)
		{
			TArray<FName> Missing;
			for (const USkeletalBodySetup* const BodySetup : PhysicsAsset->SkeletalBodySetups)
			{
				if (BodySetup == nullptr)
				{
					continue;
				}
				if (Skeleton->GetReferenceSkeleton().FindBoneIndex(BodySetup->BoneName) == INDEX_NONE)
				{
					Missing.Add(BodySetup->BoneName);
				}
			}
			// The expected bones are named in the message because a pass here means something
			// specific: GN_Grandpa_PhysicsAsset is documented to hold pelvis and spine_03, and
			// both meshes share GN_Grandpa_Skeleton, so those two must be the ones that resolve.
			TestEqual(FString::Printf(
				TEXT("every body bone in %s resolves against %s (expected pelvis and spine_03 from "
					 "GN_Grandpa_PhysicsAsset, shared GN_Grandpa_Skeleton)"),
				*PhysicsAsset->GetName(), *Skeleton->GetName()),
				Missing.Num(), 0);
		}
	}
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
