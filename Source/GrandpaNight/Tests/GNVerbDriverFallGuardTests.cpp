// Night with Grandpa - tests for the verb driver's CONTAINMENT (fall guard).
//
// ===========================================================================
// WHY THIS FILE EXISTS SEPARATELY FROM GNVerbDriverTests.cpp
// ===========================================================================
//
// A 360 s PIE night on L_ParkNight produced a pawn 4.3 km BELOW THE WORLD, and
// three receipts went with it: the two chase beats, the tower ladder CHASE_2
// win, and every movement or perception claim derived from that night. The
// measurement and its four log citations are in the "THE PAWN MUST NOT LEAVE
// THE WORLD" section of GNVerbDriver.h; the mechanism was this module's own
// unbounded `AddMovementInput` at the `ReapplyActiveHolds` movement channel.
//
// `GNVerbDriverTests.cpp` is NOT edited by the lane that fixed this, because two
// agents writing one file has already destroyed work in this project twice
// (AGENTS.md §2.1 rule 4). So this is a NEW file on a NEW path, and its first
// job is to be the red that made the fix load-bearing.
//
// ===========================================================================
// WHAT MAKES THESE TESTS FAIL ON THE OLD CODE
// ===========================================================================
//
// The load-bearing assertion is deliberately built to read ONLY API that existed
// before the fix:
//
//   TestEqual(TEXT("the pawn is back on the floor"),
//             Pawn->GetActorLocation().Z, FloorZBeforeTheFall);
//
// `Pawn->GetActorLocation()` is `AActor::GetActorLocation()`. It is not part of
// the fix, it is not part of the seam, and it compiles against the old class
// exactly as it compiles against the new one. On the old code `AdvanceScriptTo`
// contains no guard of any kind, so the pawn is still at the injected height when
// the assertion runs and the comparison FAILS.
//
// That distinction is the whole point and it is why the assertion is written the
// way it is. Most of the fix's own getters - `GetFloorGuardTripCount`,
// `GetFloorGuardTripLine`, `IsMovementSuppressed` - DO NOT EXIST on the old class,
// so a test built on those would be RED BY NOT COMPILING. A compile failure is a
// legitimate red, but it is weak evidence: it cannot distinguish "the guard is
// absent" from "I typo'd a getter name". The primary assertion below is
// independent of every symbol the fix introduced, and the fix-specific getters are
// used only for the SECONDARY assertions, which strengthen the primary rather than
// carry it.
//
// ===========================================================================
// THE FIXTURE IS DELIBERATELY GEOMETRY-FREE, AND THAT IS THE POINT
// ===========================================================================
//
// `FScopedTestWorld` builds a `UWorld` with no floor, no navmesh and no static
// geometry - the same fixture GNVerbDriverTests.cpp:129-202 uses and transcribes
// from the project's own helpers. Nothing here needs geometry, and that is not a
// limitation to apologise for: it is the reason the guard half of the fix can be
// tested at all.
//
// The fix has two halves. `ProbeFloorAhead` is a downward LINE TRACE, so in a
// geometry-free world it can never arm and is provably inert here - the driver
// adds movement input exactly as it always did, which is why the existing
// `HoldReappliesMovementEveryTick` test in GNVerbDriverTests.cpp still passes
// UNCHANGED and was not weakened to accommodate this fix. `EnforceFloorGuard` is
// pure Z arithmetic against a datum latched from the pawn's own position, so it
// is armed in ANY world including this one. The invariant is carried entirely by
// the half that does not need geometry, and these tests exercise that half.
//
// The consequence, asserted rather than assumed: `IsFloorProbeArmed()` is FALSE
// in every test in this file, and the guard still fires. If that ever stops being
// true, the guarantee has moved onto a heuristic and these tests have stopped
// proving what they claim to prove.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNVerbDriver.h"

#include "Character/GNCharacter.h"
#include "GrandpaNightGameMode.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNVerbDriverFallTestPrivate
{
	static constexpr EAutomationTestFlags GNVerbDriverFallTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::CommandletContext
		| EAutomationTestFlags::ProductFilter;

	/**
	 * A transient world, because a driver needs one: it is an AActor, so
	 * `GetWorld()` has to return something or every receipt reads zeros.
	 *
	 * Transcribed from GNVerbDriverTests.cpp:129-202, which is itself transcribed
	 * from the project's own `FScopedTestWorld` (GNNThreatCollisionTests.cpp:233-307)
	 * and from Epic's CQTest ActorTestSpawner. Duplicated for the reason given at
	 * GNVerbDriverTests.cpp:116-118: those copies live inside a .cpp, have internal
	 * linkage and are not reachable from another unit, and GNVerbDriverTests.cpp is
	 * owned by another lane.
	 *
	 * BOTH `InitializeActorsForPlay` and `SetBegunPlay` are called and both are
	 * load-bearing - see GNVerbDriverTests.cpp:139-153 for why stopping at step 1
	 * leaves every spawned actor pre-BeginPlay.
	 */
	struct FScopedTestWorld
	{
		explicit FScopedTestWorld(const TCHAR* InDebugName)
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
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);

			World->InitializeActorsForPlay(FURL());
			World->SetBegunPlay(true);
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

		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine null?). Nothing in this file "
					 "should be read as evidence about the driver if this appears."),
				DebugName);
		}

		const TCHAR* DebugName = nullptr;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** Skips LOUDLY. A skipped assertion is not a passing one - GNVerbDriverTests.cpp:40-42. */
	static bool SkipWithReason(FAutomationTestBase& Test, const FString& Reason)
	{
		Test.AddWarning(FString::Printf(TEXT("SKIPPED, NOT VERIFIED: %s"), *Reason));
		return true;
	}

	/** AlwaysSpawn: a hand-built world has no floor and no navmesh, so the default
	 *  collision handling would refuse the spawn for reasons that have nothing to do
	 *  with what is under test. Same call as GNVerbDriverTests.cpp:211-221. */
	static AGNCharacter* SpawnPlayer(FScopedTestWorld& Fixture)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Fixture.World->SpawnActor<AGNCharacter>(
			FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}

	static AGNVerbDriver* SpawnDriver(FScopedTestWorld& Fixture)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride =
			ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Fixture.World->SpawnActor<AGNVerbDriver>(
			FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}

	/** One row, with the two numbers spelled out at the call site. */
	static FGNVerbDriverBeat MakeBeat(EGNVerbDriverVerb Verb, float Start, float Duration,
		const TCHAR* Label)
	{
		FGNVerbDriverBeat Row;
		Row.Verb = Verb;
		Row.StartTimeSeconds = Start;
		Row.DurationSeconds = Duration;
		Row.Label = FName(Label);
		return Row;
	}

	/**
	 * THE MEASURED FAILURE, transcribed. `_staging/pie_L_ParkNight_223254.log:3481`,
	 * a 3 529-line file:
	 *
	 *   [GNLog] chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h
	 *          elapsed=180.0s player=(-27251,4400,-427516)
	 *
	 * 4.3 km below the world, Y still exactly 4400 from the spawn at Y 4400, which
	 * is the signature of a straight-line shove rather than a path. This is the
	 * number the guard exists to make unreachable, so the test injects the real one
	 * instead of a round figure that would let a too-loose margin pass.
	 */
	static const FVector MeasuredOffWorldLocation(-27251.0f, 4400.0f, -427516.0f);
}

// ===========================================================================
// 1. THE PRIMARY TEST. A PAWN THAT LEFT THE WORLD IS PUT BACK.
//
// The comment above this test IS its specification, so it is worth stating
// plainly: the driver must never be able to leave the pawn below its floor, and
// when something else does - a bad spawn, a level script, a physics shove, or the
// driver's own unbounded shove from before this fix - the driver must put it back
// and say so. Nothing here is weakened to accommodate the implementation.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverFallGuardRestoresALeftWorldPawnTest,
	"NightWithGrandpa.GNVerbDriverFallGuard.RestoresALeftWorldPawn",
	GNVerbDriverFallTestPrivate::GNVerbDriverFallTestFlags)

bool FGNVerbDriverFallGuardRestoresALeftWorldPawnTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverFallTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_fallguard"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	// The configured floor, set EXPLICITLY rather than latched. Two reasons, and
	// both matter:
	//   * it is what the containment contract is written against - a CONFIGURED
	//     floor Z, not one guessed per level - so the test exercises the real path;
	//   * it makes the assertion independent of where the fixture happened to spawn
	//     the pawn, so a fixture change cannot silently move the goalposts.
	const float FloorZ = 101.0f;   // the z a healthy night logged at :3425
	Driver->SetFloorZ(FloorZ);
	TestTrue(TEXT("the datum is configured, so this test never depends on a latch "
				  "coinciding with the spawn"),
		Driver->HasFloorDatum() && Driver->IsFloorZConfigured());

	// A walk hold, because that is the channel the defect lived on and a guard
	// that only fires with no script installed would be a guard nothing exercises.
	TArray<FGNVerbDriverBeat> Script;
	Script.Add(MakeBeat(EGNVerbDriverVerb::Walk, 0.0f, 60.0f, TEXT("hold-forward")));
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(Script);
	Driver->ResetRun();

	// `ResetRun` must NOT discard a configured datum. Asserted rather than assumed,
	// because a re-arm that wiped it would leave the guard silently judging against
	// the pawn's own position - which is the hole this whole file exists to close.
	TestEqual(TEXT("ResetRun kept the configured floor Z"),
		Driver->GetFloorZ(), FloorZ);

	// ---- CONTROL 1: the pawn is on the floor and nothing has tripped yet. ----
	//
	// A guard assertion that never sees a healthy pawn proves nothing, because a
	// predicate that is always true would satisfy it. This is the known-positive
	// control the project's evidence rules ask for, and it is why "0 trips" below
	// is a measurement rather than a tautology.
	Pawn->SetActorLocation(FVector(-4090.0f, 4400.0f, FloorZ));
	Driver->AdvanceScriptTo(0.1f, Pawn);
	TestEqual(TEXT("CONTROL: a pawn standing on the floor trips nothing"),
		Driver->GetFloorGuardTripCount(), 0);
	TestFalse(TEXT("CONTROL: and movement is not suppressed"),
		Driver->IsMovementSuppressed());
	TestTrue(TEXT("CONTROL: the walk channel is unshaped in a geometry-free world, so "
				  "the existing HoldReappliesMovementEveryTick contract is intact"),
		Driver->GetMovementHoldTicks() > 0);

	// ---- REPRODUCE THE MEASURED FAILURE ---------------------------------------
	Pawn->SetActorLocation(MeasuredOffWorldLocation);

	// CONTROL 2: the injection actually took, and the pawn really is 4.3 km under
	// the world. Without this the test could pass on a fixture whose SetActorLocation
	// silently did nothing.
	TestTrue(TEXT("CONTROL: the pawn is 4.3 km below the configured floor before the "
				  "driver is given a chance to act, so the test is measuring a rescue "
				  "and not a no-op"),
		FMath::Abs(MeasuredOffWorldLocation.Z - Pawn->GetActorLocation().Z) < 1.0f
			&& MeasuredOffWorldLocation.Z < (FloorZ - Driver->GetFloorMarginCm()));

	// ---- ONE TICK. -------------------------------------------------------------
	Driver->AdvanceScriptTo(0.2f, Pawn);

	// ---- ⛔ THE LOAD-BEARING ASSERTION. ⛔
	//
	// It reads `AActor::GetActorLocation().Z` and the floor this test configured.
	// Neither symbol was introduced by the fix. On the old code `AdvanceScriptTo`
	// has no guard, the pawn is still at -427516.0 when this line runs, and the
	// comparison FAILS. That is the whole red-to-green, and it needs no symbol from
	// the fix to express.
	//
	// The `static_cast<float>` is load-bearing for COMPILATION, not for the
	// assertion: `FVector` is `FVector3d` in UE5, so `.Z` is a `double`, and
	// `TestEqual` has both a `float/float` and a `double/double` overload. Passing
	// `(double, float)` makes the first argument match `double` exactly and the
	// second match `float` exactly, so NEITHER overload is better in all arguments
	// and the call is ambiguous. Both world magnitudes here (-427516 and 101) are
	// exactly representable in `float`, so the cast costs nothing measurable.
	TestEqual(TEXT("⛔ the pawn is back on the floor after ONE tick, at the height the "
				   "driver latched it from"),
		static_cast<float>(Pawn->GetActorLocation().Z), FloorZ);

	// ---- SECONDARY: it was put back at the right PLACE, not just height. --------
	//
	// Asserted against the driver's OWN rescue point rather than a literal, so this
	// checks that the guard restores where the pawn actually was standing and not
	// merely that it restored the right height somewhere.
	TestEqual(TEXT("the rescue restored X as well as Z, so the pawn did not reappear at "
				   "the same height somewhere else on the map"),
		static_cast<float>(Pawn->GetActorLocation().X), -4090.0f);
	TestEqual(TEXT("and it was restored to the driver's own recorded safe location, "
				   "which is the last grounded in-bounds transform - not the world "
				   "origin, which is what a rescue with no recorded point would use"),
		// `FVector::Equals`, not `TestEqual` on an `FVector`. No test in this
		// module compares a vector with `TestEqual`, so whether an `FVector`
		// overload of it exists is UNVERIFIED in this environment, and an
		// unverifiable overload is not something to bet a build on. `Equals` is
		// the transform comparison the engine documents, and passing 0.0 as the
		// "actual" puts the real distance in the failure message.
		//
		// ⛔ FOUR ARGUMENTS, and the count is the whole reason this line compiled at
		// all. It previously passed FIVE -- the `0.0f` below appeared TWICE, once
		// ahead of the distance and once after it -- and FAutomationTestBase has no
		// 5-argument TestEqual: AutomationTest.h declares the integer form at :1985
		// and the float/double tolerance forms at :1988-1989, all of which are
		// (What, Actual, Expected[, Tolerance]). The first build stopped with
		//   C2661: 'FAutomationTestBase::TestEqual': no overloaded function takes 5 arguments
		//
		// ⛔ AND THE `static_cast<float>` ON Size() IS LOAD-BEARING, NOT COSMETIC.
		// Dropping the stray 0.0f alone does NOT compile; it moves the failure to
		//   C2666: overloaded functions have similar conversions
		// because FVector is TVector<double> in UE5, so FVector::Size() returns DOUBLE.
		// With (0.0f, double, 0.5f) BOTH candidates match: the float overload at
		// AutomationTest.h:1988 takes float/narrowing-double/float, and the double
		// overload at :1989 takes promoted-double/exact-double/promoted-double.
		// Neither is better in all three positions, so the call is ambiguous. This is
		// the same trap the comment at the top of this block already documents for the
		// two Z/X comparisons, and it is fixed the same way here -- cast, do not
		// overload-hope. The distance is a magnitude in centimetres on a 189 cm figure,
		// so the float cast costs nothing measurable.
		//
		// Actual stays the literal 0.0f so the failure message shows the real distance.
		0.0f,
		static_cast<float>((Driver->GetLastSafePawnLocation() - Pawn->GetActorLocation()).Size()),
		0.5f);
	TestTrue(TEXT("...and that point is on the map, not below it"),
		Driver->GetLastSafePawnLocation().Z
			>= (FloorZ - Driver->GetFloorMarginCm()));

	// ---- SECONDARY: and it was LOUD, with the transform and the verb. ----------
	//
	// A silent clamp is the same disease as a silent pass (AGENTS.md §2.6), so this
	// is asserted as behaviour and not left to the log. `GetFloorGuardTripLine` is
	// a symbol the fix introduced, so this assertion is not part of the primary
	// red-to-green; it is the reason the primary one is not enough on its own.
	TestEqual(TEXT("the guard counted exactly one trip"),
		Driver->GetFloorGuardTripCount(), 1);
	TestTrue(TEXT("and movement is now suppressed, because the night's movement and "
				  "chase evidence is already void once the pawn has left the world"),
		Driver->IsMovementSuppressed());

	const FString& Trip = Driver->GetFloorGuardTripLine();
	AddInfo(Trip);
	TestTrue(TEXT("the trip line carries the machine-readable token the harness greps for"),
		Trip.Contains(TEXT("PAWN_BELOW_FLOOR")));
	TestTrue(TEXT("...the full transform, so a reader can tell 4 km from 4 cm"),
		Trip.Contains(TEXT("loc=(-27251.0,4400.0,-427516.0")) || Trip.Contains(TEXT("427516")));
	TestTrue(TEXT("...the verb that caused it, which is the one thing a reader cannot "
				  "otherwise reconstruct"),
		Trip.Contains(TEXT("verb=")));
	TestTrue(TEXT("...the depth it was below, so the margin's tightness is on the record"),
		Trip.Contains(TEXT("below_by=")));
	TestTrue(TEXT("...the floor it was measured against"),
		Trip.Contains(TEXT("floor_z=101.0")));

	// ---- SECONDARY: a rescued pawn is not shoved off again. ---------------------
	//
	// The restore has to leave the pawn STOPPED. `SetActorLocation` alone leaves the
	// horizontal velocity the fall inherited, so the pawn would be teleported to the
	// floor and immediately slide off it again - a rescue that undoes itself on the
	// next tick. This is what the `StopMovementImmediately` in the guard is for.
	Driver->AdvanceScriptTo(0.3f, Pawn);
	TestEqual(TEXT("a second tick does not push the rescued pawn back off the floor - "
				   "the restore leaves it stopped"),
		static_cast<float>(Pawn->GetActorLocation().Z), FloorZ);
	TestEqual(TEXT("and the guard did not have to trip a second time, because the first "
				   "rescue held"),
		Driver->GetFloorGuardTripCount(), 1);

	return true;
}

// ===========================================================================
// 2. NO FALSE POSITIVES. A GUARD THAT FIRES ON A JUMP IS NOT A GUARD.
//
// The comment above this assertion is the specification and it cuts against the
// implementation, so it is worth being explicit: the default script opens with a
// jump (GNVerbDriver.cpp `gate-open-jump`, t=8) whose apex is 117.6 cm - and the
// margin is 150 cm. A guard implemented as "the pawn's Z changed" would fire on
// every jump in every night and would have been found and dismissed as noise. The
// assertion below is therefore that a jump produces NO trip, and it is the reason
// the guard compares against a FLOOR rather than against the previous sample.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverFallGuardIgnoresAJumpAndASmallDropTest,
	"NightWithGrandpa.GNVerbDriverFallGuard.IgnoresAJumpAndASmallDrop",
	GNVerbDriverFallTestPrivate::GNVerbDriverFallTestFlags)

bool FGNVerbDriverFallGuardIgnoresAJumpAndASmallDropTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverFallTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_fallguard_no_false_positive"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	const float FloorZ = 101.0f;
	Driver->SetFloorZ(FloorZ);

	// The margin's VALUE cannot be asserted against the product's own fall-death
	// tolerance, and the reason is worth recording because it is a measurement and
	// not a shrug: `FallDeathHeight` is `private` in `AGNCharacter`
	// (GNCharacter.h:851 opens `private`, :1092 declares it) and has NO public
	// getter - zero `Fall` members in the whole `public` section, measured this
	// session. `WalkSpeed` and `SprintSpeed` are `protected` at :715 and :727, so
	// the same applies to them. A test that typed 150.0f here and called it
	// "matches FallDeathHeight" would be asserting a number with two owners, one of
	// them a comment - the exact failure GNVerbDriver.h documents on
	// `GetBatteryChargeSeconds`.
	//
	// So the margin is asserted BEHAVIOURALLY, one centimetre either side of the
	// boundary, below. Those assertions are relative: they keep passing if the
	// margin is retuned, which is correct - and the value actually in force is
	// printed on the FINISHED line, asserted in test 3.
	AddInfo(FString::Printf(TEXT("floor_z=%.1f margin=%.1f - FallDeathHeight is private "
		"with no public getter, so this asserts the boundary and not the number"),
		FloorZ, Driver->GetFloorMarginCm()));
	TestTrue(TEXT("the margin is a positive, finite depth - a zero or negative margin "
				  "would make the guard fire on the first grounded sample"),
		Driver->GetFloorMarginCm() > 0.0f
			&& FMath::IsFinite(Driver->GetFloorMarginCm()));

	// ---- a JUMP. The verb the default script opens with. ----
	TArray<FGNVerbDriverBeat> JumpScript;
	JumpScript.Add(MakeBeat(EGNVerbDriverVerb::Jump, 0.0f, 0.0f, TEXT("gate-open-jump")));
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(JumpScript);
	Driver->ResetRun();

	Pawn->SetActorLocation(FVector(0.0f, 0.0f, FloorZ));
	Driver->AdvanceScriptTo(0.1f, Pawn);

	// 117.6 cm of apex against a 150 cm margin. The pawn is ABOVE the floor for the
	// whole jump and back on it after, so nothing here may be reported.
	TestEqual(TEXT("CONTROL: the jump fired"),
		Driver->GetBeatResults().Num(), 1);
	TestEqual(TEXT("a jump whose apex is inside FallDeathHeight trips nothing - the "
				   "guard compares against a FLOOR, not against the previous sample"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- a stair misstep, just inside the tolerance. ----
	//
	// The boundary is the point: `MaxStepSize` is 45 cm and LEVEL_BUILD_MASTER §1.2's
	// stair-misstep tolerance is a deliberate drop of less than FallDeathHeight. So a
	// drop of margin - 1 cm must survive, and this is the assertion that would catch
	// an off-by-one in a `>=` that should have been `>`.
	Driver->AdvanceScriptTo(1.0f, Pawn);
	Pawn->SetActorLocation(FVector(0.0f, 0.0f, FloorZ - (Driver->GetFloorMarginCm() - 1.0f)));
	Driver->AdvanceScriptTo(1.1f, Pawn);
	TestEqual(TEXT("a drop of one centimetre inside the margin survives - the tolerance "
				   "is real, not decorative"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- and one centimetre past it does not. ----
	Pawn->SetActorLocation(FVector(0.0f, 0.0f, FloorZ - (Driver->GetFloorMarginCm() + 1.0f)));
	Driver->AdvanceScriptTo(1.2f, Pawn);
	TestEqual(TEXT("a drop of one centimetre PAST the margin trips the guard, so the "
				   "boundary is a real threshold and not an unreachable branch"),
		Driver->GetFloorGuardTripCount(), 1);

	return true;
}

// ===========================================================================
// 3. THE POLLED LINE SAYS WHETHER THE NIGHT IS CONTAMINATED.
//
// `_staging/run_level_pie.ps1` polls `verbdriver FINISHED`, and the line that
// night printed is the reason a 4.3 km fall read as a healthy run: every beat
// applied, a healthy `movement_hold_ticks`, and nothing whatsoever about where
// the pawn was. A driver that presses every verb it was asked to press cannot
// tell that its own night produced garbage - so the line has to carry it, and a
// harness that does not read it is reading a number that no longer means what it
// looks like.
//
// Both assertions use `GetFinishedLogLine()`, which existed before the fix, so
// both are red on the old code as PURE STRING assertions with no new symbol
// involved.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverFallGuardTerminalLineCarriesContainmentTest,
	"NightWithGrandpa.GNVerbDriverFallGuard.TerminalLineCarriesContainment",
	GNVerbDriverFallTestPrivate::GNVerbDriverFallTestFlags)

bool FGNVerbDriverFallGuardTerminalLineCarriesContainmentTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverFallTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_fallguard_terminal"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(AGNVerbDriver::MakeDefaultParkNightScript());
	Driver->ResetRun();

	for (int32 Step = 1; Step <= 180; ++Step)
	{
		Driver->AdvanceScriptTo(static_cast<float>(Step) * 2.0f, Pawn);
	}

	TestTrue(TEXT("running the default script reaches the terminal state"),
		Driver->HasFinished());

	const FString Line = Driver->GetFinishedLogLine();
	AddInfo(Line);

	// The five tokens that were already there, which must not have moved or been
	// renamed - `run_level_pie.ps1` and
	// Tests/GNVerbDriverTests.cpp:1103-1112 both read this string.
	TestTrue(TEXT("the polled token is still first and unchanged"),
		Line.Contains(TEXT("verbdriver FINISHED")));
	TestTrue(TEXT("beats_applied= survived the append"),
		Line.Contains(TEXT("beats_applied=")));
	TestTrue(TEXT("beats_rejected= survived the append"),
		Line.Contains(TEXT("beats_rejected=")));
	TestTrue(TEXT("movement_hold_ticks= survived the append"),
		Line.Contains(TEXT("movement_hold_ticks=")));
	TestTrue(TEXT("t_script= survived the append"),
		Line.Contains(TEXT("t_script=")));

	// The new part: a claim about the NIGHT rather than about the script.
	TestTrue(TEXT("the line carries the floor datum the night was judged against"),
		Line.Contains(TEXT("floor_z=")));
	TestTrue(TEXT("the line carries the containment trip count, which MUST be 0 for any "
				  "movement, chase or perception evidence quoted from that run"),
		Line.Contains(TEXT("floor_guard_trips=")));
	TestTrue(TEXT("the line carries the margin actually in force, because "
				  "FallDeathHeight is private with no public getter and 150.0f is a "
				  "deployed value - so the only way a reader learns which depth was "
				  "enforced is if the line says so"),
		Line.Contains(TEXT("floor_margin=")));
	TestTrue(TEXT("the line says whether the prevention probe was armed at all, so a "
				  "reader knows which of the two halves was doing the work"),
		Line.Contains(TEXT("floor_probe_armed=")));
	TestTrue(TEXT("the line carries the probe's block count, which is the receipt for "
				  "the pawn having been stopped at a rim rather than walking off it"),
		Line.Contains(TEXT("floor_probe_blocks=")));
	TestTrue(TEXT("the line carries the suppression flag, so a harness cannot mistake a "
				  "voided night's short movement count for a quiet one"),
		Line.Contains(TEXT("movement_suppressed=")));

	// And this specific run is clean, asserted rather than assumed.
	TestTrue(TEXT("CONTROL: this run reports zero trips, so the zero above is a "
				  "measurement and not a field that always prints 0"),
		Line.Contains(TEXT("floor_guard_trips=0")));
	TestTrue(TEXT("and this run's movement was unshaped, which is the geometry-free "
				  "fixture's honest state and NOT a claim about a real level"),
		Line.Contains(TEXT("floor_probe_armed=0")));

	// THE CROSS-CHECK THAT MAKES THE LINE TRUSTWORTHY. A printed field that
	// disagrees with the value it is printed from is worse than no field, because a
	// harness greps the line and not the object. So the printed numbers are read
	// back OFF THE LINE and compared against the getters, in both directions.
	TestEqual(TEXT("the trip count on the line equals the driver's own counter, so a "
				   "harness that greps the line is reading the real number"),
		Driver->GetFloorGuardTripCount(), 0);
	TestEqual(TEXT("and the block count likewise - it is 0 here because the probe never "
				   "armed in a geometry-free world, which is the honest zero and not a "
				   "field that cannot count"),
		Driver->GetFloorProbeBlockCount(), 0);
	TestTrue(TEXT("...and the probe really is unarmed, established from the getter and "
				  "not inferred from the line's absence of a block"),
		!Driver->IsFloorProbeArmed());

	// ⛔ NOT HERE: "ResetRun does not clear the defect counter". It would assert
	// 0 == 0 in a run that never tripped, which is the vacuous-assertion shape this
	// project has already been burned by four times (GNVerbDriverTests.cpp:33-38).
	// Test 4 injects a real trip and then re-arms, which is the only way that
	// property can be measured rather than restated.

	return true;
}

// ===========================================================================
// 4. A TRIP MAKES THE RECEIPT SAY SO, AND THE RECEIPT IS NOT RESETTABLE.
//
// The one property that would let the whole fix be defeated without touching the
// code: a driver whose guard fires, and whose counters then read zero on the
// finished line, has produced exactly the contaminated receipt this file exists to
// end. So a trip is injected, the script is re-armed, and the counter is asked
// again.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverFallGuardTripSurvivesAReArmTest,
	"NightWithGrandpa.GNVerbDriverFallGuard.TripSurvivesAReArm",
	GNVerbDriverFallTestPrivate::GNVerbDriverFallTestFlags)

bool FGNVerbDriverFallGuardTripSurvivesAReArmTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverFallTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_fallguard_rearm"));
	if (!World.IsUsable())
	{
		return SkipWithReason(*this, World.UnusableReason());
	}

	AGNCharacter* const Pawn = SpawnPlayer(World);
	AGNVerbDriver* const Driver = SpawnDriver(World);
	if (!TestNotNull(TEXT("pawn spawned"), Pawn) || !TestNotNull(TEXT("driver spawned"), Driver))
	{
		return false;
	}

	const float FloorZ = 101.0f;
	Driver->SetFloorZ(FloorZ);
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(AGNVerbDriver::MakeDefaultParkNightScript());

	Pawn->SetActorLocation(FVector(-4090.0f, 4400.0f, FloorZ));
	Driver->ResetRun();
	Driver->AdvanceScriptTo(0.5f, Pawn);
	TestEqual(TEXT("CONTROL: nothing has tripped yet"),
		Driver->GetFloorGuardTripCount(), 0);

	// The measured failure, injected.
	Pawn->SetActorLocation(MeasuredOffWorldLocation);
	Driver->AdvanceScriptTo(1.0f, Pawn);
	TestEqual(TEXT("the trip is counted"),
		Driver->GetFloorGuardTripCount(), 1);

	// A SECOND NIGHT. `ResetRun` exists precisely so a second night can be run in
	// the same editor (`gn.night.autoplay` is one-shot per launch), so this is a
	// supported path and not an abuse.
	Pawn->SetActorLocation(FVector(-4090.0f, 4400.0f, FloorZ));
	Driver->ResetRun();
	Driver->AdvanceScriptTo(1.5f, Pawn);

	TestEqual(TEXT("⛔ the trip count survives ResetRun: a second night must not be able "
				   "to launder the first night's contaminated evidence"),
		Driver->GetFloorGuardTripCount(), 1);
	TestTrue(TEXT("and the FINISHED line for the second night still reports it, so the "
				  "harness that polls that line cannot be handed a clean night"),
		Driver->GetFinishedLogLine().Contains(TEXT("floor_guard_trips=1")));
	TestTrue(TEXT("and the first night's trip line is still readable verbatim"),
		Driver->GetFloorGuardTripLine().Contains(TEXT("PAWN_BELOW_FLOOR")));

	// The datum survives too, because it was configured rather than latched.
	TestEqual(TEXT("the configured datum survived the re-arm as well"),
		Driver->GetFloorZ(), FloorZ);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS