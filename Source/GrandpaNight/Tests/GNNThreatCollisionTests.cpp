// Night with Grandpa — unit tests for Grandpa's collision design.
//
// WHAT THIS FILE COVERS, AND WHAT IT DELIBERATELY DOES NOT
// -------------------------------------------------------
// EIGHT tests, in the order they matter:
//
//   1. The engine's "PhysicsActor" profile really is QueryAndPhysics + PhysicsBody
//      and really does block both Pawn and WorldStatic. This is what makes it a
//      usable BASE, and the WorldStatic half is also what proves the narrowing in
//      AGNThreat::ApplyEndoskeletonCollision is doing real work rather than
//      restating the profile. World-free: reads UCollisionProfile directly.
//   2. The two movement capsules: Grandpa R 44 / half-height 98 (196 cm tall),
//      the player R 34 / half-height 82 (164 cm). Asserted at :700-710; the
//      production call is GNThreat.cpp:890 InitCapsuleSize(44.0f, 98.0f).
//   3. His mesh's profile and the whole channel table, as BeginPlay leaves it.
//   4. That table is restored by a BeginPlay-style re-apply after something
//      external has clobbered it.
//   5. MeshKeepsCollisionBodies: the mesh a spawned threat actually gets carries
//      collision bodies, and they are ENABLED and SHAPED on the same bodies.
//   6. GrandpaMeshesCarryPhysics: both shipped Grandpa meshes carry a
//      PhysicsAsset whose bodies are enabled, shaped and block Pawn.
//   7. RenderedHeightMatchesTheCapsule: the mesh renders at the capsule's height.
//   8. The four animation sequences load, decode and move the bones.
//
// ⛔ "THE C++ CLASS NEVER ASSIGNS A USkeletalMesh, SO THERE ARE ZERO BODIES" IS
// RETRACTED. It was true when this header was written and it is false today:
// AGNThreat::BeginPlay unconditionally loads
// /Game/GN_Character/GN_Grandpa_v43 and calls SetSkeletalMesh
// (GNThreat.cpp:1186 LoadObject, :1190 SetSkeletalMesh; the only guard is the
// already-v43 case at :1178-1185), so a spawned AGNThreat DOES have
// a mesh and its PhysicsAsset, before and after any rebuild. Tests 5-7 are the
// body-count, enablement and rendered-height gates that premise said could not
// exist, and they pass on a bare spawned actor.
//
// What REMAINS true, and is worth keeping: these are the COMPONENT/DATA contract,
// not a solver test. Even a perfect PhysicsAsset is DATA, and the second half of
// PHYSICS_REBUILD.md 6.3 is the proof that data alone is not enough: with
// CharacterMesh - QueryOnly, Pawn=Ignore - 11 perfect bodies still do not stop
// the player. So a green run of this file means "the profile and the bodies are
// right"; it does NOT mean "the physics is fixed". The gate is: (1) run this
// suite, (2) confirm PHYSICS_REBUILD.md 7 V1's body count in the editor, (3) do
// the PIE walk-into-the-arm test from 7 V2, which is the only assertion in the
// whole chain that can observe all three at once.
//
// WHAT IS NOT COVERED HERE, AND WHY
// ---------------------------------
//   * PossessedBy's `SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore)` on the
//     capsule (GNThreat.cpp:1507). That needs a controller, and a controller needs
//     an AI system and a navmesh — a level, not a unit test. It is a PIE
//     regression, not a unit assertion.
//   * Whether a limb rod actually stops the player's capsule in the solver. That
//     needs two physics bodies and a swept move, i.e. a running game. This file
//     asserts the configuration that makes it possible.
//   * Chaos Cloth (todo #9). The PhysicsBody=Ignore entry in the table is argued
//     from PHYSICS_REBUILD.md 3.3's own overlap figures, but cloth has no
//     collision system in this project yet, so nothing can be asserted.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED UE 5.9 HEADER
// -------------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4773-4778 (the same
// tokens the 5.8.3 header had at :4297-4302):
//
//     #define IMPLEMENT_SIMPLE_AUTOMATION_TEST( TClass, PrettyName, TFlags ) \
//         IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE(TClass, FAutomationTestBase, \
//             PrettyName, TFlags, __FILE__, __LINE__) \
//         namespace { TClass TClass##AutomationTestInstance( TEXT(#TClass) ); }
//
// …which expands through the macro at :4595-4612. That one is where the two
// static_asserts live, and they are the reason the flag choice below is not
// arbitrary:
//
//   :4601  static_assert(!!((TFlags) & EAutomationTestFlags_ApplicationContextMask),
//              "AutomationTest has no application flag. It shouldn't run.")
//   :4602-4608  static_assert( one of exactly-one-of
//              SmokeFilter | EngineFilter | ProductFilter | PerfFilter |
//              StressFilter | NegativeFilter, from EAutomationTestFlags_FilterMask )
//
// and the masks, quoted:
//
//   :151  EAutomationTestFlags_ApplicationContextMask = EditorContext |
//         ClientContext | ServerContext | CommandletContext | ProgramContext
//   :156  EAutomationTestFlags_FilterMask = SmokeFilter | EngineFilter |
//         ProductFilter | PerfFilter | StressFilter | NegativeFilter
//
// So: at least one application context (chosen below) and EXACTLY ONE filter
// flag. ProductFilter, not EngineFilter, because these assert a PROJECT design
// decision rather than engine behaviour — the same call GNAudioDirectorTests.cpp:89-92
// makes. EditorContext | CommandletContext because the whole file is headless by
// construction and needs nothing from a game window or a LocalPlayer, so
// ClientContext is deliberately absent. It does NOT set NonNullRHI (:106), so it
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
// COMPILED AND EXECUTED. This section used to say "NOT YET EXECUTED ... compiled
// by nothing and run by nothing", and that was true only on the day the file was
// written, in a pass where the build was off limits. It is not true now: the
// file is part of the module and its tests are on the automation roster, so every
// full suite run compiles and executes them (current counts: BUILD_REPORT.md).
// Every engine API called below was re-read against the installed UE 5.9 source
// for this revision, and the citation is at the call site.
//
// What was genuinely unproven when the file was written, and is now settled by
// the runs: FScopedTestWorld builds a world with a non-null physics scene, and
// the six world-backed tests execute rather than skipping. If IsUsable() is ever
// false they still SKIP with a warning naming the reason - a skipped run is
// visible in the log, not a silent pass - but the expected state is that they
// run.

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
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNNThreatCollisionTestPrivate
{
	// Quoted in the file header. Exactly one filter (ProductFilter, AutomationTest.h:140),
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
		// ⛔ THE PROFILE *NAME* HAS NOW MOVED TWICE, AND BOTH MOVES ARE THE
		// ENGINE BEHAVING AS DESIGNED. The history matters because it is how
		// this assertion was twice written against the product that no longer
		// exists.
		//
		// (a) It first asserted PhysicsActor and observed Custom. Against the
		//     OLD product that was correct: ApplyEndoskeletonCollision set the
		//     PhysicsActor profile and then narrowed five channels by hand, and
		//     ANY SetResponseToChannel invalidates the name by design —
		//         BodyInstance.cpp:572  FBodyInstance::SetResponseToChannel
		//         BodyInstance.cpp:574      if (CollisionResponses.SetResponse(...))
		//         BodyInstance.cpp:576          InvalidateCollisionProfileName();
		//         BodyInstance.cpp:565  void FBodyInstance::InvalidateCollisionProfileName()
		//         BodyInstance.cpp:567      CollisionProfileName = ...CustomCollisionProfileName;
		// (b) It then asserted Custom, which was right for that hand-narrowing
		//     product and became wrong in w19, when the table moved into
		//     Config/DefaultEngine.ini as the named profile "GN_Endoskeleton".
		//
		// THE CURRENT PRODUCT, read from the source rather than assumed:
		// ApplyEndoskeletonCollision (GNThreat.cpp:1022) resolves the named row
		// through UCollisionProfile::Get()->GetProfileTemplate and applies it in
		// ONE write, SetCollisionProfileName (GNThreat.cpp:1074-1079). NO
		// per-channel write runs on that success path, so
		// InvalidateCollisionProfileName is never reached and the name STAYS
		// "GN_Endoskeleton". Custom is now the FALLBACK receipt only: when the
		// ini row is absent (GNThreat.cpp:1080-1141) the function applies
		// PhysicsActor and re-creates the six-entry table by hand, and that
		// branch - by design - reads profile=Custom in the BeginPlay line
		// (GNThreat.cpp:1066-1073). So this assertion now pins WHICH PATH RAN,
		// and it fails with Custom exactly when the ini row has gone missing.
		//
		// The per-channel assertions below are still the authority on the TABLE:
		// the object type pins the PhysicsActor half and the channel list pins
		// the five narrowed entries and the inherited ones, including the
		// un-narrowed channels that must still equal what PhysicsActor declares.
		static const FName GNEndoskeletonProfileName(TEXT("GN_Endoskeleton"));
		Test.TestEqual(TEXT("the profile NAME reads GN_Endoskeleton, because the w19 product applies the "
			"named ini row in ONE write (GNThreat.cpp:1074-1079) and narrows no channel on that path — "
			"Custom is the FALLBACK receipt for a missing ini row (:1080-1141), not the success state"),
			Mesh->GetCollisionProfileName(), GNEndoskeletonProfileName);

		// FAutomationTestBase::TestEqual's non-template overloads are
		// AutomationTest.h:2124-2142 (int32, int64, SIZE_T, float, double, FVector,
		// FTransform, FRotator, FColor, FLinearColor, TCHAR*, FStringView, FString,
		// FUtf8StringView, FText, FName). A same-type template also exists at
		// :2325, but its failure path (:2297-2306) prints "The two values are not
		// equal." with NO values for any type that has no ToString, so an enum
		// pair reaching it compiles and reports nothing useful. Every enum
		// comparison below is therefore cast to int32 explicitly: that selects the
		// int32 overload at :2124 and makes a failure message name both numbers.
		// The cast is a diagnostic choice, not a workaround for a missing overload.
		//
		// QueryAndPhysics, not QueryOnly. EngineTypes.h:1811/:1817 documents
		// QueryOnly as "Only used for spatial queries (raycasts, sweeps, and
		// overlaps). Cannot be used for simulation (rigid body, constraints)",
		// and the intersection matrix at EngineTypes.h:1895 resolves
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

		// THE PER-CHANNEL AUTHORITY, which the name assertion above cannot
		// replace. The name says WHICH PATH RAN (the named ini row vs the
		// hand-written fallback); it says nothing about what the table actually
		// contains. This asks the question that matters: is every channel equal
		// to the PhysicsActor template, with the five documented narrowings
		// applied and NOTHING ELSE moved?
		//
		// The named row is DESIGNED as PhysicsActor's semantics written down -
		// its own comment says so (GNThreat.cpp:1056-1064: "The profile itself
		// is PhysicsActor's semantics written down") - so comparing the live
		// component against the PhysicsActor template is still the independent
		// statement, and it fails if a sixth channel is narrowed by accident,
		// which a name check cannot see at all. UCollisionProfile::Get() is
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
//    stops being what BaseEngine.ini:3115 says, every other test here is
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

	// FCollisionResponseContainer::GetResponse is EngineTypes.h:1768. The
	// profile's empty CustomResponses means every channel takes the default,
	// which is ECR_Block: FCollisionResponseTemplate default-constructs its
	// ResponseToChannels (CollisionProfile.h:65, ctor declared :82) and the
	// container's default ctor sets every channel to ECR_Block
	// (EngineTypes.h:1754-1755), so both of these hold — and the WorldStatic one is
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
	// BaseEngine.ini:3114, verbatim:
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
	// block. BaseEngine.ini:3112:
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

	// GNThreat.cpp:890 - InitCapsuleSize(44.0f, 98.0f). UCapsuleComponent's
	// accessor pair is CapsuleComponent.h:202 and :208.
	TestEqual(TEXT("Grandpa capsule radius is 44"), GrandpaCapsule->GetScaledCapsuleRadius(), 44.0f);
	TestEqual(TEXT("Grandpa capsule HALF-height is 98"), GrandpaCapsule->GetScaledCapsuleHalfHeight(), 98.0f);

	// Stated separately and deliberately: 98 is the half-height, so 196 is the
	// TOTAL. PHYSICS_REBUILD.md 6.3 records that an earlier audit read 192 as a
	// half-height and was wrong by 2x; this assertion exists so that mistake
	// cannot be reintroduced silently.
	TestEqual(TEXT("Grandpa capsule total height is 196, NOT a half-height of 196"),
		GrandpaCapsule->GetScaledCapsuleHalfHeight() * 2.0f, 196.0f);

	// The other half of the pair, so the asymmetry the design leans on is pinned:
	// a 196 cm antagonist against a 164 cm child, with the child's capsule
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

	// GNCharacter.cpp:47 — InitCapsuleSize(34.0f, 82.0f).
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
	// (1) and (3) were made against the OLD product, and they are the same
	// rule: ApplyEndoskeletonCollision used to set PhysicsActor and then narrow
	// five channels by hand, and ANY SetResponseToChannel renames the profile to
	// Custom, by design —
	//     BodyInstance.cpp:572  FBodyInstance::SetResponseToChannel
	//     BodyInstance.cpp:576      InvalidateCollisionProfileName();
	//     BodyInstance.cpp:567          CollisionProfileName = ...CustomCollisionProfileName;
	// The w19 product no longer narrows on the success path: it applies the
	// named ini row "GN_Endoskeleton" in ONE write (GNThreat.cpp:1074-1079), so
	// the name survives as GN_Endoskeleton; Custom is now the FALLBACK receipt
	// for a missing ini row (:1080-1141). What still holds from that history is
	// (3): the simulated Blueprint clobber below narrows a channel itself, so it
	// invalidates the NoCollision name set two lines above it. The NAME is not a
	// stable witness of a simulated clobber — the CHANNEL assertions are.
	//
	// (2) is a different matter, and it is a REPORT rather than a rewrite.
	// GNThreat.cpp:1299-1315 documents that the constructor's channel table is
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
		TEXT("pre-BeginPlay state: profile name '%s' (GN_Endoskeleton is the named-profile success ")
		TEXT("path, GNThreat.cpp:1074-1079; Custom is the fallback receipt for a missing ini row, ")
		TEXT(":1080-1141), WorldStatic=%d, Pawn=%d. GNThreat.cpp:1299-1315 predicts ")
		TEXT("WorldStatic=Block (0) from a PostInitProperties profile re-read; this run observed %d. ")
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

	// ⛔ F9/F11, FIXED 2026-12-06 (w99 RV23). This branch used to say "SKIPPED ... not a pass
	// and not a failure" and return true. Both halves were wrong:
	//   * `TestNotNull` records an ERROR when the pointer is null, and a UE 5.9 automation test
	//     is successful only if it has no errors (AutomationTest.cpp:1508), so the branch was a
	//     HARD FAILURE no matter what it returned;
	//   * "a bare C++ actor ships no mesh" is retracted. BeginPlay unconditionally loads v43 and
	//     calls SetSkeletalMesh (GNThreat.cpp:1186/:1190), so a null asset here means the swap
	//     itself failed -- which is exactly what this gate should fail on.
	// The return is `false` for consistency with every other failure path in the file; the
	// verdict is already decided by the error above.
	TestNotNull(TEXT(
		"the threat has a USkeletalMesh asset (the BeginPlay v43 swap at GNThreat.cpp:1186-1190 "
		"must have assigned it)"),
		MeshAsset);
	if (MeshAsset == nullptr)
	{
		AddInfo(TEXT("body count NOT evaluated: no skeletal mesh asset. The error above already "
					 "makes this test RED; this is not a skip."));
		Grandpa->Destroy();
		return false;
	}

	// GetPhysicsAsset() is SkinnedMeshComponent.h:2205 and the body array is the public
	// UPhysicsAsset::SkeletalBodySetups (PhysicsAsset.h:213).
	const UPhysicsAsset* const PhysicsAsset = Mesh->GetPhysicsAsset();
	const int32 BodyCount = PhysicsAsset ? PhysicsAsset->SkeletalBodySetups.Num() : 0;

	// ⛔ ADDED 2026-10-04: PRESENCE IS NOT ENABLEMENT.
	//
	// `BodyCount >= 1` is satisfied by a body that blocks nothing. The engine's own read of
	// the per-body switch is BodyInstance.cpp:4816-4831; the arm that maps
	// CollisionReponse == BodyCollision_Disabled is :4827-4830:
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
	int32 BodiesEnabledAndShaped = 0;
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
			const bool bEnabled =
				BodySetup->CollisionReponse != EBodyCollisionResponse::BodyCollision_Disabled;
			if (bEnabled)
			{
				++BodiesWithCollision;
			}
			else
			{
				++BodiesDisabled;
				DisabledBoneNames.AddUnique(BoneNameStr);
			}
			// A body with no simple geometry generates no shapes, so it blocks nothing even
			// with CollisionReponse enabled. AggGeom is BodySetup.h:159; GetElementCount() is
			// AggregateGeom.h:72. Enabled and shaped are counted on the SAME body on purpose:
			// one enabled-but-empty body plus one shaped-but-disabled body used to satisfy
			// two independent counts while nothing in the asset could block.
			const bool bShaped = BodySetup->AggGeom.GetElementCount() > 0;
			if (!bShaped)
			{
				ShapelessBoneNames.AddUnique(BoneNameStr);
			}
			if (bEnabled && bShaped)
			{
				++BodiesEnabledAndShaped;
			}
		}
	}

	AddInfo(FString::Printf(
		TEXT("mesh=%s physics_asset=%s bodies=%d"),
		*MeshAsset->GetName(),
		PhysicsAsset ? *PhysicsAsset->GetName() : TEXT("<NONE>"),
		BodyCount));
	AddInfo(FString::Printf(
		TEXT("collision_enablement: with_collision=%d disabled=%d enabled_and_shaped=%d shapeless=%d "
		     "collision_disable_table=%d (self-vs-self, NOT world collision)"),
		BodiesWithCollision, BodiesDisabled, BodiesEnabledAndShaped, ShapelessBoneNames.Num(),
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

	// ⛔ F1, FIXED 2026-12-06 (w99 RV23): THE COUNTS ABOVE USED TO GO NOWHERE BUT AddInfo.
	// A PhysicsAsset whose every body is CollisionReponse=BodyCollision_Disabled passed
	// every assertion in this test: BodyCount >= 1 (present), NoInstance == 0 (instances
	// exist), the old runtime NoCollision check == 0 (the engine maps Disabled to
	// PhysicsOnly - BodyInstance.cpp:4827-4830 - NEVER NoCollision, so that check could not
	// fire for the configuration it named) and BodiesWithShapes >= 1 (geometry exists).
	// The antagonist blocks nothing and the gate was green. These two assertions are the
	// missing leg, and they are asserted on the ASSET as well as at runtime below.
	TestEqual(FString::Printf(
		TEXT("no body in %s is authored BodyCollision_Disabled (%d are: %s). A disabled body is "
			 "demoted to PhysicsOnly + all-channels-Ignore at runtime, so it stops blocking the "
			 "player while remaining a present, resolvable, shaped entry"),
		PhysicsAsset ? *PhysicsAsset->GetName() : TEXT("<none>"),
		BodiesDisabled, *FString::Join(DisabledBoneNames, TEXT(","))),
		BodiesDisabled, 0);

	// Enabled AND shaped, on the SAME body. Two independent counts over all bodies let an
	// enabled-but-empty body plus a disabled-but-shaped body satisfy both while nothing in
	// the asset can block.
	TestTrue(FString::Printf(
		TEXT("%s has at least one body that is BOTH enabled and shaped (%d of %d do) -- enabled "
			 "and shaped counted on different bodies can both be non-zero while nothing blocks"),
		PhysicsAsset ? *PhysicsAsset->GetName() : TEXT("<none>"),
		BodiesEnabledAndShaped, BodyCount),
		BodiesEnabledAndShaped >= 1);

	// ⛔ AND NOW THE ASSERTION THAT ACTUALLY MATTERS, RUNTIME-SIDE. Added 2026-10-04.
	//
	// This test is the one that HAS a live USkeletalMeshComponent, so it is the only place in
	// the project that can read the enablement the physics scene itself uses rather than
	// inferring it from the asset. `GetBodyInstance` is
	// USkeletalMeshComponent::GetBodyInstance(FName, bool, int32), SkeletalMeshComponent.h:2011.
	// `FBodyInstance::GetCollisionEnabled(bool)` is BodyInstance.h:1275.
	//
	// Four separate ways a body can be present, resolvable, non-zero in the count, and inert
	// are asserted, because any one of them alone would leave the antagonist a ghost:
	//   * no runtime FBodyInstance was ever created for it;
	//   * CollisionReponse == BodyCollision_Disabled, which BodyInstance.cpp:4827-4830 turns
	//     into SetAllChannels(ECR_Ignore) + ECollisionEnabled::PhysicsOnly. NOTE the runtime
	//     value is PhysicsOnly, NEVER NoCollision - the old check here compared against
	//     NoCollision and therefore could not fire for the configuration it named;
	//   * an empty AggGeom, which generates no shapes at all (BodySetup.h:159);
	//   * a runtime body that does not BLOCK ECC_Pawn, which is the one thing the whole
	//     collision table exists to do. This replaces the broken NoCollision proxy above.
	if (PhysicsAsset != nullptr)
	{
		int32 BodiesWithShapes = 0;
		TArray<FString> NoInstance;
		TArray<FString> NotBlockingPawn;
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
			if (Body->GetResponseToChannel(ECC_Pawn) != ECR_Block)
			{
				NotBlockingPawn.AddUnique(BoneNameStr);
			}
		}

		const FString PhysName = PhysicsAsset->GetName();
		AddInfo(FString::Printf(
			TEXT("runtime: with_shapes=%d no_instance=%d not_blocking_pawn=%d"),
			BodiesWithShapes, NoInstance.Num(), NotBlockingPawn.Num()));

		TestEqual(FString::Printf(
			TEXT("every body in %s instantiated a runtime FBodyInstance (missing %d: %s) -- a body "
				 "with no instance is a body the physics scene never created"),
			*PhysName, NoInstance.Num(), *FString::Join(NoInstance, TEXT(","))),
			NoInstance.Num(), 0);

		TestEqual(FString::Printf(
			TEXT("every instantiated body in %s BLOCKS ECC_Pawn at runtime (offending %d: %s). "
				 "This is the assertion the old NoCollision check could not make: "
				 "BodyInstance.cpp:4827-4830 turns CollisionReponse=BodyCollision_Disabled into "
				 "SetAllChannels(ECR_Ignore) + PhysicsOnly, which is present-and-inert"),
			*PhysName, NotBlockingPawn.Num(), *FString::Join(NotBlockingPawn, TEXT(","))),
			NotBlockingPawn.Num(), 0);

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
// The one above asserts one spawned actor's runtime state. This one asserts BOTH shipped MESH
// ASSETS directly, with no world at all, so a broken asset is red even when the world fixture
// cannot run — and the shipped GN_Grandpa is checked too, not only v43, because a gate that
// watched only the new asset would be satisfied by deleting the old one.
//
// (This paragraph used to say the spawned actor takes a SKIP branch because "a bare C++ actor
// ships no USkeletalMesh -- BP_Threat assigns that". That is retracted: BeginPlay loads v43
// and calls SetSkeletalMesh itself, GNThreat.cpp:1186/:1190, and the sibling test depends on
// exactly that. The branch was also a hard failure, not a skip — see F9 there.)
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
		// (BodySetupCore.h:41) is what BodyInstance.cpp:4823/:4827 branch on when the physics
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
		int32 BodiesEnabledAndShaped = 0;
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
				const bool bEnabled =
					BodySetup->CollisionReponse != EBodyCollisionResponse::BodyCollision_Disabled;
				if (bEnabled)
				{
					++BodiesWithCollision;
				}
				else
				{
					++BodiesDisabled;
					DisabledBoneNames.AddUnique(BoneNameStr);
				}
				const bool bShaped = BodySetup->AggGeom.GetElementCount() > 0;
				if (bShaped)
				{
					++BodiesWithShapes;
				}
				else
				{
					ShapelessBoneNames.AddUnique(BoneNameStr);
				}
				// F8: counted on the SAME body. Two independent counts let an
				// enabled-but-empty body plus a disabled-but-shaped one satisfy both
				// while nothing in the asset can block.
				if (bEnabled && bShaped)
				{
					++BodiesEnabledAndShaped;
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
			     "enabled_and_shaped=%d shapeless=%d collision_disable_table=%d "
			     "(self-vs-self, NOT world collision)"),
			*Mesh->GetName(), BodiesWithCollision, BodiesDisabled, BodiesWithShapes,
			BodiesEnabledAndShaped, ShapelessBoneNames.Num(),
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
		// BodyInstance.cpp:4823/:4827 branch on when the physics state is built, so a body
		// authored BodyCollision_Disabled is inert from the moment it is created.
		TestTrue(FString::Printf(
			TEXT("%s: at least one body is authored with collision ENABLED (%d of %d). "
			     "BodyInstance.cpp:4827-4830 maps CollisionReponse=BodyCollision_Disabled to "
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

		// ⛔ F8, FIXED 2026-12-06 (w99 RV23). The two gates above are INDEPENDENT counts over
		// all bodies, so one enabled-but-empty body plus one disabled-but-shaped body
		// satisfies both while nothing in the asset can block. This is the conjunction their
		// messages describe and the previous code did not assert. It cannot weaken either
		// gate: a body that is enabled AND shaped implies both counts are non-zero.
		// The runtime half of F8 — that the instantiated bodies BLOCK ECC_Pawn — is asserted
		// over every body in MeshKeepsCollisionBodies (the `not_blocking_pawn` gate), which
		// includes any body counted here.
		TestTrue(FString::Printf(
			TEXT("%s: at least one body is BOTH authored with collision enabled AND carries a "
			     "non-empty AggGeom (%d of %d do) — enabled and shaped on different bodies can "
			     "both be non-zero while nothing in the asset can block"),
			*MeshName, BodiesEnabledAndShaped, BodyCount),
			BodiesEnabledAndShaped >= 1);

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

// ===========================================================================
// N. The RENDERED height, which is the one number no earlier test touched.
//
// WHY THIS EXISTS: the capsule is asserted at 196 cm above (half-height 98) and
// the mesh is whatever the asset says it is -- nothing tied the two together.
// v43 measured 325.1 cm (USkeletalMesh::GetBounds().BoxExtent.Z 162.554 x 2)
// against a 196 cm capsule with runtime scale 1.0, which is why every PIE
// capture framed his shins. GNThreat.cpp derives the correction from the asset
// bounds and the capsule height (GNThreat.cpp:1279-1285); this gate asserts the
// rendered result, not the code path.
//
// PROVEN LOAD-BEARING by deleting that block: raw 325.1 cm at scale 1.0 leaves
// |rendered - capsule| = 129.1 cm and the tracking assertion below goes red.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatMeshRenderedHeightTest,
	"NightWithGrandpa.GNThreat.Mesh.RenderedHeightMatchesTheCapsule",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatMeshRenderedHeightTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	FScopedTestWorld World(TEXT("GNNThreatMeshRenderedHeight"), /*bInDeferBeginPlay=*/false);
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

	// BeginPlay is where both the mesh swap and the scale correction run, so a
	// world that silently skipped it would make every assertion below a no-op.
	TestTrue(TEXT("BeginPlay ran, so the mesh swap and the scale correction both executed"),
		Grandpa->HasActorBegunPlay());

	USkeletalMeshComponent* const MeshComp = Grandpa->GetMesh();
	if (!TestNotNull(TEXT("the threat has a mesh component"), MeshComp))
	{
		return false;
	}

	const USkeletalMesh* const Mesh = MeshComp->GetSkeletalMeshAsset();
	if (!TestNotNull(TEXT("the mesh component carries a skeletal mesh"), Mesh))
	{
		return false;
	}

	// USkeletalMesh::GetBounds() is the imported reference-pose box (SkeletalMesh.h);
	// GetRelativeScale3D() is the component's own scale (SceneComponent.h). Their
	// product is what the renderer draws, given an actor scale of 1.
	const double MeshHeightCm = 2.0 * Mesh->GetBounds().BoxExtent.Z;
	const double ScaleZ = MeshComp->GetRelativeScale3D().Z;
	const double RenderedCm = MeshHeightCm * ScaleZ;
	const double CapsuleCm = Grandpa->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 2.0;

	TestTrue(FString::Printf(TEXT("the mesh has a measurable height (%.1f cm raw)"), MeshHeightCm),
		MeshHeightCm > 50.0);

	// ⛔ THE HARDCODED 180..205 BAND IS GONE (w99 RV23-F14). It was a layout
	// constant, not a property of the design: retune the capsule to 210 and the
	// derivation keeps the delta at 0 while the band falsely fails. The tracking
	// assertion below is the real gate and is strictly stronger -- it compares the
	// rendered height against the capsule the code derives it from, so it follows a
	// retune instead of fighting it.
	AddInfo(FString::Printf(
		TEXT("rendered height: %s is %.1f cm raw, component scale %.4f, rendered %.1f cm, ")
		TEXT("capsule %.1f cm"),
		*Mesh->GetName(), MeshHeightCm, ScaleZ, RenderedCm, CapsuleCm));

	// "The scale is derived from the capsule and therefore tracks it" -- and this
	// assertion catches both a missing derivation (325.1 vs 196, delta 129.1) and a
	// derivation that targets the wrong height.
	TestTrue(FString::Printf(
		TEXT("the rendered height tracks the capsule (%.1f vs %.1f cm, |delta| %.2f)"),
		RenderedCm, CapsuleCm, FMath::Abs(RenderedCm - CapsuleCm)),
		FMath::Abs(RenderedCm - CapsuleCm) <= 1.0);

	return true;
}


// ===========================================================================
// O. Do the four sequences carry a bone SCALE?
//
// WHY THIS EXISTS. Two captures disagree in a way that has only two possible
// carriers. The REFERENCE pose of GN_Grandpa_v43 renders as clean tapered tubes
// (Research/evidence/w94_cmanim3_reference_pose.png). The ANIMATED v43 renders as
// a bundle of flat blades (Saved/shots/w95_cloak_full_a000_f226.png). A reference
// pose is identity by construction -- RefBonePose composed with its own inverse is
// the identity -- so the authored geometry is fine and the difference is entirely
// the pose the sequence applies. A bone scale far from 1 is the one mechanism that
// turns a limb into a blade, and this project has already shipped exactly that:
// 100x on GN_Endo, baked as a metre->cm conversion (Research/w94_anim_fix_2026-
// 11-07.md). The A/B in _staging/w97_mesh_ab.json closes the other door -- the OLD
// mesh, same skeleton, same sequences, splinters identically -- so the carrier is
// the shared skeleton/sequence, not the v43 skinning.
//
// ⛔ TWO INSTRUMENTS FAILED FIRST, AND BOTH FAILED GREEN, WHICH IS THE POINT.
//   1. Spawning a threat, playing each sequence and reading
//      GetComponentSpaceTransforms() reported every bone at exactly the reference
//      pose on all four sequences. Cause: a skeletal mesh in this -nullrhi world
//      never ticks its pose (VisibilityBasedAnimTickOption defaults to
//      OnlyTickPoseWhenRendered, and forcing AlwaysTickPoseAndRefreshBones did not
//      revive it either -- largest bone move 0.00 cm). A green that measured
//      nothing.
//   2. Reading IAnimationDataModel::GetBoneTrackByIndex reported 25 bone tracks
//      and ZERO position keys, ZERO scale keys on all four sequences
//      (_staging/testrun_animscale3_nullrhi.log.copy). These assets carry a
//      compressed runtime stream and no authored model, so the editor-side model is
//      empty and says nothing.
//
// WHAT THIS DOES INSTEAD. Samples the COMPRESSED stream the runtime actually plays:
// UAnimSequence::GetBoneTransform (AnimSequence.h:508) with bUseRawData=false, per
// skeleton bone, at several times through the clip, and reports the worst scale
// deviation with the bone that owns it. No world, no rendering, no tick -- nothing
// to be vacuous about, because the control asserts that bones and samples were
// actually read.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNThreatAnimBoneScaleTest,
	"NightWithGrandpa.GNThreat.Mesh.AnimationsDoNotScaleBones",
	GNNThreatCollisionTestPrivate::GNThreatCollisionTestFlags)

bool FGNNThreatAnimBoneScaleTest::RunTest(const FString& Parameters)
{
	using namespace GNNThreatCollisionTestPrivate;

	// The bone table comes from the mesh that is skinned to the sequences. All three
	// assets (v43, the old GN_Grandpa and every sequence) point at
	// GN_Grandpa_Skeleton -- measured, _staging/w97_anim_binding.json -- so the table
	// this walks is the table they animate.
	USkeletalMesh* const Mesh = LoadObject<USkeletalMesh>(nullptr,
		TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"));
	if (!TestNotNull(TEXT("the shipped mesh loads"), Mesh))
	{
		return false;
	}

	const FReferenceSkeleton& RefSkeleton = Mesh->GetRefSkeleton();
	const int32 NumBones = RefSkeleton.GetNum();
	if (!TestTrue(FString::Printf(TEXT("the mesh has a bone table (bones=%d)"), NumBones), NumBones > 0))
	{
		return false;
	}

	const TCHAR* const Sequences[] = {
		TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"),
		TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"),
		TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge.GN_Grandpa_Anim_GN_Endo_GN_Charge"),
		TEXT("/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab.GN_Grandpa_Anim_GN_Endo_GN_Grab"),
	};

	int32 GrandSamples = 0;
	TArray<FString> FingerprintNames;
	TArray<double> Fingerprints;

	for (const TCHAR* const Path : Sequences)
	{
		UAnimSequence* const Sequence = LoadObject<UAnimSequence>(nullptr, Path);
		if (!TestNotNull(FString::Printf(TEXT("sequence loads: %s"), Path), Sequence))
		{
			continue;
		}

		const double Length = Sequence->GetPlayLength();
		// Three times through the clip, and the last one is short of the end so a
		// looping clip is not sampled past its data.
		const double Times[] = { 0.0, Length * 0.5, FMath::Max(0.0, Length - KINDA_SMALL_NUMBER) };

		double WorstScaleDeviation = 0.0;
		FString WorstScaleBone;
		FVector WorstScale(1.0, 1.0, 1.0);
		int32 WorstScaleBoneIndex = INDEX_NONE;
		double WorstTime = 0.0;

		// The largest local bone translation, reported as context: a metres-vs-cm
		// mismatch shows up here even when the scale is clean.
		double MaxTranslationCm = 0.0;
		FString MaxTranslationBone;

		// ⛔ SECOND CONTROL, and it exists because the first sample table came back
		// IDENTICAL across all four clips (pelvis 95.0 cm, worst bone 'jaw', worst
		// deviation 0.0000 everywhere). Four different animations cannot produce the
		// same pose, so an identical table is the signature of an instrument that is
		// being handed the REFERENCE pose by a fallback path instead of decoding the
		// clip. These two numbers make that impossible to miss:
		//   * PoseDeltaCm  -- how far the bones move between t=0 and t=mid WITHIN the
		//                     clip (zero means nothing was decoded),
		//   * Fingerprint  -- a per-clip sum over every bone, compared ACROSS clips
		//                     after the loop; two different clips must not match.
		double PoseDeltaCm = 0.0;
		FString PoseDeltaBone;
		double Fingerprint = 0.0;

		// ⛔ THIRD CONTROL, and it is the one that says what the RENDERED pose is.
		// The two numbers above are both about the clip; neither says whether the clip
		// agrees with the BIND pose the mesh was skinned in. Four captures now show him
		// in a wide, splayed stance with the cloak hanging to his knees, and the honest
		// question is whether that stance is the authored bind pose or something a
		// sequence imposes. A reference pose is identity by construction, so this delta
		// IS the answer: near-zero means the geometry renders as authored and the look
		// is the asset, not the animation.
		const TArray<FTransform>& RefPose = RefSkeleton.GetRefBonePose();
		double BindPoseDeltaCm = 0.0;
		FString BindPoseDeltaBone;
		double BindPoseAngleDeg = 0.0;
		FString BindPoseAngleBone;
		TArray<FVector> PoseAtZero;
		PoseAtZero.Reserve(NumBones);

		// ⛔ FOURTH MEASUREMENT, added because the three above cannot answer it. The
		// intra-clip metric compares TRANSLATIONS, which are constant on every non-root
		// bone by construction -- so a clip frozen in rotation still reports 0.0 cm and
		// "the clips are static" is neither refuted nor supported. This one compares each
		// bone's rotation against ITS OWN rotation at Times[0] and counts the bones that
		// actually move, with the deltas restricted to the clip's own two endpoints so
		// a looping clip is not credited for motion it does not have.
		TArray<FQuat> RotAtZero;
		RotAtZero.Reserve(NumBones);
		TArray<double> RotPerBoneDelta;
		RotPerBoneDelta.Reserve(NumBones);
		double RotDeltaDeg = 0.0;
		FString RotDeltaBone;
		double RotDeltaTime = 0.0;

		int32 Samples = 0;

		for (const double Time : Times)
		{
			FAnimExtractContext Context;
			Context.CurrentTime = Time;
			Context.bExtractRootMotion = false;
			Context.bLooping = true;

			for (int32 BoneIndex = 0; BoneIndex < NumBones; ++BoneIndex)
			{
				FTransform BoneTransform;
				Sequence->GetBoneTransform(BoneTransform, FSkeletonPoseBoneIndex(BoneIndex), Context,
					/*bUseRawData=*/false);
				++Samples;

				const FVector S = BoneTransform.GetScale3D();
				const double Deviation = FMath::Max3(
					FMath::Abs(S.X - 1.0), FMath::Abs(S.Y - 1.0), FMath::Abs(S.Z - 1.0));
				if (Deviation > WorstScaleDeviation)
				{
					WorstScaleDeviation = Deviation;
					WorstScaleBone = RefSkeleton.GetBoneName(BoneIndex).ToString();
					WorstScaleBoneIndex = BoneIndex;
					WorstScale = S;
					WorstTime = Time;
				}

				const double TranslationCm = BoneTransform.GetTranslation().Size();
				if (TranslationCm > MaxTranslationCm)
				{
					MaxTranslationCm = TranslationCm;
					MaxTranslationBone = RefSkeleton.GetBoneName(BoneIndex).ToString();
				}

				// Reference position of this bone at t=0, so the intra-clip delta can be
				// measured on the same bone rather than across different ones.
				if (Time == Times[0])
				{
					PoseAtZero.SetNum(NumBones);
					PoseAtZero[BoneIndex] = BoneTransform.GetTranslation();
					RotAtZero.SetNum(NumBones);
					RotAtZero[BoneIndex] = BoneTransform.GetRotation();
					RotPerBoneDelta.SetNum(NumBones);
					RotPerBoneDelta[BoneIndex] = 0.0;

					if (RefPose.IsValidIndex(BoneIndex))
					{
						const FTransform& Bind = RefPose[BoneIndex];
						const double BindDelta = FVector::Dist(BoneTransform.GetTranslation(),
							Bind.GetTranslation());
						const double BindAngle = FMath::RadiansToDegrees(
							BoneTransform.GetRotation().AngularDistance(Bind.GetRotation()));
						if (BindDelta > BindPoseDeltaCm)
						{
							BindPoseDeltaCm = BindDelta;
							BindPoseDeltaBone = RefSkeleton.GetBoneName(BoneIndex).ToString();
						}
						if (BindAngle > BindPoseAngleDeg)
						{
							BindPoseAngleDeg = BindAngle;
							BindPoseAngleBone = RefSkeleton.GetBoneName(BoneIndex).ToString();
						}
					}
				}
				else if (PoseAtZero.IsValidIndex(BoneIndex))
				{
					const double Delta = FVector::Dist(BoneTransform.GetTranslation(), PoseAtZero[BoneIndex]);
					if (Delta > PoseDeltaCm)
					{
						PoseDeltaCm = Delta;
						PoseDeltaBone = RefSkeleton.GetBoneName(BoneIndex).ToString();
					}

					// The rotation half of the same comparison -- see the FOURTH MEASUREMENT
					// note above. Kept in this branch so it is measured on exactly the same
					// samples the translation delta uses.
					if (RotAtZero.IsValidIndex(BoneIndex) && RotPerBoneDelta.IsValidIndex(BoneIndex))
					{
						const double AngleDeg = FMath::RadiansToDegrees(
							RotAtZero[BoneIndex].AngularDistance(BoneTransform.GetRotation()));
						if (AngleDeg > RotPerBoneDelta[BoneIndex])
						{
							RotPerBoneDelta[BoneIndex] = AngleDeg;
						}
						if (AngleDeg > RotDeltaDeg)
						{
							RotDeltaDeg = AngleDeg;
							RotDeltaBone = RefSkeleton.GetBoneName(BoneIndex).ToString();
							RotDeltaTime = Time;
						}
					}
				}

				Fingerprint += BoneTransform.GetTranslation().Size()
					+ BoneTransform.GetRotation().GetAxisX().X
					+ BoneTransform.GetRotation().GetAxisY().Y;
			}
		}

		GrandSamples += Samples;

		// A bone "rotates" if its rotation changes by more than one degree between the
		// clip's opening sample and any later sample; below that is storage noise. This
		// number, not the translation delta, is what answers "does the clip animate".
		int32 RotatingBones = 0;
		for (const double BoneRotDelta : RotPerBoneDelta)
		{
			if (BoneRotDelta > 1.0)
			{
				++RotatingBones;
			}
		}

		AddInfo(FString::Printf(
			TEXT("%s: %d bones x %d times = %d samples; worst scale deviation %.4f on '%s' at t=%.2f ")
			TEXT("(s=%.3f,%.3f,%.3f); largest local bone translation %.1f cm ('%s'); ")
			TEXT("intra-clip pose delta %.1f cm ('%s'); fingerprint %.2f; ")
			TEXT("delta from the BIND pose %.1f cm ('%s') / %.1f deg ('%s'); ")
			TEXT("rotation over the clip %.1f deg ('%s' at t=%.2f), %d of %d bones rotate >1 deg"),
			*Sequence->GetName(), NumBones, static_cast<int32>(UE_ARRAY_COUNT(Times)), Samples,
			WorstScaleDeviation, *WorstScaleBone, WorstTime,
			WorstScale.X, WorstScale.Y, WorstScale.Z, MaxTranslationCm, *MaxTranslationBone,
			PoseDeltaCm, *PoseDeltaBone, Fingerprint,
			BindPoseDeltaCm, *BindPoseDeltaBone, BindPoseAngleDeg, *BindPoseAngleBone,
			RotDeltaDeg, *RotDeltaBone, RotDeltaTime, RotatingBones, RotPerBoneDelta.Num()));

		FingerprintNames.Add(Sequence->GetName());
		Fingerprints.Add(Fingerprint);

		// CONTROL. If the compressed stream could not be read the loop above would
		// still have counted samples -- `Samples` counts calls made, not data decoded --
		// so length and sample count alone prove nothing about DECODING. The per-clip
		// motion gate below (PoseDeltaCm / RotDeltaDeg) is what separates "decoded"
		// from "handed the reference pose", and the fingerprint comparison after the
		// loop is the cross-clip half of the same control.
		TestTrue(FString::Printf(TEXT("%s: the clip has a length (%.3f s)"), *Sequence->GetName(), Length),
			Length > 0.01);
		// UE_ARRAY_COUNT is a size_t. Cast it so both operands of the comparison are
		// int32: the count is the length of a small local TArray, never negative, and
		// the mixed-sign comparison is a real clang-diagnostic-sign-compare finding.
		TestTrue(FString::Printf(TEXT("%s: a real pose was sampled (%d transforms)"),
			*Sequence->GetName(), Samples), Samples >= NumBones * static_cast<int32>(UE_ARRAY_COUNT(Times)));

		// THE GATE. 5% is loose enough for float storage and far tighter than the
		// 100x that shipped once.
		TestTrue(FString::Printf(
			TEXT("%s: no bone is scaled away from the bind pose -- worst deviation %.4f on '%s' ")
			TEXT("bone %d at t=%.2f (s=%.3f,%.3f,%.3f). A re-baked 100x reads ~99 here"),
			*Sequence->GetName(), WorstScaleDeviation, *WorstScaleBone, WorstScaleBoneIndex,
			WorstTime, WorstScale.X, WorstScale.Y, WorstScale.Z),
			WorstScaleDeviation <= 0.05);

		// ⛔ THE PER-CLIP DECODE GATE (w99 RV23-F2). Length > 0 and Samples == the loop
		// budget both hold when every transform comes back identity, so neither is
		// evidence that THIS clip was decoded. Motion is. The rotation half is the one
		// that survives constant translations: on non-root bones translation is constant
		// by construction, so a clip frozen in rotation still reads 0.0 cm.
		// Measured 2026-12-06: Idle moves 2/25 bones by 31.9 deg; Walk / Charge / Grab
		// move 9/25 by 43.8 / 33.8 / 77.0 deg, so every clip clears this widely.
		TestTrue(FString::Printf(
			TEXT("%s: the clip was DECODED, not handed back as the reference pose -- intra-clip ")
			TEXT("motion %.2f cm ('%s') / %.1f deg ('%s'); a fallback pose reads 0.00 cm and 0.0 deg"),
			*Sequence->GetName(), PoseDeltaCm, *PoseDeltaBone, RotDeltaDeg, *RotDeltaBone),
			PoseDeltaCm > 0.0 || RotDeltaDeg > 1.0);
	}

	TestTrue(FString::Printf(TEXT("every sequence was sampled (%d bone samples)"), GrandSamples),
		GrandSamples > 0);

	// ⛔ THE CROSS-CLIP CONTROL. Four different animations cannot produce the same
	// pose. If every fingerprint matches, GetBoneTransform handed back the reference
	// pose for all four and the scale gate above proved nothing -- which is exactly
	// what the first run of this test looked like before the control existed.
	int32 DistinctFingerprints = 0;
	for (int32 A = 0; A < Fingerprints.Num(); ++A)
	{
		bool bSeenBefore = false;
		for (int32 B = 0; B < A; ++B)
		{
			if (FMath::IsNearlyEqual(Fingerprints[A], Fingerprints[B], 0.01))
			{
				bSeenBefore = true;
				break;
			}
		}
		if (!bSeenBefore)
		{
			++DistinctFingerprints;
		}
	}

	// ⛔ F2, FIXED 2026-12-06 (w99 RV23). `>= 2` let ONE clip lose its stream and still pass:
	// that clip returns identity scale, so its scale gate is vacuously green, and the other
	// three keep the distinct count at 3. ALL loaded clips must be pairwise distinct.
	// Measured 2026-12-06: 1771.14 / 1771.53 / 1771.92 / 1772.22 -- four distinct values, so
	// the equality is safe today, and a clip that falls back to the reference pose makes two
	// fingerprints equal and turns this red.
	TestEqual(FString::Printf(
		TEXT("every clip is a DIFFERENT pose (%d distinct fingerprints of %d clips) -- one clip ")
		TEXT("falling back to the reference pose makes two fingerprints match, and that clip's ")
		TEXT("scale gate would be vacuously green"),
		DistinctFingerprints, Fingerprints.Num()),
		DistinctFingerprints, Fingerprints.Num());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
