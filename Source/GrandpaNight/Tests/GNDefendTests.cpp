// Night with Grandpa - the DEFEND verbs, asserted headless.
//
// ===========================================================================
// WHAT THIS FILE IS FOR
// ===========================================================================
//
// The authority is `_staging/roadmap/design_defend.md` §2 (hide), §3 (breath),
// §4 (rain and puddles), §5 (the file-by-file list) and §6.1 (this roster).
// Every contract below is asserted against the SHIPPED call path - the public
// setters the input handlers call, the getters the HUD and the AI read - and
// never against a copy of the arithmetic.
//
// THE SABOTAGE RULE. Each test names the product line whose removal or change
// must turn it red, in a `SABOTAGE:` comment. A test that cannot fail on the
// broken code is not a test (AGENTS.md §3 trap 5, known-false-claims.md §42),
// and this project has already shipped four tests that asserted the opposite
// of their own author's design. If you change a product line and this file
// stays green, the comment above the assertion was lying.
//
// WHAT THIS FILE CANNOT SEE, stated once here and repeated where it matters:
//
//   * The OVERLAP events. `AGNHideVolume`/`AGNPuddleVolume` report through
//     `OnComponentBeginOverlap`, which needs a ticking world with physics.
//     The fixtures below do not tick UWorld (design §6.4), so this file drives
//     the state machine through `RegisterHideVolume`/`RegisterPuddleVolume` -
//     the functions the overlap handlers call - and the overlap PATH itself is
//     UNVERIFIED until a PIE/packaged walk into a placed volume exists.
//   * The Blueprint hooks. `OnHidingChanged`/`OnBreathHoldChanged` are
//     BlueprintImplementableEvents; C++ has no body to observe and no counter
//     is exposed. The STATE each hook carries is asserted; the hook firing is
//     not, and `Hide.DeathClearsTheState` says so rather than implying it.
//   * The live-threat resolution of the breath loudness. `AGNCharacter` reads
//     it through `GetAuthGameMode()`, and a spawned GameMode is not a world's
//     AuthorityGameMode (see GNChaseTests.cpp:2297-2303), so the character
//     latches the CDO path here. The live path is exercised directly through
//     `AGrandpaNightGameMode::GetHideBreathLoudness()` with the threat's
//     `HearingRange` edited on the instance - `Breath.LoudnessIsDerivedFrom-
//     TheThreatRange` - which is the same function the character calls.
//
// ===========================================================================
// DEVIATION FROM design_defend.md §6.1, NAMED RATHER THAN HIDDEN
// ===========================================================================
//
// `Hide.SprintIsRefused` ("with bChaseGateOpen true and Shift held,
// IsChaseSprintActive()==false while hidden") is UNREACHABLE by design D4:
// `SetChaseGateOpen(true)` calls `ForceExitHide(TEXT("chase"))` before the gate
// write (GNCharacter.cpp:1869-1879), so no frame exists with `bHiding` and an
// open gate at once. The roster row's own premise can therefore never hold.
// Its place is taken by `Hide.ChaseForcesExit`, which asserts D4 itself - the
// gate opening ends the hide, and entry while the gate is open is refused. The
// defensive `!bHiding` term in `ApplySprintGait` is kept (it costs a
// comparison and the invariant is cheap), but it is not claimed as tested.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GNThreat.h"
#include "GNHudWidget.h"
#include "GrandpaNightGameMode.h"
#include "Hide/GNHideVolume.h"
#include "Hide/GNPuddleVolume.h"

// The friended test-only accessor: FGNCharacterTestAccessor::Tick reaches the
// protected AGNCharacter::Tick override, HandleMove reaches the move handler.
// See Tests/GNTestAccessors.h for why Tick is not simply made public.
#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNDefendTestPrivate
{
	// Exactly one filter (ProductFilter, AutomationTest.h:156) and at least one
	// application context (:151). No NonNullRHI: nothing in this file touches a
	// render target, so it must stay runnable under -nullrhi.
	static constexpr EAutomationTestFlags GNDefendTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::CommandletContext
		| EAutomationTestFlags::ProductFilter;

	/**
	 * A transient game world, transcribed from GNChaseTests.cpp:553-630 (which
	 * is itself the project's FScopedTestWorld pattern; it lives in a namespace
	 * inside a .cpp and is not reachable from this unit, so - as
	 * GNThreatPerceptionTests.cpp:112-121 already says - a transcription is the
	 * honest option, not an invention).
	 *
	 * Both InitializeActorsForPlay AND SetBegunPlay are load-bearing:
	 * `AActor::PostActorConstruction` gates BeginPlay on the world's BegunPlay
	 * flag (Actor.cpp:4509), and a character whose BeginPlay has not run has an
	 * uninitialised stamina pool - silently, with no warning.
	 */
	struct FScopedDefendWorld
	{
		explicit FScopedDefendWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None,
				EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false,
				WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
		}

		~FScopedDefendWorld()
		{
			if (World == nullptr)
			{
				return;
			}

			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : TActorRange<AActor>(World))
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
			World->DestroyWorld(/*bInformEngineOfWorld=*/false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			World = nullptr;
		}

		FScopedDefendWorld(const FScopedDefendWorld&) = delete;
		FScopedDefendWorld& operator=(const FScopedDefendWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine is null in this process, "
					 "or UWorld::CreateWorld refused)"), DebugName);
		}

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** Refuse loudly: a contract that never ran must not read as a pass. The
	 *  full argument is GNChaseTests.cpp:273-300. */
	static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
		return true;
	}

	/** AlwaysSpawn, so a fixture never silently fails to get its pawn because a
	 *  synthesized world has no floor to land on. */
	static FActorSpawnParameters DefendSpawnParams()
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Params;
	}

	static AGNCharacter* SpawnCharacter(FAutomationTestBase& Test, UWorld& World,
		const FVector& At = FVector::ZeroVector)
	{
		AGNCharacter* const Character = World.SpawnActor<AGNCharacter>(
			AGNCharacter::StaticClass(), At, FRotator::ZeroRotator, DefendSpawnParams());
		Test.TestNotNull(TEXT("an AGNCharacter spawns"), Character);
		return Character;
	}

	static AGNHideVolume* SpawnHideVolume(UWorld& World,
		const FVector& At = FVector::ZeroVector)
	{
		return World.SpawnActor<AGNHideVolume>(
			AGNHideVolume::StaticClass(), At, FRotator::ZeroRotator, DefendSpawnParams());
	}

	static AGNPuddleVolume* SpawnPuddleVolume(UWorld& World, float Strength)
	{
		AGNPuddleVolume* const Volume = World.SpawnActor<AGNPuddleVolume>(
			AGNPuddleVolume::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
			DefendSpawnParams());
		if (Volume != nullptr)
		{
			Volume->PuddleStrength = Strength;
		}
		return Volume;
	}

	/** Spawn a volume, register it, and enter cover. Returns false (with a test
	 *  failure already recorded) if any step did not produce a hidden pawn.
	 *  Uses the same two calls the overlap handler uses and the input handler
	 *  uses - RegisterHideVolume and SetHiding - never a state poke. */
	static bool EnterCover(FAutomationTestBase& Test, AGNCharacter& Character,
		UWorld& World)
	{
		AGNHideVolume* const Volume = SpawnHideVolume(World);
		if (!Test.TestNotNull(TEXT("a hide volume spawns"), Volume))
		{
			return false;
		}
		Character.RegisterHideVolume(Volume);
		Character.SetHiding(true);
		return Test.TestTrue(
			TEXT("the pawn is hidden (precondition for every breath contract)"),
			Character.IsHiding());
	}

	/** Hold the breath until the pool empties, ticking at 0.1 s. Leaves the pawn
	 *  in the forced-exhale state. */
	static void HoldUntilForcedExhale(AGNCharacter& Character)
	{
		for (int32 Step = 0; Step < 60 && Character.IsHoldingBreath(); ++Step)
		{
			FGNCharacterTestAccessor::Tick(Character, 0.1f);
		}
	}
}

// ===========================================================================
// 1. HIDE IS REFUSED WITH NO VOLUME, AND THE REFUSAL IS NOT A DEAD VERB.
//    design_defend.md §2.2, §6.1 row 1.
// ===========================================================================
//
// SABOTAGE: delete the `if (HideVolumesInRange.Num() == 0)` guard in
// AGNCharacter::SetHiding (GNCharacter.cpp:2069-2073). The first assertion -
// state stays false - then goes red, because the pawn flips hidden with
// nothing in range. The positive control at the end keeps the test honest in
// the other direction: a refusal that is actually "the verb does nothing"
// would leave the control red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideRefusedWithNoVolumeTest,
	"GrandpaNight.Defend.Hide.RefusedWithNoVolume",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideRefusedWithNoVolumeTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_no_volume"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	TestFalse(TEXT("a fresh pawn is not hidden"), Character->IsHiding());
	TestFalse(TEXT("and has no volume in range"), Character->HasHideVolumeInRange());

	Character->SetHiding(true);
	TestFalse(TEXT("SetHiding(true) with an empty registry leaves the pawn visible"),
		Character->IsHiding());

	// Positive control: with one volume registered the identical call succeeds.
	AGNHideVolume* const Volume = SpawnHideVolume(*World.World);
	if (!TestNotNull(TEXT("a hide volume spawns"), Volume))
	{
		return false;
	}
	Character->RegisterHideVolume(Volume);
	TestTrue(TEXT("the registry now reports a volume in range"),
		Character->HasHideVolumeInRange());
	Character->SetHiding(true);
	TestTrue(TEXT("and the same call now enters cover"), Character->IsHiding());

	return true;
}

// ===========================================================================
// 2. ENTERING FORCES THE TORCH OFF, AND IT CANNOT BE RELIT INSIDE.
//    design_defend.md §2.2 ("a light in cover defeats the verb"), §6.1 row 2.
// ===========================================================================
//
// SABOTAGE: delete either half - the `if (bFlashlightOn) SetFlashlight(false)`
// on entry (GNCharacter.cpp:2131-2134) or the `if (bOn && bHiding)` refusal in
// SetFlashlight - and one of the two assertions below goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideTorchTest,
	"GrandpaNight.Defend.Hide.EnterForcesTheTorchOffAndRefusesItBackOn",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideTorchTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_torch"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	Character->SetFlashlight(true);
	TestTrue(TEXT("the torch is on before entering cover"), Character->IsFlashlightOn());

	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}
	TestFalse(TEXT("entering cover switched the torch off"), Character->IsFlashlightOn());

	Character->SetFlashlight(true);
	TestFalse(TEXT("and it cannot be switched back on from inside the hide"),
		Character->IsFlashlightOn());
	TestTrue(TEXT("the refusal did not drop the hide itself"), Character->IsHiding());

	// Positive control: outside cover the same call still works, so the refusal
	// is the hide's and not a broken torch.
	Character->SetHiding(false);
	Character->SetFlashlight(true);
	TestTrue(TEXT("outside cover the torch relights normally"), Character->IsFlashlightOn());

	return true;
}

// ===========================================================================
// 3. COVER ANCHORS THE BODY. design_defend.md §2.2, §6.1 row 3.
// ===========================================================================
//
// SABOTAGE: remove the `bHiding` early-return in AGNCharacter::HandleMove (or
// its ConsumeInputVector call). The assertion after the hidden move then reads
// a non-zero pending vector - either because the new input was added, or
// because the pre-hide input was never consumed.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideAnchorsMovementTest,
	"GrandpaNight.Defend.Hide.AnchorsMovement",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideAnchorsMovementTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_anchors"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	// Control: outside cover the handler really does accumulate input, so the
	// zero below is the hide's doing and not a dead instrument.
	FGNCharacterTestAccessor::HandleMove(*Character, FVector2D(1.0f, 0.0f));
	TestTrue(TEXT("outside cover a move request accumulates pending input"),
		Character->GetPendingMovementInputVector().SizeSquared() > 0.0f);

	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}

	FGNCharacterTestAccessor::HandleMove(*Character, FVector2D(1.0f, 0.0f));
	TestTrue(TEXT("inside cover the same request adds nothing and the pending vector is "
				  "cleared, so the body is anchored"),
		Character->GetPendingMovementInputVector().SizeSquared() <= 0.0f);

	return true;
}

// ===========================================================================
// 4. A CHASE FORCES THE HIDE OPEN (D4), AND ENTRY IS REFUSED WHILE IT RUNS.
//    Substitutes for the unreachable `Hide.SprintIsRefused` - see the header.
// ===========================================================================
//
// SABOTAGE: delete the `if (bOpen) ForceExitHide(TEXT("chase"))` block in
// AGNCharacter::SetChaseGateOpen (GNCharacter.cpp:1874-1877). The first
// assertion - still hidden after the gate opens - goes red. Deleting the
// `bChaseGateOpen` refusal in SetHiding turns the second one red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideChaseForcesExitTest,
	"GrandpaNight.Defend.Hide.ChaseForcesExit",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideChaseForcesExitTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_chase"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}

	Character->SetChaseGateOpen(true);
	TestFalse(TEXT("the chase gate opening forces the hide open (D4)"),
		Character->IsHiding());

	Character->SetHiding(true);
	TestFalse(TEXT("and cover cannot be re-entered while the gate is open"),
		Character->IsHiding());

	// Positive control: with the gate closed again the same volume is enterable,
	// so the refusal above was the gate and not a consumed or destroyed volume.
	Character->SetChaseGateOpen(false);
	Character->SetHiding(true);
	TestTrue(TEXT("with the gate closed the same cover is enterable again"),
		Character->IsHiding());

	return true;
}

// ===========================================================================
// 5. SPACE HOLDS THE BREATH INSIDE COVER AND STILL JUMPS OUTSIDE.
//    design_defend.md §2.2 (option iii), §6.1 row 5.
// ===========================================================================
//
// SABOTAGE: restore the unconditional `Jump()` in AGNCharacter::HandleJumpStart
// (delete the `if (bHiding) { SetHoldingBreath(true); return; }` branch). The
// hidden half then records a jump request and a false breath state.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideSpaceDefersToBreathTest,
	"GrandpaNight.Defend.Hide.SpaceHoldsBreathInsteadOfJumping",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideSpaceDefersToBreathTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_space"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}

	Character->HandleJumpStart();
	TestTrue(TEXT("inside cover Space starts a breath hold instead"), Character->IsHoldingBreath());
	TestTrue(TEXT("and no jump was requested"), Character->bPressedJump == 0);

	// Control: outside cover the same key is still a jump. The hold is released
	// first because a held breath deliberately swallows the jump key-up
	// (HandleJumpEnd's comment) - the control must not depend on that path.
	Character->SetHoldingBreath(false);
	Character->ForceExitHide(TEXT("test"));
	TestFalse(TEXT("the pawn is out of cover"), Character->IsHiding());

	Character->HandleJumpStart();
	TestTrue(TEXT("outside cover the same key still jumps"), Character->bPressedJump != 0);

	return true;
}

// ===========================================================================
// 6. DEATH CLEARS COVER AND BREATH. design_defend.md §2.2, §6.1 row 6.
// ===========================================================================
//
// SABOTAGE: remove the `if (bHiding || bHoldingBreath) ExitHide(TEXT("death"))`
// block in AGNCharacter::TriggerDeath (GNCharacter.cpp:2914-2917). The pawn is
// then left hidden as a corpse and every state assertion below goes red.
//
// WHAT IS NOT ASSERTED, because it cannot be: the two Blueprint hooks
// (OnHidingChanged/OnBreathHoldChanged) fire inside ExitHide, and they are
// BlueprintImplementableEvents with no C++ body or counter. The STATE those
// hooks carry is what this test owns; the firing is UNVERIFIED headless.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideDeathClearsStateTest,
	"GrandpaNight.Defend.Hide.DeathClearsTheState",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideDeathClearsStateTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_death"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}
	Character->HandleJumpStart();
	TestTrue(TEXT("hidden and holding the breath, the state death must clear"),
		Character->IsHoldingBreath() && Character->IsHiding());

	Character->TriggerDeath();

	TestTrue(TEXT("the pawn is dead"), Character->IsDead());
	TestFalse(TEXT("death leaves cover"), Character->IsHiding());
	TestFalse(TEXT("death releases the breath hold"), Character->IsHoldingBreath());
	TestEqual(TEXT("the latched quiet-breath loudness is cleared"),
		Character->GetHideBreathLoudness(), 0.0f);
	TestEqual(TEXT("and the hide clock is reset, so a stale duration cannot be read"),
		Character->GetHideElapsedSeconds(), 0.0f);

	return true;
}

// ===========================================================================
// 7. LEAVING THE VOLUME ENDS THE HIDE. GNCharacter.cpp:1983-1990.
// ===========================================================================
//
// SABOTAGE: delete the `if (bHiding && CurrentHideVolume.Get() == Volume)
// ExitHide(TEXT("left-volume"))` arm of AGNCharacter::UnregisterHideVolume. A
// player who walks out of cover stays hidden anywhere in the level - cover
// becomes a buff you carry, which is the exact failure the comment names.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHideLeftVolumeTest,
	"GrandpaNight.Defend.Hide.LeftVolumeEndsHide",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHideLeftVolumeTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("hide_left_volume"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	AGNHideVolume* const Volume = SpawnHideVolume(*World.World);
	if (!TestNotNull(TEXT("a hide volume spawns"), Volume))
	{
		return false;
	}
	Character->RegisterHideVolume(Volume);
	Character->SetHiding(true);
	if (!TestTrue(TEXT("the pawn entered the volume it is standing in"), Character->IsHiding()))
	{
		return false;
	}

	Character->UnregisterHideVolume(Volume);
	TestFalse(TEXT("leaving the volume ends the hide"), Character->IsHiding());
	TestFalse(TEXT("and the volume is no longer in range"), Character->HasHideVolumeInRange());

	return true;
}

// ===========================================================================
// 8. BREATH SPENDS THE SPRINT POOL. design_defend.md §3.1-§3.2, §6.1 row 7.
// ===========================================================================
//
// SABOTAGE: change BreathStaminaDrainRate (1.2) to 1.0 in GNCharacter.h. The
// `pool / drain == 5.0` assertion goes red, and so does the exhale band: the
// hold then buys 6.0 s, so it is still running at the 5.1 s tick and no exhale
// is observed inside it.
//
// The 4.9/5.1 s split is the "boundary, not a restatement" half: at 4.9 s the
// hold must still be running, and the exhale must arrive by 5.1 s - a band and
// not a single tick, because 0.1f is not exact in binary and a tick-index
// assertion measures float error instead of the design.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendBreathPoolTest,
	"GrandpaNight.Defend.Breath.PoolIsTheStaminaPool",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendBreathPoolTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("breath_pool"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}
	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}

	const float Pool = Character->GetSprintStaminaPoolSeconds();
	const float Drain = Character->GetBreathStaminaDrainRate();
	TestTrue(TEXT("the drain rate is positive"), Drain > 0.0f);
	TestEqual(TEXT("the shared pool buys exactly 6.0/1.2 = 5.0 s of hold"),
		Pool / Drain, 5.0f, 0.001f);

	Character->SetHoldingBreath(true);
	if (!TestTrue(TEXT("the hold started"), Character->IsHoldingBreath()))
	{
		return false;
	}

	for (int32 Step = 0; Step < 49; ++Step)
	{
		FGNCharacterTestAccessor::Tick(*Character, 0.1f);
	}
	TestTrue(TEXT("0.1 s short of the 5.0 s the pool buys, the hold is still running"),
		Character->IsHoldingBreath());
	TestEqual(TEXT("stamina drained at BreathStaminaDrainRate for 4.9 s"),
		Character->GetSprintStaminaSeconds(), Pool - 49 * 0.1f * Drain, 0.002f);
	TestEqual(TEXT("and holding the breath made no noise at all"),
		Character->GetBreathNoiseCount(), 0);

	// THE EXHALE TICK IS A BAND, NOT AN INDEX. 0.1f is not exactly one tenth in
	// binary, and the per-tick decrement 0.1f*1.2f rounds on every subtraction, so
	// after fifty ticks the residual can land a few ULPs above zero and the exhale
	// arrives on tick fifty-one. Pinning it to tick 50 asserts the float error, not
	// the design - it did exactly that on this build (MEASURED,
	// _staging/testrun_w9_nullrhi.log.copy:4064 exhale fired with stamina=0.00,
	// :4070 the tick-50 assertion red with the hold still running). What the design
	// fixes is the 5.0 s the pool buys; 4.9..5.1 s is that claim with the float
	// noise inside its width.
	int32 ExhaleTick = 0;
	for (int32 Step = 50; Step <= 51; ++Step)
	{
		FGNCharacterTestAccessor::Tick(*Character, 0.1f);
		if (!Character->IsHoldingBreath())
		{
			ExhaleTick = Step;
			break;
		}
	}
	TestTrue(TEXT("the pool is empty and the hold is over by the 5.1 s tick"),
		ExhaleTick != 0);
	TestEqual(TEXT("stamina is floored at zero, never negative"),
		Character->GetSprintStaminaSeconds(), 0.0f, 0.0001f);
	TestEqual(TEXT("the forced exhale is the only noise the hold produced"),
		Character->GetBreathNoiseCount(), 1);

	// The failure's real cost: no recovery while the lock runs. One tick later
	// the pool must still be empty.
	FGNCharacterTestAccessor::Tick(*Character, 0.1f);
	TestEqual(TEXT("the breath recovery lock denies refill on the next tick"),
		Character->GetSprintStaminaSeconds(), 0.0f, 0.0001f);

	return true;
}

// ===========================================================================
// 9. THE FORCED EXHALE IS EXACTLY THE STALK THRESHOLD, NOT A LITERAL.
//    design_defend.md §3.3, §6.1 row 8.
// ===========================================================================
//
// SABOTAGE: hardcode any literal other than the threshold in
// AGNCharacter::ResolveForcedExhaleLoudness - 1.0 (GAMEPLAY_LOOP.md's rejected
// value), 0.5, or ChargeHearingThreshold - and the equality goes red. The value
// has ONE owner (AGNThreat) and this is the seam that proves the character does
// not carry a second copy.
//
// WHAT IT CANNOT DISTINGUISH: the CDO read and a literal 0.30 are the same
// number today. The live-threat half of the resolution
// (`GM->Threat->StalkHearingThreshold`) needs an AuthorityGameMode, which the
// headless fixture does not have - UNVERIFIED until a PIE run re-reads it.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendBreathForcedExhaleTest,
	"GrandpaNight.Defend.Breath.ForcedExhaleIsExactlyTheStalkThreshold",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendBreathForcedExhaleTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("breath_exhale"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}
	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}

	const AGNThreat* const ThreatCDO = GetDefault<AGNThreat>();
	const float StalkAt = ThreatCDO->StalkHearingThreshold;
	const float ChargeAt = ThreatCDO->ChargeHearingThreshold;
	AddInfo(FString::Printf(
		TEXT("thresholds: stalk %.4f, charge %.4f"), StalkAt, ChargeAt));
	TestTrue(TEXT("the two gates are distinct, or this test proves nothing"),
		StalkAt < ChargeAt);

	Character->SetHoldingBreath(true);
	HoldUntilForcedExhale(*Character);
	TestFalse(TEXT("the hold ended in the forced exhale"), Character->IsHoldingBreath());
	TestEqual(TEXT("the exhale emitted exactly StalkHearingThreshold"),
		Character->GetLastBreathNoiseLoudness(), StalkAt, 1e-6f);
	TestTrue(TEXT("which is below the charge gate, so the failure stalks and "
				  "never charges"),
		Character->GetLastBreathNoiseLoudness() < ChargeAt);

	return true;
}

// ===========================================================================
// 10. THE QUIET-BREATH LOUDNESS IS DERIVED FROM THE LIVE RANGE.
//     design_defend.md §3.3, §6.1 row 9.
// ===========================================================================
//
// SABOTAGE: replace `ComputeHideBreathLoudness(AudibleCm, Range)` in
// AGrandpaNightGameMode::GetHideBreathLoudness with the literal 0.075f. The
// 1000 cm case then still returns 0.075 and the assertion fails - that is the
// whole reason the second range exists.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendBreathDerivedFromRangeTest,
	"GrandpaNight.Defend.Breath.LoudnessIsDerivedFromTheThreatRange",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendBreathDerivedFromRangeTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("breath_range"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	const AGNCharacter* const CharacterCDO = GetDefault<AGNCharacter>();
	TestEqual(TEXT("the audible distance is the GDD's 3 m, authored on the character"),
		CharacterCDO->GetHideBreathAudibleCm(), 300.0f);
	TestEqual(TEXT("and the character's own rain factor defaults to 1.0 - the "
				   "authored 0.75 belongs to the GameMode and is pushed"),
		CharacterCDO->GetRainMaskingFactor(), 1.0f);

	// The GameMode reads the LIVE threat. Spawn one first so BeginPlay adopts it
	// (SpawnThreat, GrandpaNightGameMode.cpp:1024-1041).
	AGNThreat* const Threat = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector(500.0f, 0.0f, 0.0f), FRotator::ZeroRotator,
		DefendSpawnParams());
	if (!TestNotNull(TEXT("an AGNThreat spawns"), Threat))
	{
		return false;
	}

	AGrandpaNightGameMode* const GameMode =
		World.World->SpawnActor<AGrandpaNightGameMode>(DefendSpawnParams());
	if (!TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode))
	{
		return false;
	}
	if (!TestTrue(TEXT("the GameMode adopted the placed threat"), GameMode->Threat == Threat))
	{
		return false;
	}

	TestEqual(TEXT("at the shipped 4000 cm range the quiet breath is 300/4000 = 0.075"),
		GameMode->GetHideBreathLoudness(), 300.0f / 4000.0f, 1e-6f);

	Threat->HearingRange = 1000.0f;
	TestEqual(TEXT("at a 1000 cm range the same 3 m carries 300/1000 = 0.30 - a "
				   "literal 0.075 cannot pass this"),
		GameMode->GetHideBreathLoudness(), 300.0f / 1000.0f, 1e-6f);

	// The character's own latch, in the CDO-fallback path the fixture takes,
	// uses the same function: entering cover latches 300/4000, not a literal.
	AGNCharacter* const Character = SpawnCharacter(*this, *World.World, FVector(1000.0f, 0.0f, 0.0f));
	if (Character == nullptr)
	{
		return false;
	}
	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}
	TestEqual(TEXT("the hiding pawn latched the derived value"),
		Character->GetHideBreathLoudness(),
		AGNCharacter::ComputeHideBreathLoudness(300.0f, 4000.0f), 1e-6f);

	return true;
}

// ===========================================================================
// 11. A QUIET BREATH DOES NOT PROMOTE A WANDERER; THE EXHALE DOES.
//     design_defend.md §3.3, §6.1 row 10.
// ===========================================================================
//
// SABOTAGE: raise the quiet value above StalkHearingThreshold (e.g. author
// HideBreathAudibleCm as 2000 cm) - the first assertion then reads Stalk. A
// second, subtler sabotage: gate the tracking on the threshold, so the exhale
// no longer promotes - the second assertion goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendBreathQuietDoesNotPromoteTest,
	"GrandpaNight.Defend.Breath.QuietBreathingDoesNotPromoteAWanderer",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendBreathQuietDoesNotPromoteTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("breath_promote"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator,
		DefendSpawnParams());
	if (!TestNotNull(TEXT("an AGNThreat spawns"), Grandpa))
	{
		return false;
	}

	// A stand-in for the player: OnPerceptionUpdated only IsValid()s the source.
	AActor* const Player = World.World->SpawnActor<AActor>(DefendSpawnParams());
	if (!TestNotNull(TEXT("a player stand-in exists for the stimulus to name"), Player))
	{
		return false;
	}

	const float Quiet = AGNCharacter::ComputeHideBreathLoudness(
		GetDefault<AGNCharacter>()->GetHideBreathAudibleCm(),
		GetDefault<AGNThreat>()->HearingRange);
	const float StalkAt = GetDefault<AGNThreat>()->StalkHearingThreshold;
	AddInfo(FString::Printf(TEXT("quiet breath %.4f against stalk gate %.4f"),
		Quiet, StalkAt));
	TestTrue(TEXT("the quiet breath is below the gate - otherwise hiding would be "
				  "self-defeating"), Quiet < StalkAt);

	TestEqual(TEXT("he starts in Wander"), Grandpa->GetThreatState(), EGNThreatState::Wander);

	const FVector Where(400.0f, 0.0f, 0.0f);
	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Quiet, Where);
	TestEqual(TEXT("a quiet breath refreshes his fix without promoting him out of Wander"),
		Grandpa->GetThreatState(), EGNThreatState::Wander);

	FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, StalkAt, Where);
	TestEqual(TEXT("the forced exhale, exactly at the gate, does promote him to Stalk"),
		Grandpa->GetThreatState(), EGNThreatState::Stalk);

	return true;
}

// ===========================================================================
// 12. A VOLUNTARY RELEASE IS SILENT AND RECOVERY STARTS.
//     design_defend.md §3.3, §6.1 row 11.
// ===========================================================================
//
// SABOTAGE: route the voluntary release through the exhale path (call
// EmitBreathNoise in SetHoldingBreath's `!bActive` branch). The noise count
// then increments and the first assertion goes red; deleting the release's
// BreathNoiseTimer reset makes the quiet cadence fire early and does the same.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendBreathReleaseSilentTest,
	"GrandpaNight.Defend.Breath.ReleaseIsSilentAndRecoveryStarts",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendBreathReleaseSilentTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("breath_release"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}
	if (!EnterCover(*this, *Character, *World.World))
	{
		return false;
	}

	const int32 CountBefore = Character->GetBreathNoiseCount();
	Character->SetHoldingBreath(true);
	for (int32 Step = 0; Step < 10; ++Step)  // 1.0 s of holding
	{
		FGNCharacterTestAccessor::Tick(*Character, 0.1f);
	}
	TestEqual(TEXT("a held breath emits nothing"), Character->GetBreathNoiseCount(), CountBefore);
	const float Spent = Character->GetSprintStaminaSeconds();
	TestTrue(TEXT("and it really spent the pool"), Spent < Character->GetSprintStaminaPoolSeconds());

	Character->SetHoldingBreath(false);
	TestEqual(TEXT("the voluntary release itself is silent"),
		Character->GetBreathNoiseCount(), CountBefore);

	const float Before = Character->GetSprintStaminaSeconds();
	FGNCharacterTestAccessor::Tick(*Character, 0.1f);
	TestTrue(TEXT("stamina recovers on the next tick after a voluntary release"),
		Character->GetSprintStaminaSeconds() > Before + KINDA_SMALL_NUMBER);

	return true;
}

// ===========================================================================
// 13. THE LOUDNESS LADDER: DRY / RAIN / RAIN + PUDDLE, AS ORDERING.
//     design_defend.md §4.2 and its table, §6.1 row 12.
// ===========================================================================
//
// The two tight margins are the point, and they are asserted as ORDERING
// against the live gates rather than as literals: crouch+puddle sits 0.025
// above the stalk gate and walk+puddle 0.028 below the charge gate. Retuning
// ANY of the three inputs re-runs this test.
//
// SABOTAGE: change any multiplier so a row crosses its gate - the design's own
// examples: RainMaskingFactor 0.75 -> 0.5 sends the crouch+puddle row below the
// stalk gate, and PuddleNoiseMultiplier 1.75 -> 1.0 flattens the puddle column
// entirely. Either turns a relation below red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendPuddleLadderTest,
	"GrandpaNight.Defend.Puddle.LadderOnDryRainAndPuddle",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendPuddleLadderTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("puddle_ladder"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	const float StalkAt = GetDefault<AGNThreat>()->StalkHearingThreshold;
	const float ChargeAt = GetDefault<AGNThreat>()->ChargeHearingThreshold;
	const float RainFactor = GetDefault<AGrandpaNightGameMode>()->RainMaskingFactor;
	const float PuddleMultiplier = Character->GetPuddleNoiseMultiplier();
	AddInfo(FString::Printf(
		TEXT("gates %.2f/%.2f, rain %.2f, puddle x%.2f"),
		StalkAt, ChargeAt, RainFactor, PuddleMultiplier));

	// --- DRY -----------------------------------------------------------------
	Character->SetRainMaskingFactor(1.0f);
	const float CrouchDry = Character->GetGaitNoiseLoudness(false, true);
	const float WalkDry = Character->GetGaitNoiseLoudness(false, false);
	const float SprintDry = Character->GetGaitNoiseLoudness(true, false);
	TestTrue(TEXT("a dry crouch is silent"), CrouchDry < StalkAt);
	TestTrue(TEXT("a dry walk stalks"), WalkDry >= StalkAt);
	TestTrue(TEXT("a dry sprint charges"), SprintDry >= ChargeAt);
	TestTrue(TEXT("the ladder is ordered crouch < walk < sprint"),
		CrouchDry < WalkDry && WalkDry < SprintDry);

	// --- RAIN ----------------------------------------------------------------
	Character->SetRainMaskingFactor(RainFactor);
	const float CrouchRain = Character->GetGaitNoiseLoudness(false, true);
	const float WalkRain = Character->GetGaitNoiseLoudness(false, false);
	const float SprintRain = Character->GetGaitNoiseLoudness(true, false);
	TestTrue(TEXT("a crouch in the rain is still silent"), CrouchRain < StalkAt);
	TestTrue(TEXT("a walk in the rain is still audible (0.4125 at the defaults, "
				   "0.028 above nothing)"),
		WalkRain >= StalkAt);
	TestTrue(TEXT("a sprint in the rain is still a charge"), SprintRain >= ChargeAt);

	// --- RAIN + PUDDLE -------------------------------------------------------
	AGNPuddleVolume* const Puddle = SpawnPuddleVolume(*World.World, 1.0f);
	if (!TestNotNull(TEXT("a puddle volume spawns"), Puddle))
	{
		return false;
	}
	if (!TestEqual(TEXT("the authored strength is what the character reads"),
			Puddle->PuddleStrength, 1.0f))
	{
		return false;
	}
	Character->RegisterPuddleVolume(Puddle);
	TestTrue(TEXT("the pawn is standing in the puddle"), Character->IsInPuddle());
	TestEqual(TEXT("and reads its strength"), Character->GetPuddleStrength(), 1.0f);

	const float CrouchPuddle = Character->GetGaitNoiseLoudness(false, true);
	const float WalkPuddle = Character->GetGaitNoiseLoudness(false, false);
	const float SprintPuddle = Character->GetGaitNoiseLoudness(true, false);
	AddInfo(FString::Printf(TEXT("rain+puddle: crouch %.4f walk %.4f sprint %.4f"),
		CrouchPuddle, WalkPuddle, SprintPuddle));

	TestTrue(FString::Printf(
			TEXT("a puddle betrays a crouch: %.4f >= the %.2f stalk gate - the GDD's "
				 "sentence made mechanical"), CrouchPuddle, StalkAt),
		CrouchPuddle >= StalkAt);
	TestTrue(FString::Printf(
			TEXT("a walk in a puddle is still below the charge gate: %.4f < %.2f, and "
				 "that 0.028 margin is load-bearing"), WalkPuddle, ChargeAt),
		WalkPuddle < ChargeAt);
	TestTrue(TEXT("a sprint in a puddle is still a charge"), SprintPuddle >= ChargeAt);

	// The puddle multiplies ON TOP of the rain, in that order: the composed
	// value is the dry value times both factors, not either one alone.
	TestEqual(TEXT("the composition is gait x rain x puddle"),
		WalkPuddle, WalkDry * RainFactor * PuddleMultiplier, 0.002f);

	// Unregistering removes the effect, so the multiplier is read from the live
	// list and not latched at registration.
	Character->UnregisterPuddleVolume(Puddle);
	TestFalse(TEXT("leaving the puddle clears the state"), Character->IsInPuddle());
	TestEqual(TEXT("and restores the rain-only value"),
		Character->GetGaitNoiseLoudness(false, false), WalkRain, 0.001f);

	return true;
}

// ===========================================================================
// 14. RAIN MASKS BUT DOES NOT SILENCE A WALK. design_defend.md §4.2, §6.1 row 13.
// ===========================================================================
//
// SABOTAGE: set the GameMode's RainMaskingFactor to 0.5. Walk x 0.5 = 0.275,
// below the 0.30 stalk gate - walk and crouch become indistinguishable and the
// assertion goes red. This is why 0.75 is the "Normal" column and not a taste.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendRainKeepsWalkAudibleTest,
	"GrandpaNight.Defend.Rain.MaskingKeepsWalkAudible",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendRainKeepsWalkAudibleTest::RunTest(const FString& Parameters)
{
	using namespace GNDefendTestPrivate;

	FScopedDefendWorld World(TEXT("rain_walk"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Character = SpawnCharacter(*this, *World.World);
	if (Character == nullptr)
	{
		return false;
	}

	const float StalkAt = GetDefault<AGNThreat>()->StalkHearingThreshold;
	const float RainFactor = GetDefault<AGrandpaNightGameMode>()->RainMaskingFactor;

	Character->SetRainMaskingFactor(RainFactor);
	const float Walk = Character->GetGaitNoiseLoudness(false, false);
	AddInfo(FString::Printf(TEXT("walk x rain = %.4f against %.2f"), Walk, StalkAt));

	TestTrue(FString::Printf(
			TEXT("a masked walk (%.4f) is still at or above the stalk gate (%.2f) - "
				 "rain covers a step, it does not delete it"),
			Walk, StalkAt),
		Walk >= StalkAt);

	// The other side of the same contract: masking is real, so the masked walk
	// must be STRICTLY quieter than the dry one. A factor of 1.0 would satisfy
	// the assertion above and fail this one.
	Character->SetRainMaskingFactor(1.0f);
	const float DryWalk = Character->GetGaitNoiseLoudness(false, false);
	TestTrue(TEXT("and masking really masks: the rain value is strictly below the dry one"),
		Walk < DryWalk);

	return true;
}

// ===========================================================================
// 15. ONE BAR, TWO SKINS. design_defend.md §3.4.
// ===========================================================================
//
// The bar itself is built and driven in GNHudWidget.cpp; these are the three
// pure rules behind it, tested without a widget because the suite has no PIE.
// The DRAWING of the bar is a render-gate item (AGENTS.md §4.1) and cannot be
// asserted here.
//
// SABOTAGE: make ShouldShowStaminaBar return true unconditionally - the
// "base loop shows no bar" assertion goes red. Change either band edge and the
// colour assertions go red. Drop the pulse's hold condition and the
// "opacity is 1.0 when not holding" assertion goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDefendHudBarTest,
	"GrandpaNight.Defend.Hud.OneBarTwoSkins",
	GNDefendTestPrivate::GNDefendTestFlags)

bool FGNDefendHudBarTest::RunTest(const FString& Parameters)
{
	// No world is needed: these are the widget's own static rules.
	TestFalse(TEXT("the bar does not exist in the base loop - GDD.md:166 keeps "
				   "sprint out of it"),
		UGNHudWidget::ShouldShowStaminaBar(false, false));
	TestTrue(TEXT("a chase shows the bar"), UGNHudWidget::ShouldShowStaminaBar(true, false));
	TestTrue(TEXT("a hide shows the same bar"), UGNHudWidget::ShouldShowStaminaBar(false, true));

	const FLinearColor Low = UGNHudWidget::StaminaBarColour(0.1f);
	const FLinearColor Mid = UGNHudWidget::StaminaBarColour(0.4f);
	const FLinearColor High = UGNHudWidget::StaminaBarColour(0.8f);
	TestTrue(TEXT("the three bands are three distinct colours"),
		!(Low.Equals(Mid)) && !(Mid.Equals(High)) && !(Low.Equals(High)));
	TestTrue(TEXT("the colour is stable inside a band"),
		UGNHudWidget::StaminaBarColour(0.6f).Equals(High)
		&& UGNHudWidget::StaminaBarColour(0.3f).Equals(Mid)
		&& UGNHudWidget::StaminaBarColour(0.05f).Equals(Low));

	TestEqual(TEXT("opacity is 1.0 whenever the breath is not being held"),
		UGNHudWidget::StaminaBarOpacity(0.1f, false, 0.13f), 1.0f);
	const float PulsePhase1 = UGNHudWidget::StaminaBarOpacity(0.1f, true, 0.125f);
	const float PulsePhase2 = UGNHudWidget::StaminaBarOpacity(0.1f, true, 0.375f);
	AddInfo(FString::Printf(TEXT("low-hold pulse: %.3f / %.3f"), PulsePhase1, PulsePhase2));
	TestTrue(TEXT("holding a low bar pulses, and the opacity stays in 0.45..1.0"),
		PulsePhase1 >= 0.45f && PulsePhase1 <= 1.0f
		&& PulsePhase2 >= 0.45f && PulsePhase2 <= 1.0f);
	TestTrue(TEXT("the two half-periods differ, so it is a pulse and not a constant"),
		!FMath::IsNearlyEqual(PulsePhase1, PulsePhase2, 0.01f));
	TestEqual(TEXT("a low bar that is NOT being held does not pulse"),
		UGNHudWidget::StaminaBarOpacity(0.1f, false, 0.125f), 1.0f);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
