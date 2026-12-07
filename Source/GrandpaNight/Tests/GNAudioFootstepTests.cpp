// Automation tests are excluded from non-development builds. Without this guard
// this file is compiled into a SHIPPING binary, where it both breaks the build
// and ships test code to players. The eleven sibling test files already carry
// this guard; the macro is the engine's own (AutomationTest.h) and is what
// IMPLEMENT_SIMPLE_AUTOMATION_TEST requires in a non-shipping build. The reason
// is written out at length in GNAudioDirectorTests.cpp:1-13, where the same
// omission killed the first Shipping attempt with
// `error C2039: 'GetCategoryName': is not a member of 'FNoLoggingCategory'`.
#if WITH_DEV_AUTOMATION_TESTS

// Night with Grandpa - the SHIPPING player-footstep path.
//
// ===========================================================================
// WHAT DEFECT THIS FILE EXISTS FOR
// ===========================================================================
//
// Measured 2026-10-06, both halves, neither inherited:
//
//   * Every runtime caller of the three public footstep entry points was a
//     console command. Across the whole module:
//         PlayFootstep      <- gn.audio.step   (GNAudioDirector.cpp:3289)
//         PlaySurfaceStep   <- gn.audio.step2  (GNAudioDirector.cpp:3416)
//         PlayPuddleSplash  <- gn.audio.splash (GNAudioDirector.cpp:3454)
//     Every other reference is the declaration or a test. So the shipped build
//     was SILENT on the player's own footsteps.
//
//   * The seam that three research notes name as "the natural place to drive
//     this" has no implementer. OnFootstepTaken (GNCharacter.h:762) is a
//     BlueprintImplementableEvent, and a latin1 byte scan of all 647 files under
//     Content/ (643 .uasset + 4 .umap) finds "OnFootstepTaken" in 0 of them and
//     "K2Node_OverrideFunction" in 0 of them. The same scan's POSITIVE control
//     fired - "BlueprintGeneratedClass" in 5 files, "UbergraphPage" and
//     "K2Node_CallFunction" in BP_Threat.uasset - and its NEGATIVE control
//     ("ZQXJNeverAStringInAnyAsset999") returned 0, so the zero is measured
//     rather than an artefact of an instrument that cannot see Blueprints.
//
// In a game whose antagonist hunts by sound, a player who cannot hear themselves
// walk is not a polish item. Worse, it was an INCONSISTENCY: the same steps were
// still reported to UAISense_Hearing::ReportNoiseEvent (GNCharacter.cpp:2277), so
// Grandpa heard them and the audio bus stayed empty.
//
// ===========================================================================
// WHY THE PRIMARY ASSERTION IS A PRE-EXISTING OBSERVABLE
// ===========================================================================
//
// GetPlayerFootstepCount() is new, so a test built on it alone would not COMPILE
// against the old code. That is a failure, but a compile failure proves nothing
// about behaviour and cannot be watched to fail.
//
// So the load-bearing assertion is deliberately the one that already existed:
// the set of UAudioComponents in the world. It is the product's own output, it is
// what the mixer is handed, and CollectComponentsInWorld is transcribed from the
// pattern already proven at GNAudioDirectorTests.cpp:2759.
//
// DELETE THE SINGLE LINE `EmitPlayerFootsteps();` FROM Tick AND THIS FILE STILL
// COMPILES AND FAILS, with zero new components in the world. That is the claim
// worth making, and it is why the world diff is asserted and the counter is only
// a corroborating read.

#include "Misc/AutomationTest.h"

#include "Character/GNCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"
#include "GameFramework/DefaultPawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Sound/SoundBase.h"
#include "UObject/UObjectIterator.h"

namespace GNFootstepTestPrivate
{
	/**
	 * EditorContext | ClientContext so the suite runs both from the editor's
	 * Session Frontend and from a cooked -game client; ProductFilter alone as
	 * the single filter, which is what the static_assert at
	 * AutomationTest.h:4128-4134 demands. Transcribed from
	 * GNAudioDirectorTests.cpp:116-119 rather than re-derived.
	 */
	inline constexpr EAutomationTestFlags GFootstepTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	/**
	 * A standalone game instance with the director live on it.
	 *
	 * Transcribed from FGNTestWorld in GNAudioDirectorTests.cpp:770-844, including
	 * the two details that file calls out and that are not optional: the explicit
	 * `= default` (declaring the deleted copy ctor below suppresses the implicit
	 * default ctor, so without it every call site is a C2512), and the teardown
	 * ORDER - Shutdown() first while the world is whole, because that is what runs
	 * SubsystemCollection.Deinitialize() and destroys the pooled audio
	 * components; then DestroyWorldContext, so a world context does not pile onto
	 * GEngine across the several fixtures in one session; then DestroyWorld.
	 *
	 * Duplicated rather than shared because the original sits in a
	 * `namespace GNAudioTestPrivate` inside GNAudioDirectorTests.cpp and this lane
	 * may not edit that file to promote it. A second copy by constraint, not by
	 * choice.
	 */
	struct FGNFootstepTestWorld
	{
		FGNFootstepTestWorld() = default;

		UGameInstance* GameInstance = nullptr;
		UWorld* World = nullptr;

		bool Create(FAutomationTestBase& Test)
		{
			if (!GEngine)
			{
				Test.AddError(TEXT("GEngine is null: no engine context to host a standalone game instance. This test needs EditorContext or ClientContext, not a bare commandlet."));
				return false;
			}

			GameInstance = NewObject<UGameInstance>(GEngine, UGameInstance::StaticClass(),
				NAME_None, RF_Transient);
			if (!Test.TestNotNull(TEXT("NewObject<UGameInstance>"), GameInstance))
			{
				return false;
			}

			GameInstance->InitializeStandalone(TEXT("GNFootstepTestWorld"));
			World = GameInstance->GetWorld();

			// ResolveWorld() forwards to exactly this, so a null here means every
			// Play* entry point returns false for a reason that has nothing to do
			// with the footstep path.
			if (!Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World))
			{
				Destroy();
				return false;
			}

			// THE FIXTURE WAS NOT PRODUCING A WORLD THAT HAD ACTORS INITIALIZED, and
			// that is the defect behind every footstep failure in this file. Measured,
			// not inferred:
			//
			//   AActor::PostActorConstruction (Actor.cpp:4430) computes
			//       bool const bActorsInitialized = World && World->AreActorsInitialized();
			//   (:4436) and then guards InitializeComponents() (:4446), the collision
			//   pass (:4452) and - the one that matters here -
			//       PostInitializeComponents();                       (:4501)
			//   on it. So on a world where actors are not initialized, EVERY spawned
			//   actor skips PostInitializeComponents entirely.
			//
			// For a controller that skip is fatal, because
			// AController::PostInitializeComponents (Controller.cpp:303-309) is the ONLY
			// caller that registers a controller on a normal spawn:
			//       GetWorld()->AddController(this);
			// UWorld::AddController (World.cpp:6552) is what fills PlayerControllerList,
			// and GetPlayerControllerIterator is a bare CreateConstIterator over that
			// list (World.cpp) - no filtering, no fallback. APlayerController's override
			// adds SpawnPlayerCameraManager() on the same path.
			//
			// So the probe measured exactly that, and the numbers are the proof:
			//   cam_mgr=0            -> APlayerController::PostInitializeComponents never ran
			//   numPCs=0             -> UWorld::AddController never ran
			//   iterator_count=0     -> ResolveLocalPlayerController() returns nullptr
			//   direct PlaySurfaceStep=1 -> the audio path itself is completely healthy
			//
			// and ResolveLocalPlayerController gates on that iterator
			// (GNAudioDirector.cpp:3073-3080), so EmitPlayerFootsteps returned at its
			// `if (!Pawn)` guard with no log line at all. The product was never broken.
			// UGGameInstance::InitializeStandalone builds and InitWorld()s a world but
			// does not take it the last step to "actors are initialized", which a real
			// game reaches via InitializeActorsForPlay.
			//
			// So the fixture now takes that step. It is the same call UEngine/GameMode
			// makes, it asserts its own effect below so this cannot silently regress,
			// and it changes no product behaviour.
			World->InitializeActorsForPlay(FURL());
			if (!Test.TestTrue(TEXT("the fixture world reports its actors initialized - without this, "
				"every spawned actor skips PostInitializeComponents (Actor.cpp:4436/4501), a controller "
				"is never added to PlayerControllerList, and ResolveLocalPlayerController returns null"),
				World->AreActorsInitialized()))
			{
				Destroy();
				return false;
			}

			return Test.TestNotNull(TEXT("UGNAudioDirector is live on the standalone game instance"),
				GetDirector());
		}

		UGNAudioDirector* GetDirector() const
		{
			return GameInstance ? GameInstance->GetSubsystem<UGNAudioDirector>() : nullptr;
		}

		void Destroy()
		{
			if (GameInstance)
			{
				GameInstance->Shutdown();
				GameInstance = nullptr;
			}
			if (World)
			{
				if (GEngine)
				{
					GEngine->DestroyWorldContext(World);
				}
				World->DestroyWorld(false);
				World = nullptr;
			}
		}

		~FGNFootstepTestWorld()
		{
			Destroy();
		}

	private:
		FGNFootstepTestWorld(const FGNFootstepTestWorld&) = delete;
		FGNFootstepTestWorld& operator=(const FGNFootstepTestWorld&) = delete;
	};

	/**
	 * Every UAudioComponent registered in one specific world.
	 *
	 * The observation the primary assertion is built on, chosen over the
	 * director's own counter because it predates the fix and cannot be moved by
	 * changing a number the director stores about itself. Filtered on GetWorld()
	 * so the editor world and any earlier fixture's world are excluded - without
	 * that filter a diff counts another test's components.
	 */
	TArray<UAudioComponent*> CollectComponentsInWorld(UWorld* World)
	{
		TArray<UAudioComponent*> Found;
		for (TObjectIterator<UAudioComponent> It; It; ++It)
		{
			UAudioComponent* Component = *It;
			if (Component && Component->GetWorld() == World)
			{
				Found.Add(Component);
			}
		}
		return Found;
	}

	/**
	 * How many components are in Now but not in Before, AND hold a clip with a
	 * positive duration.
	 *
	 * The duration test is not decoration. A component that exists but carries no
	 * wave is a component that was created and never given anything, which is a
	 * DIFFERENT failure from silence and which a bare count would happily accept.
	 * USoundBase has no public Duration member - length comes from the virtual
	 * GetDuration() - and the director sets the length on the wave it hands over,
	 * which is the same reasoning GNAudioDirectorTests.cpp:869-871 records.
	 */
	int32 CountNewPlayingComponents(const TArray<UAudioComponent*>& Before, const TArray<UAudioComponent*>& Now)
	{
		int32 Count = 0;
		for (UAudioComponent* Candidate : Now)
		{
			if (Before.Contains(Candidate))
			{
				continue;
			}
			const USoundBase* const Wave = Candidate->Sound.Get();
			if (Wave && Wave->GetDuration() > 0.0f)
			{
				++Count;
			}
		}
		return Count;
	}

	/**
	 * Move a pawn the way walking would move it, for a headless fixture.
	 *
	 * SetWorldLocation on the ROOT component rather than AActor::SetActorLocation,
	 * and deliberately: a character's SetActorLocation goes through
	 * MoveComponent, which the character movement component can veto, and a veto
	 * would leave the pawn exactly where it was - turning this test into a silent
	 * no-op that reports "no footstep" for the right-looking wrong reason. The
	 * root component's world location is exactly what GetActorLocation() returns
	 * (AActor::GetActorLocation reads RootComponent), so this moves the datum the
	 * emitter actually reads and cannot be refused.
	 *
	 * The world has no tick, so walking speed is not available and is not needed:
	 * the emitter's predicate is "has the pawn travelled at least
	 * GetFootstepIntervalDistance() since the last step", and a teleport satisfies
	 * it exactly as walking does.
	 */
	bool TeleportPawn(AActor& Pawn, const FVector& Location)
	{
		USceneComponent* const Root = Pawn.GetRootComponent();
		if (!Root)
		{
			return false;
		}
		Root->SetWorldLocation(Location, /*bSweep*/ false, nullptr, ETeleportType::TeleportPhysics);
		return true;
	}
}

// ===========================================================================
// 1. The shipping defect itself - does a moving player make the bus speak?
// ===========================================================================

/**
 * THE LOAD-BEARING TEST. Its claim, in one sentence: before the fix there was no
 * path at all from a moving pawn to the footstep bus, and after the fix there is
 * exactly one step per interval of travel and none at all without travel.
 *
 * Structure, and why each part exists:
 *
 *   0. TWO warm-up ticks, then the baseline is taken. This ordering is not
 *      cosmetic and getting it wrong makes every later assertion wrong. Tick #1
 *      is the one that calls SetThreatState(Wander) and brings the BEDS up, which
 *      creates three or four audio components of its own. A baseline captured
 *      before that would make the first footstep's diff read 4 instead of 1. The
 *      second tick exists so the mix is fully settled before anything is measured,
 *      and Tick then asserts the count has NOT moved - which is the priming
 *      premise check, and it doubles as the first half of the stationary control.
 *   1. Hold the pawn STILL for 30 ticks and assert nothing was played. This is
 *      what makes the test about MOVEMENT rather than about ticking. Without it an
 *      implementation that fired a step every frame would pass, and on this
 *      codebase that is a real failure mode rather than a strawman: the footstep
 *      bus is rate-limited as well as cadence-limited, so a per-frame emitter is
 *      exactly what MinFootstepIntervalSeconds would hide. 30 ticks at 16 ms is
 *      0.48 s, which is more than twice the 0.20 s gate, so such an emitter would
 *      clear the gate at least twice inside the loop.
 *   2. Travel one interval and tick once. Assert the world GAINED a component
 *      holding a clip (the pre-existing observable), and that the counter moved.
 *   3. Wait past the seconds gate, travel a second interval, and assert a SECOND
 *      step. One step is not a cadence - a single emission is also what a
 *      fire-once bug produces - so the cadence claim needs a second data point.
 *      No component assertion here: the one-shot pool reuses its component, so
 *      the second step legitimately adds nothing new.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFootstepFiresOnPlayerMovementTest,
	"GrandpaNight.AudioFootstep.ShippingPath.FiresOnPlayerMovement",
	GNFootstepTestPrivate::GFootstepTestFlags)

bool FGNFootstepFiresOnPlayerMovementTest::RunTest(const FString& Parameters)
{
	using namespace GNFootstepTestPrivate;

	FGNFootstepTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}

	UGNAudioDirector* const Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- the fixture: a local controller possessing a real AGNCharacter ------
	//
	// A local controller is required, not optional: ResolveLocalPlayerController
	// gates the whole player-audio path on IsLocalController(), and the emitter
	// takes its pawn from PC->GetPawn(). Asserted rather than assumed - if the
	// engine's classification of a bare spawned controller ever changes, this
	// fails as a named fixture problem instead of as a mystery zero.
	APlayerController* const PC = TestWorld.World->SpawnActor<APlayerController>();
	if (!TestNotNull(TEXT("SpawnActor<APlayerController>"), PC))
	{
		return false;
	}
	// THE FIXTURE WAS WRONG HERE, and the assertion below is what caught it.
	//
	// A bare World->SpawnActor<APlayerController>() is NOT a local controller.
	// APlayerController::IsLocalController() (PlayerController.cpp:304) takes its
	// fast path on the private `bIsLocalPlayerController`, which is only ever set
	// by an explicit designation - SpawnActor alone does not set it, and a
	// standalone synthesized world has no ULocalPlayer to set it indirectly.
	// So ResolveLocalPlayerController (GNAudioDirector.cpp:3061) walked the
	// controller list, rejected this one on IsLocalController(), returned nullptr,
	// and the emitter returned at its `if (!Pawn)` guard before reaching ANY of the
	// logic this test is about. The failure it produced was honest and correctly
	// attributed: "a controller spawned in a standalone world is a local
	// controller" was a FALSE PREMISE in the fixture, not a product defect.
	//
	// The engine's own answer, and the exact sequence it uses: AGameModeBase::Login
	// spawns the controller and then calls NewPC->SetAsLocalPlayerController()
	// (GameModeBase.cpp:757-763). That setter is public
	// (PlayerController.h:2242 `public:` -> :2279) and its comment says outright it
	// exists "public for GameModeBase to use" - and a synthesized fixture IS
	// standing in for a game mode, so this is the sanctioned path rather than a
	// back door. It writes one private bool and touches no product behaviour.
	PC->SetAsLocalPlayerController();
	if (!TestTrue(TEXT("a controller designated local in a standalone world is a local controller, which is what ResolveLocalPlayerController requires"),
		PC->IsLocalController()))
	{
		return false;
	}

	AGNCharacter* const Character = TestWorld.World->SpawnActor<AGNCharacter>(
		FVector::ZeroVector, FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("SpawnActor<AGNCharacter>"), Character))
	{
		return false;
	}
	PC->Possess(Character);

	if (!TestTrue(TEXT("the local controller possesses the character, so PC->GetPawn() is it"),
		PC->GetPawn() == Character))
	{
		return false;
	}

	// Read the cadence OFF THE PAWN rather than typing 120, the same discipline
	// GNCharacter.h:633 asks of its own readers. It also lets the stimulus be
	// expressed in the product's units: one interval plus a margin, so a retune
	// of FootstepIntervalDistance moves the stimulus with it instead of leaving
	// the test pinned to a constant that has since moved.
	const float IntervalCm = Character->GetFootstepIntervalDistance();
	if (!TestTrue(FString::Printf(
			TEXT("the pawn reports a positive footstep interval (got %.2f cm)"), IntervalCm),
			IntervalCm > 0.0f))
	{
		return false;
	}

	const float SavedGate = Director->MinFootstepIntervalSeconds;
	Director->MinFootstepIntervalSeconds = 0.20f;

	const int32 StepsAtStart = Director->GetPlayerFootstepCount();

	// --- 0: warm up, prime, and only THEN take the baseline -----------------
	Director->Tick(0.016f);
	Director->Tick(0.016f);

	TestEqual(TEXT("warming up the director and priming the cadence plays no step: "
		"priming exists so a director that comes up mid-night does not fire one step for every "
		"centimetre the pawn covered while nobody was listening"),
		Director->GetPlayerFootstepCount(), StepsAtStart);

	// AFTER the beds are up. Captured before SetThreatState ran, this baseline
	// would make the footstep's diff read the beds too.
	const TArray<UAudioComponent*> ComponentsBefore = CollectComponentsInWorld(TestWorld.World);

	// --- 1: a stationary player is a silent player -------------------------
	for (int32 Index = 0; Index < 30; ++Index)
	{
		Director->Tick(0.016f);
	}

	TestEqual(TEXT("30 ticks (0.48 s, more than twice the 0.20 s gate) of a STANDING player play no step, "
		"so the emitter is gated on travel and not merely on ticking"),
		Director->GetPlayerFootstepCount(), StepsAtStart);
	TestEqual(TEXT("30 ticks of a standing player add nothing to the mix at all"),
		CountNewPlayingComponents(ComponentsBefore, CollectComponentsInWorld(TestWorld.World)), 0);

	// --- 2: travel one interval, and the bus speaks ------------------------
	if (!TestTrue(TEXT("the character's root component exists to be moved"),
		TeleportPawn(*Character, FVector(IntervalCm * 1.5f, 0.0f, 0.0f))))
	{
		return false;
	}
	Director->Tick(0.016f);

	// THE PRIMARY ASSERTION. Pre-fix the world gained nothing here, because
	// nothing in the module called a footstep entry point outside a console
	// command - and this observable exists on the old code, so deleting the
	// emitter's single call in Tick fails THIS LINE at runtime rather than at
	// compile time.
	TestEqual(TEXT("a pawn that travelled past the footstep interval puts exactly one NEW UAudioComponent "
		"holding a clip into the world"),
		CountNewPlayingComponents(ComponentsBefore, CollectComponentsInWorld(TestWorld.World)), 1);

	// Corroboration, and it is a SEPARATE mechanism rather than a restatement:
	// the counter only moves when PlaySurfaceStep returned true, i.e. after a clip
	// was really started on a voice. If it moved while the world diff stayed at
	// zero, the counter would be lying.
	TestEqual(TEXT("and the director's own step counter moved by exactly one"),
		Director->GetPlayerFootstepCount(), StepsAtStart + 1);

	// --- 3: a second interval makes a second step --------------------------
	//
	// Waited, not assumed: the seconds gate is real and reading FPlatformTime, so
	// skipping the wait would make this a flaky test whose failure says nothing
	// about the defect. 0.260 s against a 0.20 s gate absorbs timer granularity
	// on a loaded machine.
	const double Deadline = FPlatformTime::Seconds() + 0.260;
	FPlatformProcess::ConditionalSleep([Deadline]()
	{
		return FPlatformTime::Seconds() >= Deadline;
	}, 0.005f);

	if (!TestTrue(TEXT("the character moves again for the second step"),
		TeleportPawn(*Character, FVector(IntervalCm * 3.0f, 0.0f, 0.0f))))
	{
		return false;
	}
	Director->Tick(0.016f);

	TestEqual(TEXT("a second interval of travel produces a second step, so the emitter is a CADENCE "
		"and not a fire-once - which a single-emission bug would also satisfy"),
		Director->GetPlayerFootstepCount(), StepsAtStart + 2);

	Director->MinFootstepIntervalSeconds = SavedGate;
	return true;
}

// ===========================================================================
// 2. The negative control that the emitter is gated on the character at all
// ===========================================================================

/**
 * A pawn that is NOT an AGNCharacter must produce silence, rather than a fallback
 * cadence invented by this lane.
 *
 * This is the other half of the fix's honesty. EmitPlayerFootsteps deliberately
 * refuses to hard-code a 120 cm interval for a pawn it does not recognise, so a
 * level that ever possesses something else goes quiet - and this test is what
 * makes that a decision with a test on it instead of a silent hole. It is also
 * what keeps the "the cadence number is read off the pawn, never re-typed"
 * claim honest: a future change that reintroduces a literal here breaks this.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFootstepRefusesUnknownPawnTest,
	"GrandpaNight.AudioFootstep.ShippingPath.RefusesAnUnknownPawnRatherThanInventingACadence",
	GNFootstepTestPrivate::GFootstepTestFlags)

bool FGNFootstepRefusesUnknownPawnTest::RunTest(const FString& Parameters)
{
	using namespace GNFootstepTestPrivate;

	FGNFootstepTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}

	UGNAudioDirector* const Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	APlayerController* const PC = TestWorld.World->SpawnActor<APlayerController>();
	if (!TestNotNull(TEXT("SpawnActor<APlayerController>"), PC))
	{
		return false;
	}
	// Without this the controller is not local (see the long note in
	// FiresOnPlayerMovement) and this test passes VACUOUSLY: the emitter would
	// return at its `if (!Pawn)` guard, never reach the not-an-AGNCharacter branch
	// named below, and "no footstep" would be true because there was no controller
	// at all rather than because the pawn was the wrong class. It would have
	// passed with the whole emitter deleted. Same call the engine makes in
	// AGameModeBase::Login, GameModeBase.cpp:763.
	PC->SetAsLocalPlayerController();

	// ADefaultPawn, deliberately: it IS a pawn and it IS possessable, and it is
	// not an AGNCharacter. A bare APawn would not be possessable by a player
	// controller at all, which would test the wrong thing entirely.
	ADefaultPawn* const ForeignPawn = TestWorld.World->SpawnActor<ADefaultPawn>(
		FVector::ZeroVector, FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("SpawnActor<ADefaultPawn>"), ForeignPawn))
	{
		return false;
	}
	PC->Possess(ForeignPawn);

	if (!TestTrue(TEXT("the local controller possesses the non-AGNCharacter pawn"),
		PC->GetPawn() == ForeignPawn))
	{
		return false;
	}

	// Warm up before the baseline, for the same reason as the other test: the beds
	// come up on the first tick and create components of their own.
	Director->Tick(0.016f);
	Director->Tick(0.016f);

	const int32 StepsAtStart = Director->GetPlayerFootstepCount();
	const TArray<UAudioComponent*> ComponentsBefore = CollectComponentsInWorld(TestWorld.World);

	// Move it far enough that a naive distance cadence would fire several times
	// over - 5000 cm is 41 of the character's own 120 cm intervals.
	if (!TestTrue(TEXT("the foreign pawn can be moved"),
		TeleportPawn(*ForeignPawn, FVector(5000.0f, 0.0f, 0.0f))))
	{
		return false;
	}
	for (int32 Index = 0; Index < 30; ++Index)
	{
		Director->Tick(0.016f);
	}

	TestEqual(TEXT("a possessed pawn that is not an AGNCharacter plays no footstep, so this lane never "
		"introduces a second, private copy of the 120 cm step cadence"),
		Director->GetPlayerFootstepCount(), StepsAtStart);
	TestEqual(TEXT("and puts nothing on the audio bus"),
		CountNewPlayingComponents(ComponentsBefore, CollectComponentsInWorld(TestWorld.World)), 0);

	return true;
}

// ===========================================================================
// 3. The cadence datum must not survive a pawn swap
// ===========================================================================

/**
 * Re-possessing a different character must re-prime the cadence, not fire one
 * phantom step.
 *
 * This is not a hypothetical: UGNAudioDirector is a UGameInstanceSubsystem and
 * therefore deliberately OUTLIVES the map — that is the whole reason it is one,
 * so the ambience bed crosses L_ParkNight -> L_FactoryNight without re-loading
 * 6 MB of PCM (see the header's "WHY A GameInstanceSubsystem"). So the distance
 * datum it holds is a coordinate in a world that no longer exists, and the new
 * pawn is thousands of centimetres from it. Without an explicit re-prime the
 * first step of every level after the first is a phantom across the seam.
 *
 * The stimulus is a pawn swap rather than a map load, because a map load is not
 * reachable from a headless fixture and a pawn swap is the SAME condition the
 * emitter has to notice — the datum belonging to a different actor.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFootstepRePrimesOnPawnSwapTest,
	"GrandpaNight.AudioFootstep.ShippingPath.RePrimesTheCadenceOnAPawnSwap",
	GNFootstepTestPrivate::GFootstepTestFlags)

bool FGNFootstepRePrimesOnPawnSwapTest::RunTest(const FString& Parameters)
{
	using namespace GNFootstepTestPrivate;

	FGNFootstepTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}

	UGNAudioDirector* const Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	APlayerController* const PC = TestWorld.World->SpawnActor<APlayerController>();
	if (!TestNotNull(TEXT("SpawnActor<APlayerController>"), PC))
	{
		return false;
	}
	// Same fixture defect as the two above, and here it is what makes the assertion
	// at 'the first character's step registered' fail: with no local controller the
	// emitter never emits, so StepsAfterFirstWalk stays 0. That assertion is the
	// test's own guard against passing vacuously, and it did its job. See the long
	// note in FiresOnPlayerMovement; engine precedent is GameModeBase.cpp:763.
	PC->SetAsLocalPlayerController();

	AGNCharacter* const First = TestWorld.World->SpawnActor<AGNCharacter>(
		FVector::ZeroVector, FRotator::ZeroRotator);
	AGNCharacter* const Second = TestWorld.World->SpawnActor<AGNCharacter>(
		FVector::ZeroVector, FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("SpawnActor<AGNCharacter> (first)"), First)
		|| !TestNotNull(TEXT("SpawnActor<AGNCharacter> (second)"), Second))
	{
		return false;
	}

	const float IntervalCm = First->GetFootstepIntervalDistance();
	const float SavedGate = Director->MinFootstepIntervalSeconds;
	Director->MinFootstepIntervalSeconds = 0.20f;

	// --- walk the first character so the datum is a real, non-zero location ---
	PC->Possess(First);
	Director->Tick(0.016f);   // mix up + prime on First
	Director->Tick(0.016f);   // settle

	if (!TestTrue(TEXT("the first character moves"),
		TeleportPawn(*First, FVector(IntervalCm * 1.5f, 0.0f, 0.0f))))
	{
		return false;
	}
	Director->Tick(0.016f);

	const int32 StepsAfterFirstWalk = Director->GetPlayerFootstepCount();
	if (!TestTrue(TEXT("the first character's step registered, so the datum is somewhere real "
		"and this test is not passing because nothing ever emits"),
		StepsAfterFirstWalk > 0))
	{
		return false;
	}

	// --- swap the pawn, standing at the level transition's origin ------------
	//
	// Second is spawned at the world origin and the datum is at 1.5 intervals
	// along X, so the naive distance check would see a real, large jump and fire.
	PC->Possess(Second);
	if (!TestTrue(TEXT("the local controller now possesses the second character"),
		PC->GetPawn() == Second))
	{
		return false;
	}

	Director->Tick(0.016f);

	TestEqual(TEXT("the first tick after a pawn swap RE-PRIMES and plays no step, rather than "
		"firing a phantom step across the level seam"),
		Director->GetPlayerFootstepCount(), StepsAfterFirstWalk);

	// And the new pawn is fully live afterwards: one interval of travel on it
	// must still produce a step, so the re-prime is not a silencing bug.
	// Waits past the seconds gate, because the walk above already opened it.
	const double Deadline = FPlatformTime::Seconds() + 0.260;
	FPlatformProcess::ConditionalSleep([Deadline]()
	{
		return FPlatformTime::Seconds() >= Deadline;
	}, 0.005f);

	if (!TestTrue(TEXT("the second character moves"),
		TeleportPawn(*Second, FVector(IntervalCm * 1.5f, 0.0f, 0.0f))))
	{
		return false;
	}
	Director->Tick(0.016f);

	TestEqual(TEXT("and the new pawn is not silenced by the re-prime: its own interval of travel "
		"produces a step"),
		Director->GetPlayerFootstepCount(), StepsAfterFirstWalk + 1);

	Director->MinFootstepIntervalSeconds = SavedGate;
	return true;
}

// ===========================================================================
// 4. The surface table, asserted on its own
// ===========================================================================

/**
 * EPhysicalSurface -> EGNSurface, as a pure table.
 *
 * Why it needs its own test: the mapping is reached through a line trace, and a
 * headless fixture cannot author a UPhysicalMaterial to hang off a trace hit and
 * has no .uasset to reference one from. A mapping buried inside the trace is
 * therefore a mapping NOTHING can assert, which is how a wrong surface ships -
 * the bus plays, it just plays the wrong timbre everywhere, and no assertion in
 * the module can see it. That is why SurfaceTypeToFootstepSurface is public.
 *
 * What it deliberately does NOT claim: that the surfaces discriminate TODAY. The
 * project has zero PhysicalMaterial assets and DefaultEngine.ini sets no
 * DefaultPhysicalMaterial, so every real trace resolves to SurfaceType_Default
 * and therefore to WetConcrete on every level. These assertions are about the
 * TABLE being correct and TOTAL - that a designer who assigns a PhysicalMaterial
 * to a mesh gets a different pool with no code change, and that no surface type
 * can resolve to a pool with no files behind it.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNFootstepSurfaceMappingTest,
	"GrandpaNight.AudioFootstep.Surface.EPhysicalSurfaceMapsOntoAGeneratedPool",
	GNFootstepTestPrivate::GFootstepTestFlags)

bool FGNFootstepSurfaceMappingTest::RunTest(const FString& Parameters)
{
	// The three slots, NAMED rather than counted: a test asserting "3 rows" passes
	// just as happily if the three rows are the wrong three rows.
	//
	// ⛔ THE COMMENT HERE USED TO SAY THE CASTS WERE COMPULSORY, AND THAT WAS
	// FALSE. It claimed FAutomationTestBase had no templated TestEqual and that
	// passing two EGNSurface values "would not compile". UE 5.9 does have one —
	// `template<typename ValueType> bool TestEqual(const TCHAR* What, const
	// ValueType& Actual, const ValueType& Expected)` at AutomationTest.h:2324-2333
	// — and an uncast comparison is legal exactly because of it; the volume test
	// relies on that overload, uncast, at GNAudioVolumeTests.cpp:204-211. The
	// casts are kept because they are the house pattern (GameplayParkTests.cpp
	// does the same on EGNSceneId), NOT because the language requires them. The
	// `What` string carries the enum names so a failure stays diagnosable.
	TestEqual(TEXT("SurfaceType_Default maps to WetConcrete (0) - it is what DetermineSurfaceType returns "
		"for a null material, and with zero PhysicalMaterial assets in the project it is what every "
		"real step resolves to today"),
		static_cast<int32>(UGNAudioDirector::SurfaceTypeToFootstepSurface(SurfaceType_Default)),
		static_cast<int32>(EGNSurface::WetConcrete));
	TestEqual(TEXT("SurfaceType1 maps to WetConcrete (0), the documented dominant surface of a wet 1979 park"),
		static_cast<int32>(UGNAudioDirector::SurfaceTypeToFootstepSurface(SurfaceType1)),
		static_cast<int32>(EGNSurface::WetConcrete));
	TestEqual(TEXT("SurfaceType2 maps to Gravel (1)"),
		static_cast<int32>(UGNAudioDirector::SurfaceTypeToFootstepSurface(SurfaceType2)),
		static_cast<int32>(EGNSurface::Gravel));
	TestEqual(TEXT("SurfaceType3 maps to MetalGrate (2), which stands in for the catwalk grating"),
		static_cast<int32>(UGNAudioDirector::SurfaceTypeToFootstepSurface(SurfaceType3)),
		static_cast<int32>(EGNSurface::MetalGrate));

	// TOTALITY over the whole enum domain rather than a handful of named values.
	// EPhysicalSurface is an int-backed UNSCOPED enum (ChaosEngineInterface.h:20)
	// with SurfaceType_Default at 0 and 62 hidden SurfaceTypeN members after it,
	// so 0..64 covers the domain and is walked as integers rather than trusting a
	// hand-counted list.
	//
	// This is the assertion that matters most. A surface outside EGNSurface would
	// index FootstepVariants off the end in PlaySurfaceStep - a garbage pool read
	// rather than a clean refusal - so totality is a memory-safety claim, not a
	// tidiness one.
	int32 Total = 0;
	for (int32 Value = 0; Value <= 64; ++Value)
	{
		const EGNSurface Surface =
			UGNAudioDirector::SurfaceTypeToFootstepSurface(static_cast<EPhysicalSurface>(Value));
		if (!TestTrue(FString::Printf(
				TEXT("EPhysicalSurface %d maps inside the EGNSurface domain"), Value),
				Surface == EGNSurface::WetConcrete
					|| Surface == EGNSurface::Gravel
					|| Surface == EGNSurface::MetalGrate))
		{
			return false;
		}
		++Total;
	}
	TestEqual(TEXT("every value of the 0..64 surface-type domain was mapped"), Total, 65);

	// An ordinal past the domain is not a special case and must not be trusted:
	// it still has to land on a real pool.
	TestEqual(TEXT("a surface type far outside the authored range still resolves to a real surface (WetConcrete, 0)"),
		static_cast<int32>(UGNAudioDirector::SurfaceTypeToFootstepSurface(static_cast<EPhysicalSurface>(9999))),
		static_cast<int32>(EGNSurface::WetConcrete));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
