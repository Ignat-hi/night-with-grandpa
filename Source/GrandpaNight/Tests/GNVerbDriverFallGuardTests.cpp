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
//
// ===========================================================================
// WHY THREE OF THESE FAILED WHILE EVERY ASSERTION IN THEM WAS CORRECT
// ===========================================================================
//
// MEASURED 2026-10-04, and it is NOT the 1 cm off-by-one this file was blamed on.
// `_staging\testrun_w4r5_nullrhi.log`, 6 167 lines, all four failures in it:
//
//   * `Expected ... to be ...` / `Test Failed` assertion text: ZERO occurrences,
//     in the whole file, for any test.
//   * `Result={Fail}`: exactly 4 - the three here plus the deliberate
//     `GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` marker.
//   * the events block of each of the three failures contains exactly one
//     `Error:` entry, and it is the captured echo of a PRODUCT log line:
//       LogGNLog: [GNLog] verbdriver PAWN_BELOW_FLOOR ... [log]
//
// THE CAUSE, read out of the engine's own source, which IS present on this machine
// at `E:\fortnite\UE_5.9\Engine\Source\Runtime\Core` (the old `C:\Users\Ignat\UE5.8`
// tree still exists but is EMPTY; every engine line below was re-read against 5.9
// for the w99 review pass):
//
//   1. `EnforceFloorGuard` logs its trip at ERROR severity on purpose, because a
//      silent clamp is the same disease as a silent pass. That is
//      `GNVerbDriver.cpp:1469`, `UE_LOG(LogGNLog, Error, "%s", *LastFloorGuardTrip)`,
//      and it is NOT being changed here - the guard is committed and correct.
//   2. For the duration of a suite the framework installs itself on the log:
//      `AutomationTest.cpp:1347` `GLog->AddOutputDevice(&AutomationTestOutputDevice)`.
//   3. That device turns any Error line logged while a test is running into a test
//      ERROR EVENT: `AutomationTest.cpp:241-254` builds
//      `FormattedMsg = FString::Printf(TEXT("%s: %s"), *Category.ToString(), V)` with
//      `Event.Type = EAutomationEventType::Error` and calls `AddEvent`.
//   4. `AddEvent` records it, and a recorded error makes the test red:
//      `AutomationTest.cpp:1920` (the expected-message guard in `AddEvent`), and
//      `AutomationTest.cpp:1508`
//      `bTestSuccessful = bTestSuccessful && !CurrentTest->HasAnyErrors() && ...`.
//
// So these three tests must trip the guard - that IS their job - and each one was
// scored RED FOR BEHAVING EXACTLY AS SPECIFIED. `TerminalLineCarriesContainment` in
// this same file never trips the guard and passes, while emitting `Warning:` lines:
// Warnings are not promoted, because `bElevateLogWarningsToErrors` is absent from
// every ini under `Config\` (measured). That asymmetry is the whole signature.
//
// AND THE OFF-BY-ONE IS NOT THE CAUSE, which the log settles on its own:
// `testrun_w4r5_nullrhi.log:5592` (RestoresALeftWorldPawn) and `:5654`
// (TripSurvivesAReArm) both report `below_by=427467.0` - the intended 427 km
// measurement, 4.3 km under the floor - and no fixture change can move that. Only
// ONE of the three, at `:5570`, sits at `below_by=1.0`.
// ⛔ This project has four tests that asserted the opposite of their own stated
// design (AGENTS.md §3 trap 8), and this is the fifth instance of that family: a
// diagnosis assembled from the one log line that was quoted, with the other two
// failures attributed to it without having been measured.
//
// THE FIX IS THE ENGINE'S OWN MECHANISM FOR THIS, and it is STRONGER than
// suppression, not weaker. `AddExpectedErrorPlain` (AutomationTest.h:2005) registers
// a message the test EXPECTS to encounter:
//
//   * a matching log line is dropped by `AddEvent`'s guard at `AutomationTest.cpp:1920`
//     `if (!IsExpectedMessage(InEvent.Message, LogType))`, so the intended Error stops
//     scoring the test;
//   * and if it NEVER arrives, `HasMetExpectedMessages` adds a real Error of its own -
//     `AutomationTest.cpp:1932-1975`, "Expected ... did not occur" - so the test goes
//     RED when the guard is gone. Declaring the Error does not mute the guard's
//     removal. It is a second, independent way of catching it.
//
// ⛔⛔ AND THE PATTERN MUST BE `PAWN_BELOW_FLOOR trips=`, NOT JUST `PAWN_BELOW_FLOOR`.
// MEASURED, not theorised, and it is why `Occurrences` could not be 1 either.
//
// (1) The bare token also appears in a line emitted WHETHER OR NOT THE GUARD FIRES.
// `GNVerbDriver.cpp:1148-1152` logs at Warning severity on every advance in a
// geometry-free world:
//   "floor probe NOT ARMED - ... movement input is unshaped. The PAWN_BELOW_FLOOR guard
//    is armed regardless and is what makes leaving the world impossible"
// so `PAWN_BELOW_FLOOR` matches that line too. `trips=` is in the guard's own line
// (`GNVerbDriver.cpp:1447`, `"...PAWN_BELOW_FLOOR trips=%d phase=%s..."`) and in
// no other, so `trips=` discriminates.
//
// (2) And the inflated count is not hypothetical. With the bare token,
// `_staging\testrun_w4f1_nullrhi.log` prints the framework's own tally for this file:
//
//   Suppressed expected ('Warning') level log message or higher matching
//     'PAWN_BELOW_FLOOR' 1 times.        <- RestoresALeftWorldPawn
//   Suppressed expected ('Warning') ... 'PAWN_BELOW_FLOOR' 3 times.
//                                             <- MarginBoundaryIsPinnedOnBothSides
//   Suppressed expected ('Warning') ... 'PAWN_BELOW_FLOOR' 1 times.   <- the other two
//
// THREE, because that test trips twice and the NOT-ARMED warning matches as well. With
// `Occurrences = 1` the framework compares declared against actual
// (`AutomationTest.cpp:1964-1967`) and that test would have gone red with "found 3 time(s)"
// on a perfectly healthy run. So `Occurrences = 0` - "one or more, no upper limit"
// (`AutomationTest.h:1993-2001`) - is REQUIRED here, not merely cautious. The EXACT
// count is pinned instead by a first-class getter that log plumbing cannot perturb:
// `TestEqual(Driver->GetFloorGuardTripCount(), 1)` and `== 2`, which is a stronger
// statement than a log-occurrence counter would be.
//
// ⛔⛔ AND THE HONEST LIMIT OF THIS DECLARATION, which cost a build to find out and which
// I am recording rather than quietly dropping:
//
// ⛔ IT DOES NOT CATCH A REMOVED GUARD. It looks like it should - `HasMetExpectedMessages`
// raises a real `Error` when an expected message never arrives
// (`AutomationTest.cpp:1843-1852`, "did not occur") - but that check is never reached on
// a run where the test has already failed:
//
//   AutomationTest.cpp:1376
//     bTestSuccessful = bTestSuccessful && !CurrentTest->HasAnyErrors()
//                                    && CurrentTest->HasMetExpectedMessages();
//
// `&&` SHORT-CIRCUITS. By the time `InternalStopTest` runs, every `TestEqual` failure is
// already counted in `ExecutionInfo.Errors`, so `!HasAnyErrors()` is false and
// `HasMetExpectedMessages()` is never called. PROVEN: with `EnforceFloorGuard`
// short-circuited to `return false`, `_staging\testrun_w4f1guardoff2_nullrhi.log`
// contains ZERO "did not occur", ZERO "to occur N times" and ZERO "Suppressed expected",
// while the guard-ON run `_staging\testrun_w4f1_nullrhi.log` contains four "Suppressed
// expected". Exactly what that short-circuit predicts, and the reason the count of
// "Suppressed expected" is a receipt that the guard FIRED and nothing else.
//
// ⛔ SO THE GUARD-REMOVAL RED IS CARRIED ENTIRELY BY THE ASSERTIONS, and that is the
// right place for it anyway. Every one of them reads a pre-existing accessor -
// `AActor::GetActorLocation`, `GetFloorGuardTripCount`, `IsMovementSuppressed`,
// `GetFloorGuardTripLine`, `GetFinishedLogLine` - so none of them is red-by-compiling
// against a symbol the fix introduced. Measured, guard removed
// (`_staging\testrun_w4f1guardoff_nullrhi.log` and `..._guardoff2_nullrhi.log`,
// 213 found / 208 success / 5 fail): all four tests here go red on their own assertions -
//   RestoresALeftWorldPawn   "the pawn is back on the floor ... to be 101.000000, but
//                            it was -427516.000000"
//   IgnoresAJumpAndASmallDrop "a drop one MaxStepSize PAST the margin trips the guard
//                            ... to be 1, but it was 0"
//   MarginBoundaryIsPinnedOnBothSides  5 assertion failures, including
//                            "and half a centimetre PAST the margin trips EXACTLY ONCE
//                             ... to be 1, but it was 0"
//   TripSurvivesAReArm       "the trip is counted ... to be 1, but it was 0"
// with the intentional `GNChase.Geometry` marker the only other failure: zero collateral.
//
// ⛔ `bSuppressLogErrors` (AutomationTest.h:1608-1609) is the tempting one-liner and is
// NOT used: it is a STATIC member, so setting it leaks into every test that runs after
// this one in the same process.
//
// ===========================================================================
// THE REVERT TRAP THAT ALMOST MADE THIS LANE REPORT A COLLATERAL REGRESSION
// ===========================================================================
//
// RECORDED HERE BECAUSE IT PRODUCES A FALSE VERDICT, NOT A FALSE BUILD.
//
// The guard-removal experiment is: edit `GNVerbDriver.cpp`, build, run, revert, build,
// run. The revert step is where it goes wrong. `Copy-Item` PRESERVES the backup's
// `LastWriteTime`, so restoring a file that was backed up BEFORE the edit gives the
// restored source a timestamp OLDER than the object UBT just built from the edited
// version. UBT's dependency check then decides the file is up to date, compiles
// NOTHING, reports `Result: Succeeded`, and the suite runs against a DLL that still
// contains the short-circuit.
//
// Measured here: after the revert the build reported `Result: Succeeded` in 12.4 s and
// the suite reported 213 found / 208 success / 5 fail - all four of these tests red,
// with `PAWN_BELOW_FLOOR trips=` appearing ZERO times in the whole log, which is the
// exact signature of a guard-off binary and reads, to a tired lane at 01:30, like the
// fix had broken something else. The source hash was correct the entire time
// (FAFD31BA11573AEEB50C762AF89237805D1EBE89609C88C71077F7F1B84F4EE7, verified
// before and after) and `git status` reported the file clean - neither of which says
// anything about what is IN the binary.
//
// THE FIX IS TOUCH THE FILE, not to trust the build's own word for it:
//
//   (Get-Item <the .cpp>).LastWriteTime = Get-Date
//
// which took the next build to `[1/4] Compile [x64] Module.GrandpaNight.3.cpp` and the
// next run to 213 / 212 / 1.
//
// ⛔ THE GENERAL RULE, and it is the same shape as AGENTS.md §2.4's "never report a zero
// without proving the instrument": after any revert-and-rerun, confirm the BINARY moved,
// not just the source. `Binaries\Win64\UnrealEditor-GrandpaNight.dll` having a
// LastWriteTime NEWER than the source file is a one-line check that catches it.
//
// ===========================================================================
// WHERE THE FIXTURES NOW SIT, AND WHY NONE OF THEM IS 1 cm FROM ANYTHING
// ===========================================================================
//
// The margin is a BAND, `FloorZ - FloorMarginCm <= pawn Z < FloorZ`, and a test that
// sits one centimetre from either edge is measuring the edge, not the behaviour. So
// the behavioural tests moved clear of it, and the edge itself is pinned exactly once,
// on purpose, by test 5:
//
//   | Where                        | Pawn Z       | Depth vs `FloorZ - Margin` | Trips |
//   |------------------------------|--------------|----------------------------|-------|
//   | test 2, a small stair misstep | `FloorZ-45`  | -75 cm, 50% of the margin  | 0     |
//   | test 2, a real fall           | `FloorZ-195` | +45 cm, 30% past it        | 1     |
//   | test 5, on the datum          | `FloorZ`     | -150 cm, 2x the margin     | 0     |
//   | test 5, half the margin       | `FloorZ-75`  | -75 cm                     | 0     |
//   | test 5, half a cm INSIDE      | `FloorZ-149.5`| -0.5 cm  (the edge, pinned)| 0    |
//   | test 5, EXACTLY on it         | `FloorZ-150` | 0 cm, the `>` at :1430     | 0     |
//   | test 5, half a cm PAST        | `FloorZ-150.5`| +0.5 cm (the edge, pinned)| 1    |
//   | test 5, twice the margin      | `FloorZ-300` | +150 cm                    | 2     |
//   | test 2 and 4, the measurement | `FloorZ-427617`| +427467 cm              | 1     |
//
// 45 cm is the project's own `MaxStepSize` (cited in the comment below), so the two
// behavioural depths in test 2 are design numbers rather than round figures chosen to
// be safe, and they are symmetric: one `MaxStepSize` inside the margin and one
// `MaxStepSize` past it.
//
// The half-centimetre steps in test 5 are exactly representable in `float` at that
// magnitude (the pawn sits near z = -49, where float epsilon is ~4e-6), so the edge
// is settled by arithmetic and not by rounding.
//
// ⛔ AND THE MEASUREMENT IS NOT ROUNDED. `MeasuredOffWorldLocation` stays
// `(-27251, 4400, -427516)` verbatim, because that is what
// `_staging/pie_L_ParkNight_223254.log:3481` recorded, and a fabricated round figure is
// exactly how a test stops being load-bearing: 4.3 km and 4 cm print the same way
// without the trailing digits.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNVerbDriver.h"

#include "Character/GNCharacter.h"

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
	//
	// ⛔ THE EXPECTED ERROR IS DECLARED HERE, IMMEDIATELY BEFORE THE TRIP, and this
	// line is the difference between this test scoring red for doing its job and
	// scoring green for doing its job. The guard logs the trip at Error severity by
	// design (`GNVerbDriver.cpp:1469`) and the framework turns any Error logged
	// during a test into a test error (`AutomationTest.cpp:241-254`), so without this
	// declaration a CORRECT rescue is indistinguishable from a bug.
	//
	// ⛔ WHAT IT DOES NOT DO, because the measurement says so: it does NOT catch a removed
	// guard. `AutomationTest.cpp:1376` short-circuits `HasMetExpectedMessages()` away on
	// any run where the test has already failed, so a missing trip never reaches the
	// "did not occur" error. The red-on-removal is carried by the assertions below, which
	// is where it belongs. Full derivation and the receipts are in the file header;
	// `PAWN_BELOW_FLOOR trips=` and `Occurrences = 0` are both load-bearing there.
	AddExpectedErrorPlain(TEXT("PAWN_BELOW_FLOOR trips="), EAutomationExpectedErrorFlags::Contains, 0);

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
	// (GNCharacter.h:1357 opens `private`, :1690 declares it) and has NO public
	// getter - zero `Fall` members in the whole `public` section, measured this
	// session. `WalkSpeed` and `SprintSpeed` are `protected` at :1154 and :1166, so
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

	// ---- a stair misstep: comfortably INSIDE the tolerance. ----
	//
	// ⛔ NOT ONE CENTIMETRE INSIDE, and that is a deliberate change. This used to place
	// the pawn at `FloorZ - (Margin - 1.0f)` on the reasoning that "a drop of margin - 1
	// cm must survive, and this is the assertion that would catch an off-by-one in a
	// `>=` that should have been `>`". Both halves of that were wrong about what this
	// test is for. It pins a 1 cm gap, so it measures the EDGE and would go red for a
	// retune of the margin rather than for any change in behaviour - and the edge it
	// duplicated is now pinned deliberately, once, by test 5 on both sides at once.
	//
	// What this test actually claims is "a stair misstep is tolerated", so it uses the
	// project's own step: `MaxStepSize` is 45 cm, which is a real design number and not
	// a round figure picked to clear a threshold. At 45 cm below a 150 cm margin the
	// drop sits at 30% of the band - unambiguous on any reading, and comfortably inside
	// `FallDeathHeight` too, so it is a survivable misstep rather than a death.
	Driver->AdvanceScriptTo(1.0f, Pawn);
	const float MaxStepCm = 45.0f;   // UCharacterMovementComponent::MaxStepSize
	Pawn->SetActorLocation(FVector(0.0f, 0.0f, FloorZ - MaxStepCm));
	Driver->AdvanceScriptTo(1.1f, Pawn);
	TestEqual(TEXT("a MaxStepSize-sized stair misstep - 30% of the margin - survives, so "
				   "the tolerance is a band and not a hairline"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- and symmetrically PAST it: comfortably outside. ----
	//
	// One `MaxStepSize` PAST the margin, not one centimetre. Same number, opposite
	// side: 45 cm is 30% of the margin, so this is a fall the guard should refuse and
	// the assertion cannot be confused with the edge.
	//
	// The expected Error is declared HERE, immediately before the trip. See the file
	// header: the guard logs at Error severity on purpose, the framework scores that
	// as a test failure, so a test that trips the guard must first declare that it
	// means to. ⛔ It does not itself detect a removed guard - `AutomationTest.cpp:1376`
	// short-circuits the check away once the test has any error - so the two
	// assertions below carry the red. Measured, guard removed, in
	// `_staging\testrun_w4f1guardoff_nullrhi.log`: "to be 1, but it was 0".
	AddExpectedErrorPlain(TEXT("PAWN_BELOW_FLOOR trips="), EAutomationExpectedErrorFlags::Contains, 0);

	Pawn->SetActorLocation(FVector(0.0f, 0.0f, FloorZ - (Driver->GetFloorMarginCm() + MaxStepCm)));
	Driver->AdvanceScriptTo(1.2f, Pawn);
	TestEqual(TEXT("a drop one MaxStepSize PAST the margin trips the guard, so the far "
				   "side is a real threshold and not an unreachable branch"),
		Driver->GetFloorGuardTripCount(), 1);

	// ...and the depth it reported is the arithmetic, not a rounded story. `below_by`
	// is 45.0 because 150 + 45 is 195, and the guard does not reconstruct the depth
	// from the margin - it prints what it measured.
	const FString& Trip = Driver->GetFloorGuardTripLine();
	AddInfo(Trip);
	TestTrue(TEXT("the trip reports below_by=45.0, so the far side is pinned to the "
				  "depth that was actually placed, not merely to 'over the line'"),
		Trip.Contains(TEXT("below_by=45.0")));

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
	//
	// ⛔ Declared as an EXPECTED error first. This test cannot assert anything about a
	// trip without causing one, and the guard logs its trip at Error severity by
	// design (`GNVerbDriver.cpp:1469`), which the framework would otherwise score as a
	// test failure (`AutomationTest.cpp:241-254`). ⛔ It is NOT what makes this test red
	// when the guard is gone - `AutomationTest.cpp:1376` short-circuits that check away
	// once the test has any error, which is why the four assertions below are the
	// load-bearing part. Measured, guard removed, in
	// `_staging\testrun_w4f1guardoff_nullrhi.log`: "the trip is counted ... to be 1, but
	// it was 0", plus "the trip count survives ResetRun ... to be 1, but it was 0".
	// Full derivation, and why the pattern is `PAWN_BELOW_FLOOR trips=` with
	// `Occurrences = 0`, are in the file header.
	AddExpectedErrorPlain(TEXT("PAWN_BELOW_FLOOR trips="), EAutomationExpectedErrorFlags::Contains, 0);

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

// ===========================================================================
// 5. THE BOUNDARY ITSELF, PINNED ON BOTH SIDES, DELIBERATELY.
//
// This is the only test in the file that is allowed to sit on the edge, because it
// is the one whose SUBJECT is the edge. Every other fixture here was moved clear of
// it (see the table in the file header), so the off-by-one that this file was blamed
// for is now pinned by an assertion on both sides at once rather than smeared across
// a behavioural test that was never about the boundary.
//
// WHY IT IS WORTH A TEST OF ITS OWN. The guard's comparison is
//
//   GNVerbDriver.cpp:1429-1430
//     const double Depth = (static_cast<double>(FloorZ) - FloorMarginCm) - Location.Z;
//     if (Depth <= 0.0) { return false; }
//
// which is `<=`, so a pawn EXACTLY `FloorMarginCm` below the datum is still in
// bounds. The header argues that at length and it is the right call: at exactly the
// margin the pawn is also at exactly `FallDeathHeight`, where
// `GNCharacter.cpp:962-963` kills a drop only on `DropHeight > FallDeathHeight`, so
// `>` on both sides is a matched pair and a `>=` here would report a survivable
// stair misstep as a containment failure. But an argument in a comment is not a
// test, and this is the kind of thing a future retune of the margin breaks
// silently. So: both sides, half a centimetre either side of the line, plus the
// line itself.
//
// WHY HALF A CENTIMETRE. It is exactly representable in `float` at this magnitude.
// The pawn sits near z = -49, where float epsilon is about 4e-6 cm, so 0.5 cm is
// five orders of magnitude clear of the rounding - the edge is settled by
// arithmetic here, not by luck. Half a centimetre is also the finest step that is
// still legible in the `below_by=%.1f` the guard prints, so the printed receipt and
// the assertion can agree exactly.
//
// WHY THE BEHAVIOURAL DEPTHS ARE IN HERE TOO. Two rows above and below the edge at
// a third of the margin each. Without them this test would pass against a guard that
// merely has a threshold somewhere near 150, and would not notice if the margin were
// being compared against the WRONG datum entirely.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVerbDriverFallGuardMarginBoundaryIsPinnedOnBothSidesTest,
	"NightWithGrandpa.GNVerbDriverFallGuard.MarginBoundaryIsPinnedOnBothSides",
	GNVerbDriverFallTestPrivate::GNVerbDriverFallTestFlags)

bool FGNVerbDriverFallGuardMarginBoundaryIsPinnedOnBothSidesTest::RunTest(const FString& Parameters)
{
	using namespace GNVerbDriverFallTestPrivate;

	FScopedTestWorld World(TEXT("verbdriver_fallguard_boundary"));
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

	// This test guarantees two trips, so the guard's Error is declared up front rather
	// than at the moment of the first one. `Occurrences = 0` means "one or more", so the
	// deliberate Error stops scoring the test whether it fires once or twice.
	// ⛔ It is NOT what makes this test red when the guard is gone -
	// `AutomationTest.cpp:1376` short-circuits `HasMetExpectedMessages()` away on any run
	// where the test already has an error, so a missing trip never reaches the "did not
	// occur" check. The five assertions below carry the red, and the header has the
	// receipts: guard removed, `_staging\testrun_w4f1guardoff_nullrhi.log` records five
	// failures in this test, the first being "and half a centimetre PAST the margin
	// trips EXACTLY ONCE ... to be 1, but it was 0". Also why the pattern is
	// `PAWN_BELOW_FLOOR trips=` rather than the bare token: with the bare token this very
	// test's expectation matches THREE lines (two trips plus the NOT-ARMED warning), which
	// is in the header as the framework's own tally.
	AddExpectedErrorPlain(TEXT("PAWN_BELOW_FLOOR trips="), EAutomationExpectedErrorFlags::Contains, 0);

	// The walk hold, because the guard runs on every advance whether or not a script is
	// installed and this is the channel the defect lived on. A long duration so the
	// hold is still open at the end and the later steps are all real advances.
	TArray<FGNVerbDriverBeat> Script;
	Script.Add(MakeBeat(EGNVerbDriverVerb::Walk, 0.0f, 60.0f, TEXT("hold-forward")));
	Driver->SetNightDurationSeconds(360.0f);
	Driver->SetScript(Script);
	Driver->ResetRun();

	const float Margin = Driver->GetFloorMarginCm();
	// `FloorZ - Margin` is computed ONCE, in float, and every placement below is an
	// offset from it. Computing it once is deliberate: the point of the test is the
	// guard's own arithmetic, so the fixture must not re-derive the threshold by a
	// different route and then quietly agree with itself.
	const float InBoundsFloorZ = FloorZ - Margin;
	const float EdgeCm = 0.5f;

	// Every placement in this test is at the same X/Y and differs ONLY in Z, so that
	// the threshold under test is the one and only thing varying. `FVector` rather
	// than the three-scalar `SetActorLocation` overload, to match the idiom used by
	// every other fixture in this file and to keep each row a single expression.
	const auto PlaceAtZ = [Pawn](const float InZ)
	{
		Pawn->SetActorLocation(FVector(-4090.0f, 4400.0f, InZ));
	};

	AddInfo(FString::Printf(
		TEXT("datum floor_z=%.1f margin=%.1f in-bounds edge=%.1f step=%.1fcm - the edge "
			 "is pinned in %.1fcm steps either side of %.1f, and the behaviour it "
			 "bounds is pinned a third of the margin out in both directions"),
		FloorZ, Margin, InBoundsFloorZ, Margin / 3.0f, EdgeCm, InBoundsFloorZ));

	// ---- CONTROL: standing on the datum trips nothing. --------------------------
	//
	// A predicate that is always true would satisfy every remaining row, so the
	// known-positive control comes first and is asserted, not assumed.
	PlaceAtZ(FloorZ);
	Driver->AdvanceScriptTo(0.1f, Pawn);
	TestEqual(TEXT("CONTROL: a pawn on the configured datum trips nothing"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- THE FAR INSIDE: a third of the margin, to one side. --------------------
	PlaceAtZ(FloorZ - (Margin / 3.0f));
	Driver->AdvanceScriptTo(0.2f, Pawn);
	TestEqual(TEXT("a third of the margin below the datum trips nothing, so the tolerance "
				   "is a BAND - the threshold is not the only thing it honours"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- THE INSIDE EDGE. --------------------------------------------------------
	PlaceAtZ(InBoundsFloorZ + EdgeCm);
	Driver->AdvanceScriptTo(0.3f, Pawn);
	TestEqual(TEXT("half a centimetre INSIDE the margin trips nothing"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- THE EDGE ITSELF. --------------------------------------------------------
	//
	// ⛔ This is the row the whole file was blamed for, now asserted on purpose.
	// `Depth == 0.0` exactly, so the `<=` at GNVerbDriver.cpp:1430 admits it. If this
	// ever goes red the margin has been compared with `>=` and the guard has started
	// calling a survivable stair misstep a containment failure.
	PlaceAtZ(InBoundsFloorZ);
	Driver->AdvanceScriptTo(0.4f, Pawn);
	TestEqual(TEXT("⛔ a pawn EXACTLY FloorMarginCm below the datum is IN BOUNDS - the `>` "
				   "and not `>=` at GNVerbDriver.cpp:1430, matching GNCharacter.cpp:962-963's "
				   "`DropHeight > FallDeathHeight` on the same number"),
		Driver->GetFloorGuardTripCount(), 0);

	// ---- THE OUTSIDE EDGE. -------------------------------------------------------
	PlaceAtZ(InBoundsFloorZ - EdgeCm);
	Driver->AdvanceScriptTo(0.5f, Pawn);
	TestEqual(TEXT("⛔ and half a centimetre PAST the margin trips EXACTLY ONCE, so the "
				   "boundary is a threshold and not a plateau"),
		Driver->GetFloorGuardTripCount(), 1);

	// ...and the guard measured the half centimetre rather than reconstructing it.
	// One `AdvanceScriptTo` calls `EnforceFloorGuard` at BOTH entry and exit
	// (GNVerbDriver.cpp:465 and :508); the entry call trips and restores the pawn, so
	// the exit call finds it in bounds. One placement therefore means one trip, and
	// this row is what makes that accounting an assertion instead of an assumption.
	const FString& Trip = Driver->GetFloorGuardTripLine();
	AddInfo(Trip);
	TestTrue(TEXT("the trip reports below_by=0.5, so the edge is settled by the guard's "
				  "own arithmetic - Depth is computed, never re-derived from the margin"),
		Trip.Contains(TEXT("below_by=0.5")));

	// ---- AND THE FAR OUTSIDE, so the near edge is not the only one proven. -------
	PlaceAtZ(FloorZ - (Margin * 2.0f));
	Driver->AdvanceScriptTo(0.6f, Pawn);
	TestEqual(TEXT("twice the margin below the datum trips again - a second, unambiguous "
				   "out-of-bounds placement, which also proves a trip does not latch the "
				   "counter"),
		Driver->GetFloorGuardTripCount(), 2);

	// ---- AND THE SUPPRESSION CONSEQUENCE, because a guard that fires and lets the
	//      night carry on unshaped is the same failure as one that never fires. -----
	TestTrue(TEXT("and movement is suppressed after a trip, because a night's movement, "
				  "chase and perception evidence is void once the pawn has left the world"),
		Driver->IsMovementSuppressed());

	// ---- AND THE RECEIPT. --------------------------------------------------------
	//
	// The FINISHED line is what `_staging/run_level_pie.ps1` polls, so a trip that
	// fired but did not reach the line would be a silent failure of the whole
	// contract. It is asserted here because this is the one test that trips the guard
	// twice, so it is the only place a doubled counter can be caught on the line.
	TestTrue(TEXT("and the polled FINISHED line carries both trips, so a harness reading "
				  "that line cannot be handed a clean night"),
		Driver->GetFinishedLogLine().Contains(TEXT("floor_guard_trips=2")));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS