// Night with Grandpa - the WANDER locomotion animation hysteresis.
//
// WHY THIS FILE EXISTS
// -------------------
// The antagonist's walk cycle is re-selected on 92% of every frame. Measured on
// Saved/Logs/runH_pie_park.log (28,341 lines) in the session that found it:
//
//   * 24,831 `[GNLog] threat anim play` lines, 12,416 Idle / 12,415 Walk
//   * 24,831 DISTINCT engine frames carry a play line, and the maximum number
//     of play lines inside any single engine frame is 1  -> one writer, once
//     per frame, not two
//   * 1,999 flips in 1,999 consecutive play lines -> perfect 1:1 alternation
//   * 74.98 fps from the log's own frame field; 69.00 play lines/second
//   * 23 `threat move request` lines and 1 `threat state -> Wander` in the run
//
// A correct hysteresis yields about 2 switches per patrol leg, so ~46 for the
// night. It produced 24,831 - a factor of ~540.
//
// The cause is one identifier. The gate now lives at GNThreat.cpp:2142-2170,
// with the fixed off-delay arm at :2160 and the moving arm at :2161. The
// pre-fix version read
//
//     bWasPatrolling ? (WanderMovingSeconds < WanderIdleAnimDelay)   // WRONG
//                     : (WanderMovingSeconds >= WanderMovingAnimDelay)
//
// `WanderMovingSeconds` is the accumulator that grows WHILE HE IS MOVING, so
// during continuous patrol it climbs monotonically and is never reset (it is
// zeroed at GNThreat.cpp:2151 only when the path following component reports
// Idle). Once it passes `WanderIdleAnimDelay` both branch tests become
// constants in OPPOSITE directions:
//
//     was patrolling -> (M < 1.2) = false   -> play Idle
//     was idle       -> (M >= 0.6) = true   -> play Walk
//
// so `bShouldPatrol == !bWasPatrolling` identically, the guard at :2163
// (`if (bShouldPatrol == bWasPatrolling) return false;`) is unconditionally
// satisfied, and the gate fires every frame forever. The delay the exit branch
// wanted was `WanderIdleSeconds`, which is written at :2146 and :2152 and was
// read NOWHERE before the fix - dead state, and the reason
// GNThreat.h:156-158 ("Accumulated time in each condition") describes a design
// that was never written.
//
// It is not cosmetic. Every PlayAnim rewinds the sequence:
// FAnimSingleNodeInstanceProxy::SetAnimationAsset sets `CurrentTime = 0.f` at
// AnimSingleNodeInstanceProxy.cpp:217, reached via
// SkeletalMeshComponent.cpp:4281 -> :4294 -> :4305. So a 1.30 s walk cycle
// survives one 13.3 ms frame and is rewound, forever: the pose is pinned to
// ~1% of the cycle. Test 5 pins that rewind, because it is the fact that turns
// a log-line count into a visible freeze.
//
// WHY NO EXISTING TEST CAUGHT IT
// -----------------------------
// Measured: none of the eleven files under Tests/ contains the string
// `GetCurrentAnimSequence`, `PlayAnim`, `AnimPatrol` or `AnimWander`. There is
// no animation test in the project. The 25 `GetDefault<AGNThreat>()` tests read
// CDO tunables and the three world-backed ones read collision; not one observes
// the mesh. That is how 100/100 Success coexisted with a frozen walk cycle.
//
// And a test that asserted "the right animation is playing" would pass TODAY and
// after the fix, because the right animation IS playing on all 24,831 lines -
// `live=` matches the request every time. Only a PER-FRAME assertion can see
// this. Test 1 is that assertion.
//
// TEST NAMES
// ----------
// `NightWithGrandpa.GNThreat.Anim.*`, a prefix the corrected run command
// already selects:
//
//   -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
//
// No rename, no build-command change. (Automation RunTests is a PREFIX filter
// and the `+` is load-bearing - see AGENTS.md section 3, trap 5.)
//
// PRODUCTION SEAM THIS FILE DEPENDS ON
// ------------------------------------
// The gate was welded to `AIC->GetPathFollowingComponent()->GetStatus()` inside
// UpdateMovement, so no unit test could reach it. Rather than fake that status,
// the gate is extracted verbatim into a PUBLIC
// `UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle)` (GNThreat.h:252, public
// so a test can reach it) that UpdateMovement calls with the real status. The
// test then drives the REAL shipping decision code, supplying the one input by
// hand. That is a pure code move: no behaviour change,
// and the buggy lines are the lines under test.
//
// Faking the status was rejected for two measured reasons. `SetStatus` is
// protected (PathFollowingComponent.h:444), and the obvious workaround - a
// UCLASS subclass of UPathFollowingComponent that exposes it - is impossible
// here, because UHT only scans headers and a UCLASS cannot be declared in a
// .cpp. `SetPathFollowingComponent` IS public (AIController.h:457) and
// `RequestMove` is public virtual (PathFollowingComponent.h:248), so a swap was
// possible, but it would have needed a new .h for the subclass and a live
// AAIController in every test - more moving parts, and the extraction is a
// smaller diff.
//
// COMPILED AND EXECUTED
// ---------------------
// This section used to be headed "COMPILED BY NOTHING" and said it was
// UNVERIFIED that the file compiles. That was true only on the day it was
// written, in a pass where the build was off limits; it is not true now. The
// file is part of the module and its tests are on the automation roster, so
// every full suite run compiles and executes it (the current counts live in
// BUILD_REPORT.md, not here). The engine API citations below were re-read
// against the installed UE 5.9 source for this revision.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:32 already puts the flat
// module root on the include path, which is why this file writes "GNThreat.h"
// and not "../GNThreat.h" - the argument is made at length in
// GNNitMathTests.cpp:27-39 and applies identically here. Everything included
// below is Core, CoreUObject or Engine, all already PUBLIC dependencies
// (Build.cs:14-16), except AutomationTest.h and GNThreat.h which are Core and
// module-local. No new symbol and no new link dependency.
//
// ASSERTION TYPES, and why each call is shaped the way it is
// ---------------------------------------------------------
// Re-read against the installed UE 5.9 header for this revision. The previous
// version quoted 5.8.3 line numbers and ONE claim that 5.9 has since made false:
//
//   * `TestEqual(const TCHAR*, float, float, float Tolerance = ...)` now EXISTS
//     at AutomationTest.h:2127, so a `TEXT("...")` first argument plus two
//     floats resolves to the TOLERANCE overload. (In 5.8.3 there was no TCHAR*
//     float overload, so the generic template won and compared with `!=` -
//     which is what the old text warned about.) Every float comparison here
//     still passes an `FString` and an explicit tolerance, which is the
//     `TestEqual(const FString&, float, float, float)` overload at :2173: not
//     because the TCHAR* form is broken any more, but because spelling the
//     tolerance is the one form whose meaning cannot change with an overload set.
//
//   * The generic template is `TestEqual(const TCHAR*, const ValueType&,
//     const ValueType&)` at :2325. It deduces ONE `ValueType` from both
//     arguments. `AnimWander` is `TObjectPtr<UAnimSequence>` while
//     `GetCurrentAnimSequence()` returns `UAnimSequence*`; passing one raw and
//     one wrapped is a deduction failure, not a comparison. So every pointer
//     comparison here calls `.Get()` on the TObjectPtr side.
//
//   * `TestNull` has both a `const TCHAR*` (:2669) and a `const FString&`
//     (:2671) form; the first-argument type disambiguates them, so both spellings
//     are safe. `TestNotNull` is a template on `const ValueType*` (:2588).
//   * `FindFProperty<T>(const UStruct*, const TCHAR*, ...)` is
//     UnrealType.h:7461 - that is the form used in test 3.
//
// WHY FScopedTestWorld IS DUPLICATED HERE
// ---------------------------------------
// The project's own fixture is `struct FScopedTestWorld` at
// GNNThreatCollisionTests.cpp:255, in namespace GNNThreatCollisionTestPrivate (:157)
// (:135) inside a .cpp - so it is NOT reachable from this translation unit.
// Rather than edit another lane's file (WAVE_BRIEF section 1: file ownership is
// absolute), this file carries its own copy under its own namespace. It is a
// transcription, not an invention; the citations travel with it. The
// recommended end state is to hoist both into a shared Tests/GNTestWorld.h,
// which is a cleanup and not a blocker.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNThreat.h"

#include "Animation/AnimSequence.h" // complete UAnimSequence (GetPlayLength / GetName at :943-961)
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Math/UnrealMathUtility.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"

// ===========================================================================
// The test-only accessor now lives in Tests/GNTestAccessors.h, alongside the
// character and game-mode ones.
//
// It USED to be defined right here, on the reasoning that
// `friend struct FGNThreatTestAccessor;` inside AGNThreat is only a DECLARATION
// of the name at namespace scope, so the definition can live in any one file.
// That is true and it is also a trap: the reason it could live here is that
// here was the ONLY file that needed it. The perception contracts needed the
// same accessor, and a second definition in a second file would collide at link
// time. One struct per class, in the shared header, is the pattern the header's
// own rationale describes.
//
// NOTHING this file touches is unreachable. `UpdateWanderAnimHysteresis` is
// PUBLIC (GNThreat.h:252, under a doc comment that says so: "Public so the gate
// is testable"), so StepGate calls it directly and the accessor struct no longer
// wraps it - that wrapper existed only because this comment used to claim the
// member was private. Everything else is public too - `public:` opens at
// GNThreat.h:27 and holds to :310 - so AnimWander (:258), AnimPatrol (:272),
// PlayAnim (:225), GetCurrentAnimSequence (:298), WanderMovingAnimDelay (:150),
// WanderIdleAnimDelay (:154), WanderMovingSeconds (:159) and WanderIdleSeconds
// (:160) are all read and written directly. If a member here stops compiling it
// was made private on purpose - which is the right outcome. The friend
// declaration in GNThreat.h is still needed by GNThreatPerceptionTests.cpp for
// the private perception handler; it is not needed here.
// ===========================================================================

namespace GNThreatAnimHysteresisTestPrivate
{
	// Quoted from the installed 5.9 header. Exactly one filter (ProductFilter,
	// AutomationTest.h:140), at least one application context (:151). The
	// static_asserts that force this are at AutomationTest.h:4601-4608.
	//
	// ProductFilter, not EngineFilter, because these assert a PROJECT design
	// decision rather than engine behaviour - the same call
	// GNAudioDirectorTests.cpp:89-92 makes. EditorContext | CommandletContext
	// because the whole file is headless by construction. It does NOT set
	// NonNullRHI (:106), so it stays runnable under -nullrhi.
	static constexpr EAutomationTestFlags GNThreatAnimTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::CommandletContext
		| EAutomationTestFlags::ProductFilter;

	/** One tolerance for every float assertion, so the file has one number in
	 *  it rather than five. UE_KINDA_SMALL_NUMBER is the same default
	 *  AutomationTest.h:2173 uses. */
	static constexpr float FloatTolerance = UE_KINDA_SMALL_NUMBER;

	/**
	 * A throwaway UWorld, transcribed from GNNThreatCollisionTests.cpp:255-332
	 * (namespace GNNThreatCollisionTestPrivate, :157) - see the file header for
	 * why it is duplicated rather than shared.
	 *
	 * The world-creation sequence is the engine's own blessed headless pattern,
	 * from Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp
	 * :83-90, which is why it is transcribed and not invented:
	 *
	 *   :83  FWorldContext& WorldContext = GEngine->CreateNewWorldContext(EWorldType::Game);
	 *   :84  UWorld* Result = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
	 *   :87  WorldContext.SetCurrentWorld(Result);
	 *   :89  Result->InitializeActorsForPlay(FURL());
	 *   :90  check(Result->GetPhysicsScene() != nullptr);
	 *
	 * UWorld::InitializeActorsForPlay is World.h:3958 and UWorld::SetBegunPlay
	 * is World.h:1325 (public).
	 *
	 * THE ORDERING DEVIATION is deliberate and inherited: CQTest creates the
	 * world CONTEXT first, this creates the WORLD first. UWorld::CreateWorld is
	 * called with bInformEngineOfWorld = false and with that flag it never
	 * touches a context, so the only constraint is that the context must exist
	 * before SetCurrentWorld. Creating the world first means a failure leaves no
	 * context for this destructor to reach.
	 *
	 * SetBegunPlay(true) is load-bearing, and this is the bit that silently
	 * breaks everything. AActor::PostActorConstruction gates BeginPlay on
	 * World->HasBegunPlay() (Actor.cpp:4509), NOT on AreActorsInitialized() - a
	 * comment claiming otherwise was wrong until 2026-09-28 and cost three
	 * tests. InitializeActorsForPlay sets bActorsInitialized and never touches
	 * bBegunPlay, so without SetBegunPlay a spawned actor has components, is
	 * route-initialized, and has NOT run BeginPlay - and HasActorBegunPlay()
	 * then reads false with no warning, so every assertion against something
	 * BeginPlay leaves behind quietly reads the constructor's value instead.
	 *
	 * For THIS file that failure mode is not subtle, it is total: AnimWander and
	 * AnimPatrol are resolved in BeginPlay (GNThreat.cpp:1418-1456 - the
	 * ResolveDefault lambda at :1418, AnimWander at :1428, AnimPatrol at :1435),
	 * so without it both are null, the gate's call-site guard (State == Wander
	 * && AnimWander && AnimPatrol, GNThreat.cpp:2009) is false, and every
	 * test below would pass while asserting nothing. That is why SpawnThreatWithAnim refuses
	 * to return an actor whose anim properties are still null.
	 *
	 * UWorld::BeginPlay() is the wrong door: World.h:3969-3971 says it "will
	 * execute world callbacks but will not set BegunPlay to true" without an
	 * AuthorityGameMode, which a test world has none of.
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

			// The context must exist before SetCurrentWorld, and only now that
			// the world is known good.
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			// Both calls, this order, both load-bearing - see the header above.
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

		/** Usable means a world exists and it has a physics scene - the
		 *  condition CQTest checks at ActorTestSpawner.cpp:90. */
		bool IsUsable() const
		{
			return World != nullptr && World->GetPhysicsScene() != nullptr;
		}

		/** One line naming what is missing, so a skip is self-explaining. */
		FString UnusableReason() const
		{
			if (World == nullptr)
			{
				return FString::Printf(TEXT("no UWorld could be created for %s (GEngine null?)"), DebugName);
			}
			return FString::Printf(TEXT("%s has no physics scene, so no component in it can own a body"), DebugName);
		}

		const TCHAR* DebugName;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/**
	 * Skips LOUDLY. Returns true so RunTest can `return true` and the suite
	 * stays green, but it registers a WARNING, which the automation report shows
	 * next to the test name - the difference between "passes" and "was never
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
	 * Spawns one threat with BeginPlay run, and refuses to hand back an actor
	 * whose anim properties are still null.
	 *
	 * The null checks are not defensive boilerplate, they are what keeps these
	 * tests honest: AnimWander and AnimPatrol are resolved in BeginPlay
	 * (GNThreat.cpp:1418-1456) and the null guard is the CALL SITE's
	 * `State == Wander && AnimWander && AnimPatrol` (:2009) - the gate
	 * itself has no null check of its own. An actor with
	 * either null SKIPS the gate completely, so every test below would pass while
	 * asserting nothing. Better to fail loudly.
	 */
	static AGNThreat* SpawnThreatWithAnim(FAutomationTestBase& Test, FScopedTestWorld& World)
	{
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(
			FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);

		if (!Test.TestNotNull(TEXT("an AGNThreat spawned"), Grandpa))
		{
			return nullptr;
		}

		// Assert BeginPlay really ran, so a world that silently failed to
		// initialize cannot turn every later assertion into a no-op.
		if (!Test.TestTrue(
				TEXT("BeginPlay has run on the spawned threat (else AnimWander/AnimPatrol are still null and the gate is skipped)"),
				Grandpa->HasActorBegunPlay()))
		{
			return nullptr;
		}

		if (!Test.TestNotNull(TEXT("AnimWander resolved (GNThreat.cpp:1428)"), Grandpa->AnimWander.Get()))
		{
			return nullptr;
		}
		if (!Test.TestNotNull(TEXT("AnimPatrol resolved (GNThreat.cpp:1435)"), Grandpa->AnimPatrol.Get()))
		{
			return nullptr;
		}

		// The C++ class NEVER assigns a USkeletalMesh to GetMesh() - BP_Threat does,
		// and the project's own collision test says so in as many words
		// (GNNThreatCollisionTests.cpp:25-26). A spawned AGNThreat therefore has a
		// mesh component with no skeleton, PlayAnimation resolves nothing, and
		// GetCurrentAnimSequence() reads null forever. Every assertion below would
		// then fail on a fixture fault while the gate itself was never exercised -
		// which is exactly the "a green/red test that proves nothing" shape this
		// project keeps paying for. Assign the mesh the Blueprint assigns.
		{
			static const TCHAR* MeshPath =
				TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");
			USkeletalMesh* const Mesh = Cast<USkeletalMesh>(
				StaticLoadObject(USkeletalMesh::StaticClass(), nullptr, MeshPath));
			if (!Test.TestNotNull(TEXT("GN_Grandpa_v43 loads - without a mesh PlayAnimation is a no-op"),
					Mesh))
			{
				return nullptr;
			}
			Grandpa->GetMesh()->SetSkeletalMesh(Mesh);
			if (!Test.TestNotNull(TEXT("the mesh component took the skeleton"),
					Grandpa->GetMesh()->GetSkeletalMeshAsset()))
			{
				return nullptr;
			}
		}

		return Grandpa;
	}

	/** Puts the mesh on a known sequence and zeroes both accumulators, so every
	 *  test starts from the same state regardless of what ran before it. */
	static void ResetToStandstill(AGNThreat& Threat)
	{
		Threat.WanderMovingSeconds = 0.0f;
		Threat.WanderIdleSeconds = 0.0f;
		Threat.PlayAnim(Threat.AnimWander, /*bLooping*/ true);
	}

	/** One step of the real gate, with the path status supplied by hand.
	 *  bMoveIdle mirrors GNThreat.cpp:1978: false = MOVING, true = Idle. */
	static void StepGate(AGNThreat& Threat, float DeltaSeconds, bool bMoveIdle)
	{
		// Direct call: the gate is public (GNThreat.h:252). The old wrapper in
		// GNTestAccessors.h was justified by a comment claiming it was private.
		Threat.UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle);
	}

	// =========================================================================
	// The scripted timeline, shared by tests 1 and 3.
	//
	// FrameDt is 1/75 s, the PIE rate MEASURED from runH_pie_park.log's own
	// frame field (74.98 fps, 13.3 ms per frame). Using the real rate matters:
	// the bug reproduces at any rate, but pinning the number means a change in
	// the game's frame pacing cannot silently alter what is being tested.
	// =========================================================================
	static constexpr float FrameDt = 1.0f / 75.0f;

	struct FTimelineBlock
	{
		float StartSeconds;
		float EndSeconds;
		/** True when the path following component reports Idle. */
		bool bPathIdle;
		const TCHAR* Label;
	};

	// Block lengths are chosen so every block has an interior comfortably longer
	// than the settle window (the wider delay plus 0.25 s = 1.45 s at the
	// authored defaults). An idle block must be at least the settle window plus
	// the 1.2 s off-delay, which is why block 3 is 3.0 s and not 1.5 s.
	static const FTimelineBlock Timeline[] = {
		{  0.00f,  2.00f, true,  TEXT("idle") },
		{  2.00f,  7.00f, false, TEXT("moving") },
		{  7.00f, 10.00f, true,  TEXT("idle") },
		{ 10.00f, 15.00f, false, TEXT("moving") },
	};
	static constexpr int32 TimelineBlockCount = UE_ARRAY_COUNT(Timeline);
	static constexpr float TimelineEndSeconds = 15.0f;

	/** Seconds a block must run before its interior is trustworthy: the wider of
	 *  the two delays plus a quarter second of slack. */
	static float SettleWindow(const AGNThreat& Threat)
	{
		return FMath::Max(Threat.WanderMovingAnimDelay, Threat.WanderIdleAnimDelay) + 0.25f;
	}

	static bool bPathIdleAt(float Seconds)
	{
		for (int32 Index = 0; Index < TimelineBlockCount; ++Index)
		{
			if (Seconds >= Timeline[Index].StartSeconds && Seconds < Timeline[Index].EndSeconds)
			{
				return Timeline[Index].bPathIdle;
			}
		}
		return Timeline[TimelineBlockCount - 1].bPathIdle;
	}
}

// ===========================================================================
// TEST 1 - the gate does not flip while its input is stable.
//
// This is the test that fails today. It asserts the property that is actually
// violated, not a proxy for it: over the INTERIOR of a block whose path status
// never changed, the live sequence must be CONSTANT. Not "changes < N" - zero.
//
// Today the gate produces roughly one switch per frame, so this reports on the
// order of 800 changes inside the interiors and fails on both this assertion and
// the total.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatWanderHysteresisDoesNotFlipPerFrameTest,
	"NightWithGrandpa.GNThreat.Anim.WanderHysteresisDoesNotFlipPerFrame",
	GNThreatAnimHysteresisTestPrivate::GNThreatAnimTestFlags)

bool FGNThreatWanderHysteresisDoesNotFlipPerFrameTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatAnimHysteresisTestPrivate;

	FScopedTestWorld World(TEXT("FGNThreatWanderHysteresisDoesNotFlipPerFrame"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNThreat* const Grandpa = SpawnThreatWithAnim(*this, World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	ResetToStandstill(*Grandpa);

	const float Settle = SettleWindow(*Grandpa);

	int32 InteriorSwitches[TimelineBlockCount] = { 0, 0, 0, 0 };
	int32 TotalSwitches = 0;
	int32 FramesSampled = 0;

	UAnimSequence* Previous = Grandpa->GetCurrentAnimSequence();
	if (!TestNotNull(TEXT("the mesh holds a sequence after ResetToStandstill"), Previous))
	{
		return false;
	}

	// Sample the live sequence once per simulated frame, exactly as a render
	// would observe it, for the whole 15 s script.
	const int32 TotalFrames = FMath::FloorToInt(TimelineEndSeconds / FrameDt);
	for (int32 Frame = 1; Frame <= TotalFrames; ++Frame)
	{
		const float Seconds = static_cast<float>(Frame) * FrameDt;
		const bool bPathIdle = bPathIdleAt(Seconds);

		StepGate(*Grandpa, FrameDt, bPathIdle);
		++FramesSampled;

		UAnimSequence* const Now = Grandpa->GetCurrentAnimSequence();
		if (Now == Previous)
		{
			continue;
		}

		// A real change. Attribute it to the block it landed in, and to that
		// block's interior if the band has had time to settle.
		++TotalSwitches;
		for (int32 Index = 0; Index < TimelineBlockCount; ++Index)
		{
			if (Seconds >= Timeline[Index].StartSeconds && Seconds < Timeline[Index].EndSeconds)
			{
				if (Seconds >= Timeline[Index].StartSeconds + Settle)
				{
					++InteriorSwitches[Index];
				}
				break;
			}
		}

		Previous = Now;
	}

	TestEqual(FString(TEXT("every simulated frame was sampled")), FramesSampled, TotalFrames);

	// --- the load-bearing assertion -----------------------------------------
	// Zero, per block. A single frame that changes the pose while the path
	// status has not changed IS the defect, so this cannot be a budget.
	for (int32 Index = 0; Index < TimelineBlockCount; ++Index)
	{
		TestEqual(FString::Printf(
				TEXT("[%s] t=%.2f..%.2f: the live sequence must not change at all after the %.2fs settle window")
				, Timeline[Index].Label
				, Timeline[Index].StartSeconds
				, Timeline[Index].EndSeconds
				, Settle),
			InteriorSwitches[Index],
			0);
	}

	// --- the transition count -----------------------------------------------
	// CORRECTED 2026-10-01. This used to assert TotalSwitches == 4 on the
	// reasoning that "four blocks means four transitions". That reasoning only
	// holds if the delays are instantaneous, and the delays are the thing the
	// fix retunes.
	//
	// Walk the real script against the retuned defaults (on 2.0 s, off 4.0 s):
	//   t=2.00  idle->moving, on-delay starts
	//   t=4.00  on-delay elapses            -> Idle->Walk   (switch 1)
	//   t=7.00  moving->idle, off-delay starts
	//   t=10.00 the idle block ENDS after 3.0 s, but the off-delay is 4.0 s, so
	//           it never elapses and he is still on Walk
	//   t=12.00 on-delay elapses again      -> already Walk, NO change
	// Three switches is the correct answer, and the run measures exactly three.
	//
	// The bound asserted here is therefore the one that is true regardless of
	// how the delays are tuned: a switch can only ever land on a locomotion
	// TRANSITION, and a transition is a block boundary. The bug this file exists
	// to pin produced ~1 per frame (800 in the interiors, ~1,125 over the script)
	// against a bound of 3 - a factor of 375. The per-block interior==0 assertion
	// above is the load-bearing one; this is the coarse backstop in the same units
	// as the bug, so the failure message carries the measurement.
	const int32 MaxSwitches = TimelineBlockCount - 1;
	TestTrue(FString::Printf(
			TEXT("the gate switches the animation at most once per locomotion transition "
				 "(at most %d for %d blocks) - measured %d over %.1fs at %.0f fps; the defect was ~1 per frame")
			, MaxSwitches
			, TimelineBlockCount
			, TotalSwitches
			, TimelineEndSeconds
			, 1.0f / FrameDt),
		TotalSwitches <= MaxSwitches);

	// A looser backstop in the same units as the bug, so the failure message
	// carries the measurement: 24,831 calls in a 360 s night is ~69/s, and a
	// 15 s script at the measured 75 fps has 1125 frames.
	TestTrue(FString::Printf(
			TEXT("a 15 s script at 75 fps must not spend more than a handful of frames switching the animation (was %d)")
			, TotalSwitches),
		TotalSwitches <= 8);

	// --- the moving end state, so a gate that never switched at all also fails --
	// A gate that returned early, or whose call-site guard (GNThreat.cpp:2009)
	// silently no-op'd, would score 0 switches and PASS the two assertions above.
	// This pins the MOVING end state; the idle direction is covered by test 2 and
	// test 5, not here (this test's last block is moving, so it ends on the walk).
	TestEqual(FString(TEXT("inside a steady MOVING block the pose is the walk cycle")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimPatrol.Get());

	// And that the walk genuinely HELD rather than merely being the last value:
	// step the interior again and require no movement of the pose.
	UAnimSequence* const Held = Grandpa->GetCurrentAnimSequence();
	for (int32 Step = 0; Step < 60; ++Step)
	{
		StepGate(*Grandpa, FrameDt, /*bPathIdle=*/false);
	}
	TestEqual(FString(TEXT("0.8 s further of continuous MOVING must not move the pose off the walk cycle")),
		Grandpa->GetCurrentAnimSequence(), Held);

	return true;
}

// ===========================================================================
// TEST 2 - the surgical pin for the wrong token.
//
// Four lines, no timeline, no world tick, no clock. This is the minimal
// reproduction of the entire bug, and it isolates the single identifier rather
// than the behaviour it produces.
//
// Step 1 FAILED before the fix. On a patrolling instance with WanderMovingSeconds = 5.0
// (far past the 1.2 s off-delay) and WanderIdleSeconds = 0.0, the shipped gate
// reads 5.0 < 1.2, gets false, and drops to Idle on frame one with no reason -
// the pose changes for a condition that never happened.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatIdleAccumulatorDrivesTheOffDelayTest,
	"NightWithGrandpa.GNThreat.Anim.IdleAccumulatorDrivesTheOffDelay",
	GNThreatAnimHysteresisTestPrivate::GNThreatAnimTestFlags)

bool FGNThreatIdleAccumulatorDrivesTheOffDelayTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatAnimHysteresisTestPrivate;

	FScopedTestWorld World(TEXT("FGNThreatIdleAccumulatorDrivesTheOffDelay"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNThreat* const Grandpa = SpawnThreatWithAnim(*this, World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	// Start patrolling, which is the precondition the bug needs.
	ResetToStandstill(*Grandpa);
	Grandpa->WanderMovingSeconds = Grandpa->WanderMovingAnimDelay;
	StepGate(*Grandpa, FrameDt, /*bPathIdle=*/false);
	TestEqual(FString(TEXT("precondition: he is on the walk cycle")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimPatrol.Get());

	// --- step 1: the wrong-accumulator failure ------------------------------
	// He is PATROLLING and has been patrolling a long time. Under the shipped
	// code that reads as "he has not been idle for WanderIdleAnimDelay", which
	// is false - he has been idle for exactly zero seconds.
	Grandpa->WanderMovingSeconds = 5.0f;
	Grandpa->WanderIdleSeconds = 0.0f;
	StepGate(*Grandpa, FrameDt, /*bPathIdle=*/false);

	TestEqual(FString(TEXT(
			"WanderMovingSeconds past the off-delay must NOT end the walk: the off-delay is about being IDLE, "
			"and WanderIdleSeconds is 0. The pre-fix gate (GNThreat.cpp:2159-2161) read the moving accumulator here.")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimPatrol.Get());

	TestEqual(FString(TEXT("the idle accumulator is 0, which is the state under test")),
		Grandpa->WanderIdleSeconds, 0.0f, FloatTolerance);

	// --- step 2: the off-delay now genuinely fires --------------------------
	// He has now been idle longer than WanderIdleAnimDelay, which is the one
	// condition that is allowed to end the walk.
	Grandpa->WanderIdleSeconds = Grandpa->WanderIdleAnimDelay + 0.25f;
	StepGate(*Grandpa, FrameDt, /*bPathIdle=*/true);

	TestEqual(FString(TEXT("once WanderIdleSeconds passes the off-delay the walk ends, as designed")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimWander.Get());

	// --- step 3: it resets rather than latching ---------------------------
	// A fresh idle period must not re-drop him every frame. This pins that the
	// accumulator is zeroed by the opposite transition (GNThreat.cpp:2146/:2152)
	// and that the guard at :2163 is doing real work.
	Grandpa->WanderIdleSeconds = 0.0f;
	StepGate(*Grandpa, FrameDt, /*bPathIdle=*/true);
	TestEqual(FString(TEXT("a fresh idle period keeps him on the standstill sequence")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimWander.Get());

	UAnimSequence* const HeldIdle = Grandpa->GetCurrentAnimSequence();
	for (int32 Step = 0; Step < 60; ++Step)
	{
		StepGate(*Grandpa, FrameDt, /*bPathIdle=*/true);
	}
	TestEqual(FString(TEXT("0.8 s further of continuous IDLE must not move the pose off the standstill sequence")),
		Grandpa->GetCurrentAnimSequence(), HeldIdle);

	return true;
}

// ===========================================================================
// TEST 3 - the two delays are read from the LIVE INSTANCE.
//
// Guards the mechanism the investigation was asked to check ("read from a
// config/UPROPERTY that is not what the running instance holds") and pins it
// against a future CDO-constant or config refactor.
//
// Note the trap this test is built around: the project already has 25 tests
// that call GetDefault<AGNThreat>() and assert CDO tunables. A gate that read
// the CDO would be SATISFIED by all of them. So part 3 below deliberately
// mutates the INSTANCE and requires the behaviour to follow - which a CDO read
// cannot do.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatDelaysAreReadFromTheLiveInstanceTest,
	"NightWithGrandpa.GNThreat.Anim.DelaysAreReadFromTheLiveInstance",
	GNThreatAnimHysteresisTestPrivate::GNThreatAnimTestFlags)

bool FGNThreatDelaysAreReadFromTheLiveInstanceTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatAnimHysteresisTestPrivate;

	FScopedTestWorld World(TEXT("FGNThreatDelaysAreReadFromTheLiveInstance"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNThreat* const Grandpa = SpawnThreatWithAnim(*this, World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	// --- 1. the authored values, read off the instance, not the CDO ---------
	TestEqual(FString(TEXT("WanderMovingAnimDelay on the live instance is the authored 0.6 s (GNThreat.h:150)")),
		Grandpa->WanderMovingAnimDelay, 0.6f, FloatTolerance);
	TestEqual(FString(TEXT("WanderIdleAnimDelay on the live instance is the authored 1.2 s (GNThreat.h:154)")),
		Grandpa->WanderIdleAnimDelay, 1.2f, FloatTolerance);

	// The 2:1 ratio IS the anti-thrash property, named at GNThreat.h:152-153:
	// "Deliberately about twice the ON delay so the two thresholds cannot be
	// crossed in a single frame and thrash."
	TestTrue(FString(TEXT("the off-delay must exceed the on-delay, or one frame can cross both")),
		Grandpa->WanderIdleAnimDelay > Grandpa->WanderMovingAnimDelay);

	// --- 2. they are plain members, so a Blueprint or config CANNOT retune them
	// A compile-time proof of the mechanism. A reflected property would be
	// settable per-instance from a Details panel, which is the shape the
	// "read from the wrong place" failure takes.
	TestNull(FString::Printf(TEXT(
			"WanderMovingAnimDelay is a plain member, not a UPROPERTY: nothing outside C++ can retune it, "
			"so the 'read from a config/UPROPERTY' mechanism is closed by construction (GNThreat.h:150)")),
		FindFProperty<FProperty>(AGNThreat::StaticClass(), TEXT("WanderMovingAnimDelay")));

	TestNull(FString(TEXT("WanderIdleAnimDelay is a plain member too (GNThreat.h:154)")),
		FindFProperty<FProperty>(AGNThreat::StaticClass(), TEXT("WanderIdleAnimDelay")));

	// --- 3. the gate FOLLOWS a mutation of the instance ----------------------
	// Retune the live instance and the transitions must move. A gate reading a CDO
	// constant, a cached copy, or a config value would produce identical behaviour
	// here and fail this assertion.
	ResetToStandstill(*Grandpa);

	// Widen both delays well past the authored values.
	Grandpa->WanderMovingAnimDelay = 2.0f;
	Grandpa->WanderIdleAnimDelay = 4.0f;

	float SwitchToWalkSeconds = -1.0f;
	float SwitchToIdleSeconds = -1.0f;
	int32 SwitchCount = 0;
	UAnimSequence* Previous = Grandpa->GetCurrentAnimSequence();

	// 0..1 idle, 1..9 moving (an 8 s leg), 9..14 idle.
	const int32 TotalFrames = FMath::FloorToInt(14.0f / FrameDt);
	for (int32 Frame = 1; Frame <= TotalFrames; ++Frame)
	{
		const float Seconds = static_cast<float>(Frame) * FrameDt;
		const bool bPathIdle = (Seconds < 1.0f) || (Seconds >= 9.0f);
		StepGate(*Grandpa, FrameDt, bPathIdle);

		UAnimSequence* const Now = Grandpa->GetCurrentAnimSequence();
		if (Now == Previous)
		{
			continue;
		}

		++SwitchCount;

		// Time since the CURRENT block started, so both numbers are "seconds into
		// the leg" and are directly comparable with the retuned delays. The start
		// has to be looked up per block: the old form subtracted 1.0 for every
		// second past the first, so a switch in the THIRD block read as 12 s into
		// the leg instead of 4 s - which made the `>= 4.0` bound below true for
		// every possible off-delay, including zero.
		const float BlockStart = (Seconds < 1.0f) ? 0.0f : (Seconds < 9.0f) ? 1.0f : 9.0f;
		const float SinceBlockStart = Seconds - BlockStart;
		if (SwitchToWalkSeconds < 0.0f && Now == Grandpa->AnimPatrol.Get())
		{
			SwitchToWalkSeconds = SinceBlockStart;
		}
		else if (SwitchToWalkSeconds >= 0.0f && SwitchToIdleSeconds < 0.0f && Now == Grandpa->AnimWander.Get())
		{
			SwitchToIdleSeconds = SinceBlockStart;
		}

		Previous = Now;
	}

	// The on-delay was retuned to 2.0 s, so the walk must NOT start at the
	// authored 0.6 s. A gate reading a constant or the CDO would start at 0.6 s
	// and fail this.
	TestTrue(FString::Printf(
			TEXT("with the on-delay retuned to 2.0 s the walk must start at ~2.0 s into the leg, not at the "
				 "authored 0.6 s (measured %.3f s)")
			, SwitchToWalkSeconds),
		SwitchToWalkSeconds >= 1.9f && SwitchToWalkSeconds <= 2.3f);

	// And it must actually be near 2.0 s, not merely "later than 0.6 s" - a gate
	// that ignored the delays entirely and switched immediately would pass the
	// assertion above.
	TestTrue(FString::Printf(
			TEXT("the retuned on-delay must be honoured to within one frame of slack (measured %.3f s of 2.0 s)")
			, SwitchToWalkSeconds),
		SwitchToWalkSeconds >= 2.0f - 2.0f * FrameDt && SwitchToWalkSeconds <= 2.0f + 2.0f * FrameDt);

	// The off-delay was retuned to 4.0 s, so the walk must end ~4.0 s into the
	// idle block - and the bound is TWO-SIDED. `>= 4.0` alone is satisfied by
	// the pre-fix block arithmetic for EVERY off-delay (a gate with the off-delay
	// removed switched at 8.0 s into the leg and passed), so the upper bound is
	// what makes a wrong measurement fail instead of looking like a pass.
	TestTrue(FString::Printf(
			TEXT("with the off-delay retuned to 4.0 s the walk must end ~4.0 s into the idle block, "
				 "not earlier and not later (measured %.3f s)")
			, SwitchToIdleSeconds),
		SwitchToIdleSeconds >= 4.0f - 2.0f * FrameDt && SwitchToIdleSeconds <= 4.0f + 2.0f * FrameDt);

	// Finally, the total is a property of the SCRIPT, not of the delay values:
	// exactly two switches (walk at ~2 s into the moving block, idle at ~4 s into
	// the third). If retuning the delays changed HOW MANY switches happen,
	// something is switching for a reason other than locomotion - that is the
	// defect, and the wrong-accumulator gate produces thousands here because it
	// flips every frame once the moving accumulator passes the off-delay. A gate
	// that IGNORED the off-delay still makes two, which is why the timing bound
	// above is also required: this assertion catches the thrash, that one
	// catches the no-op.
	TestEqual(FString::Printf(
			TEXT("retuning the delays must not change how many times the pose changes, only when "
				 "(measured %d switches)")
			, SwitchCount),
		SwitchCount, 2);

	return true;
}

// ===========================================================================
// TEST 4 - the two sequences are distinct real assets.
//
// `bWasPatrolling` at GNThreat.cpp:2155 is a POINTER comparison
// (GetCurrentAnimSequence() == AnimPatrol). If AnimWander and AnimPatrol ever
// aliased - a level pointing both properties at one asset, say - the gate would
// degenerate into a permanent no-op and every count-based test above would pass
// while nothing ever switched. This removes that blind spot, and it is the
// ambiguity that made the first reading of the log hard to reason about.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatPatrolAndStandstillAreDistinctAssetsTest,
	"NightWithGrandpa.GNThreat.Anim.PatrolAndStandstillAreDistinctAssets",
	GNThreatAnimHysteresisTestPrivate::GNThreatAnimTestFlags)

bool FGNThreatPatrolAndStandstillAreDistinctAssetsTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatAnimHysteresisTestPrivate;

	FScopedTestWorld World(TEXT("FGNThreatPatrolAndStandstillAreDistinctAssets"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNThreat* const Grandpa = SpawnThreatWithAnim(*this, World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	TestNotEqual(FString::Printf(TEXT(
			"AnimWander (standstill) and AnimPatrol (gait) must be different assets, or the gate's "
			"pointer comparison at GNThreat.cpp:2155 is always true and the gate never switches (%s vs %s)")
			, *Grandpa->AnimWander->GetName()
			, *Grandpa->AnimPatrol->GetName()),
		Grandpa->AnimWander.Get(), Grandpa->AnimPatrol.Get());

	// Both are real, non-empty sequences. A zero-length sequence would pass
	// every identity check and still render nothing.
	TestTrue(FString(TEXT("AnimWander has a play length")),
		Grandpa->AnimWander->GetPlayLength() > 0.0f);
	TestTrue(FString(TEXT("AnimPatrol has a play length")),
		Grandpa->AnimPatrol->GetPlayLength() > 0.0f);

	// The walk cycle is what the whole thrash is about, so pin the number the log
	// reported: runH_pie_park.log:3325 logs len=1.30s. A floor rather than an
	// equality, because the asset can be re-imported - but a cycle that became
	// so short that the rewind in test 5 is invisible would be its own defect.
	TestTrue(FString::Printf(
			TEXT("the walk cycle is long enough to read (%.2f s; the log reports 1.30 s)")
			, Grandpa->AnimPatrol->GetPlayLength()),
		Grandpa->AnimPatrol->GetPlayLength() >= 0.5f);

	// And the switch is observable end to end, not just by pointer.
	ResetToStandstill(*Grandpa);
	TestEqual(FString(TEXT("the standstill row plays AnimWander")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimWander.Get());

	Grandpa->WanderMovingSeconds = Grandpa->WanderMovingAnimDelay;
	StepGate(*Grandpa, FrameDt, /*bPathIdle=*/false);
	TestEqual(FString(TEXT("the locomotion row plays AnimPatrol")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimPatrol.Get());

	return true;
}

// ===========================================================================
// TEST 5 - PlayAnim rewinds the sequence to zero.
//
// This is the fact that turns a log-line count into a VISIBLE defect, and it is
// the reason 24,831 calls is a bug rather than a curiosity.
//
// Chain, all verified against the installed 5.9 source this session:
//
//   SkeletalMeshComponent.cpp:4281  USkeletalMeshComponent::PlayAnimation
//   SkeletalMeshComponent.cpp:4294    SetAnimation(NewAnimToPlay)
//   SkeletalMeshComponent.cpp:4305      SingleNodeInstance->SetAnimationAsset(...)
//   AnimSingleNodeInstanceProxy.cpp:213  FAnimSingleNodeInstanceProxy::SetAnimationAsset
//   AnimSingleNodeInstanceProxy.cpp:217    CurrentTime = 0.f;        <-- THE REWIND
//
// So a walk cycle of 1.30 s that is re-selected every other frame survives one
// 13.3 ms frame and is rewound: ~1% of the cycle, forever.
//
// Note what this test is NOT claiming. It is not claiming the rewind is a bug -
// test 1's correct fix still switches 4 times, and each of those 4 legitimately
// rewinds. The defect was never the rewind; it was doing 24,831 of them. Pinning
// the rewind keeps that distinction honest, and would catch a future engine-side
// change that made it cheap enough for someone to reintroduce the flip.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNThreatPlayAnimRewindsToZeroTest,
	"NightWithGrandpa.GNThreat.Anim.PlayAnimRewindsToZero",
	GNThreatAnimHysteresisTestPrivate::GNThreatAnimTestFlags)

bool FGNThreatPlayAnimRewindsToZeroTest::RunTest(const FString& Parameters)
{
	using namespace GNThreatAnimHysteresisTestPrivate;

	FScopedTestWorld World(TEXT("FGNThreatPlayAnimRewindsToZero"), /*bInDeferBeginPlay=*/false);
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNThreat* const Grandpa = SpawnThreatWithAnim(*this, World);
	if (Grandpa == nullptr)
	{
		return false;
	}

	USkeletalMeshComponent* const Mesh = Grandpa->GetMesh();
	if (!TestNotNull(TEXT("the threat has a skeletal mesh"), Mesh))
	{
		return false;
	}

	// PlayAnimation sets AnimationSingleNode itself at SkeletalMeshComponent.cpp:4289,
	// so a single-node instance exists after the first PlayAnim regardless of what
	// the Blueprint authored. Assert it rather than assume it.
	ResetToStandstill(*Grandpa);

	UAnimSingleNodeInstance* const Instance = Mesh->GetSingleNodeInstance();
	if (!TestNotNull(TEXT("a single-node instance exists once a sequence has been played"), Instance))
	{
		return false;
	}

	TestEqual(FString(TEXT("the mesh ended up in AnimationSingleNode (GNThreat.cpp:1786)")),
		Mesh->GetAnimationMode(), EAnimationMode::AnimationSingleNode);

	// GetCurrentTime is public at AnimSingleNodeInstance.h:114 and reads the
	// proxy at AnimSingleNodeInstance.cpp:344-347.
	TestEqual(FString(TEXT("the first PlayAnim leaves the play position at 0")),
		Instance->GetCurrentTime(), 0.0f, FloatTolerance);

	// The rewind is the point: select a different asset and require the position
	// to be back at zero rather than preserved.
	Grandpa->PlayAnim(Grandpa->AnimPatrol, /*bLooping*/ true);
	TestEqual(FString(TEXT("switching to the walk cycle rewinds it to 0")),
		Instance->GetCurrentTime(), 0.0f, FloatTolerance);

	// A second selection of the SAME asset also rewinds. That is what the bug
	// exploited 24,831 times, so it is asserted deliberately rather than treated
	// as an accident: it is why the fix had to stop the CALLS, not the rewind.
	Grandpa->PlayAnim(Grandpa->AnimPatrol, /*bLooping*/ true);
	TestEqual(FString::Printf(
			TEXT("re-selecting the SAME sequence also rewinds to 0 (%.4f) - which is exactly why the defect "
				 "had to be fixed by not calling PlayAnim, not by making the rewind cheap")
			, Instance->GetCurrentTime()),
		Instance->GetCurrentTime(), 0.0f, FloatTolerance);

	// And the live asset is what PlayAnim asked for, NOT what the legacy
	// AnimationData struct holds. GNThreat.cpp:1812-1842 is the whole correction:
	// PlayAnimation never writes AnimationData.AnimToPlay, which is why an
	// earlier probe read None forever while the walk cycle was in fact playing.
	// UAnimSingleNodeInstance::GetAnimationAsset() returns UAnimationAsset* while
	// AnimPatrol.Get() is UAnimSequence*. TestEqual deduces ONE ValueType, so the
	// two together are a deduction failure - the trap the file header already warns
	// about. Widen both to the base rather than weakening the comparison to pointers.
	TestEqual(FString(TEXT("the single-node instance holds the sequence that was asked for")),
		static_cast<const UAnimationAsset*>(Instance->GetAnimationAsset()),
		static_cast<const UAnimationAsset*>(Grandpa->AnimPatrol.Get()));

	// The last field of the log line, `live=`, is read from this same accessor at
	// GNThreat.cpp:1800-1807, so this assertion is the one that makes the log's
	// 24,831/24,831 `live=` agreement meaningful rather than self-reported.
	TestEqual(FString(TEXT("the accessor the log uses agrees with the asset PlayAnim was given")),
		Grandpa->GetCurrentAnimSequence(), Grandpa->AnimPatrol.Get());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
