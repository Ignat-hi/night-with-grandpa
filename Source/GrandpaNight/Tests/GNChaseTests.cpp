// Night with Grandpa — automation tests for the GDD §12 chase beats.
//
// THIS FILE WAS REWRITTEN FROM SCRATCH, AND THAT IS A FACT ABOUT ITS HISTORY
// ----------------------------------------------------------------------
// The previous copy of this file was destroyed by a scripted-edit accident:
// every SPACE character in it was replaced with 'C', which turned 6053 tokens
// into noise. There is no git history, no backup and no shadow copy, so it was
// reconstructed from the three things that survived —
//
//   * the mangled-but-readable header comment, which still named its own
//     contracts and cited the engine line numbers for the automation macro;
//   * the real code it was written against (GNThreat.h, GNCharacter.h,
//     GrandpaNightGameMode.h/.cpp), which is the authority and was untouched;
//   * GDD.md:166-170, which is the design being policed.
//
// Every engine claim below was re-checked against the INSTALLED 5.9 source
// under E:\fortnite\UE_5.9 rather than carried over from the mangled copy, and
// the citation is at the call site. (RV20-F5: this block used to name a 5.8.3
// tree at C:\Users\Ignat\UE5.8\UE_5.8, which is not the engine this project
// builds — NightWithGrandpa.uproject says "EngineAssociation": "5.9".)
//
// TWO PLACES WHERE THE RECONSTRUCTION IS DELIBERATELY NOT FAITHFUL:
//
//   * The old copy asserted that CHASE_1's escape gate is reachable by
//     "2 x pool-seconds of sprint plus the remainder at walk speed", which
//     works out to claiming 12 seconds of sprint out of a 6-second pool. The
//     shipped numbers do not support that reading. The correct arithmetic is in
//     FGNDrainPlanArithmeticTest and it is a much tighter result than the
//     original wanted: the beat is winnable with 80 cm of slack and no more.
//     That is a real design finding, reported rather than tested around.
//   * The old copy called Character->Tick() directly. AGNCharacter::Tick is a
//     protected override (GNCharacter.h, protected section) and that would not
//     compile. Every manual step goes through
//     FGNCharacterTestAccessor::Tick instead.
//
// WHAT THIS FILE COVERS
// ---------------------
// Nine contracts, in the order they matter. The first four are WORLD-FREE:
// they read the class defaults of AGNCharacter, AGNThreat and
// AGrandpaNightGameMode, and therefore can never skip and can never be
// satisfied by a level that overrode the design. The next three need a
// UWorld and skip loudly if one cannot be built. The last two DO have their
// level now - both premises that said otherwise were false - and each states
// its residual differently on purpose, because they are different kinds of
// residual (see 8 and 9 below, and the CHANGELOG note at the foot of this
// header).
//
//   1. The noise ladder separates. Crouch / walk / landing / sprint fall on
//      the correct sides of AGNThreat's two hearing thresholds. This is the
//      test that pins the whole stealth contract, and it is why sprint being
//      unreachable (the bug the chase work fixed) was a gameplay loss and not
//      a cosmetic one: the top rung of the ladder IS the chase.
//   2. The footstep rate limit, split into its two honest halves. The real
//      predicate — the velocity gate, the `>=` boundary and the
//      LastFootstepLocation reset — is driven through AGNCharacter::Tick and
//      observed on the shipped [GNLog] chase-noise line
//      (FootstepRateLimitDrivesTheRealTick, world-requiring). The cadence
//      arithmetic that no single Tick can express is world-free
//      (FootstepCadenceFollowsTheTwoSpeeds). It used to be one world-free test
//      asserting a COPY of the comparison, which could not fail when the
//      product line moved (RV20-F1).
//   3. The chase trigger fires at the right noise level — i.e. only a landing
//      or a sprint escalates Grandpa to Charge, and only a walk escalates him
//      to Stalk. This is (1) restated as the decision the AI actually makes.
//   4. CHASE_1 and CHASE_2 are genuinely different beats: the
//      ExpectedThreatState mapping per GDD.md:168/169, two different success
//      gate SHAPES, two different gaits, and lose gates that are in tension
//      with the escape gates. Asserted against the CDO's table, so a designer
//      retune fails the test instead of silently making the test fictional.
//   5. The numbers hold the arithmetic the design claims: the beat fits inside
//      the night, the two beats cannot overlap, and CHASE_1's escape gate is
//      reachable by exactly one stamina plan and by nothing else.
//   6. Stamina drains and recovers monotonically, never leaves [0, pool], and
//      exhaustion latches. Needs a world.
//   7. Exhaustion blocks sprint until the reserve recovers. Needs a world.
//   8. THE GATES' SHAPES AND VALUES, PLUS AN HONEST RED. The two gates are
//      geometry-relative, so the satisfiability half needs L_ParkNight and
//      L_TowerNight and cannot run headlessly. What CAN - row identity, gate
//      SHAPE, the shipped 6000 / 1960 values, the 2400 regression pinned - is
//      asserted, and the residual is an AddError so the test is RED rather than
//      a Success that measured nothing. It was a `SkipWithReason` until
//      2026-10-04 and it fired.
//   9. A fall ends CHASE_2. The reachable half is now ASSERTED, not skipped:
//      FGNGameModeTestAccessor::SetPlayerCharacter (Tests/GNTestAccessors.h:160)
//      landed after this test was written and the skip was never revisited, so
//      the missing test seam stopped being one. With a live-player NEGATIVE
//      CONTROL, because UpdateChase treats a NULL player as Captured and would
//      otherwise hand the test its answer. The landing arithmetic above
//      FallDeathHeight stays a PIE observation and says so.
//  10. The threat-state mapping is DATA, not forced: StartChaseBeat declares
//      what the beat expects and does not drag the AI into it.
//
// WHAT IS DELIBERATELY NOT ASSERTED HERE
// ---------------------------------------
//   * That a chase OPENS in PIE at game hour 1.0. That needs a level, a night
//     clock and a threat adopted off a placed BP_Threat; it is a PIE
//     observation, not a unit one. The nearest headless proxy — that a row
//     whose trigger hour has been reached opens, and one that has not does
//     not — is asserted in (4) against the CDO table.
//   * The escape and lose geometry resolving a real beat. Needs the actual
//     L_ParkNight / L_TowerNight geometry. The level EXISTS. RV20-F4: the
//     114 544-byte figure this header carried was stale; `L_TowerNight.umap`
//     re-measured 219 867 bytes (AGENTS.md §4, fourth truth pass, 2026-10-05).
//     Treat any `.umap` size as a moving target - re-measure it, never inherit
//     one. So this is NOT blocked on a missing map - and that makes the
//     contract MORE relevant, not less, because the new geometry is what
//     makes it FAIL. AS OF 2026-10-04 the decidable half (row identity, gate
//     SHAPE, the shipped 6000 / 1960 values) is ASSERTED in test 8 and the
//     satisfiability half is an AddError, so test 8 is RED rather than a
//     Success that measured nothing.
//   * That a fall kills the player. Split, because the two halves have
//     different answers and lumping them is what kept this one a skip:
//       - THE LANDING, i.e. AGNCharacter::Landed comparing DropHeight against
//         FallDeathHeight (150 cm, GNCharacter.h:1690) and calling TriggerDeath
//         (GNCharacter.cpp:963-965). STILL unexercised, and genuinely so: it
//         needs a physics scene, a floor and a real fall, because
//         OnMovementModeChanged is what records FallStartZ and a character
//         teleported downward never enters MOVE_Falling. Reported in test 9 as
//         an AddFinding, because test 9 now asserts something that can fail.
//       - THE BEAT HALF, i.e. UpdateChase resolving an open beat as Captured
//         off PlayerCharacter->IsDead() (GrandpaNightGameMode.cpp:2733-2737).
//         NO LONGER unexercised. The blocker this file recorded for it -
//         "needs a wired PlayerCharacter, and BeginPlay latched it to null in
//         this fixture" - was a missing test seam, and the seam landed:
//         FGNGameModeTestAccessor::SetPlayerCharacter, Tests/GNTestAccessors.h:160.
//         It is asserted in test 9 with a live-player negative control, because
//         UpdateChase treats a NULL player as Captured and would otherwise hand
//         the test its answer.
//   * The [GNLog] lines themselves. A log line is not an assertion; it is
//     evidence for a PIE run, and the greps for it are in the summary that
//     accompanied this file.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED 5.9 HEADER
// ---------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4773-4778
//
//     #define IMPLEMENT_SIMPLE_AUTOMATION_TEST( TClass, PrettyName, TFlags ) \
//         IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE(TClass, FAutomationTestBase, \
//             PrettyName, TFlags, __FILE__, __LINE__) \
//         namespace { TClass TClass##AutomationTestInstance( TEXT(#TClass) ); }
//
// The expansion carries two static_asserts, and they are why the flag choice is
// not arbitrary:
//
//   :4601  static_assert(!!((TFlags) & EAutomationTestFlags_ApplicationContextMask),
//              "AutomationTest has no application flag. It shouldn't run.")
//   :4602-4608  static_assert( one of exactly-one-of
//              SmokeFilter | EngineFilter | ProductFilter | PerfFilter |
//              StressFilter | NegativeFilter, from EAutomationTestFlags_FilterMask )
//
// and the masks, quoted from the same file:
//
//   :151  EAutomationTestFlags_ApplicationContextMask = EditorContext |
//              ClientContext | ServerContext | CommandletContext | ProgramContext
//   :156  EAutomationTestFlags_FilterMask = SmokeFilter | EngineFilter |
//              ProductFilter | PerfFilter | StressFilter | NegativeFilter
//
// So: at least one application context, EXACTLY ONE filter. ProductFilter, not
// EngineFilter, because these assert a PROJECT design decision (a 20 s chase, a
// 0.75 loudness threshold) rather than engine behaviour — the same call
// GNNThreatCollisionTests.cpp:162 and GNAudioDirectorTests.cpp:119 make
// (re-pointed 2026-12-06: the old :139-140 / :89-92 pointed at prose, not at the flag).
// EditorContext | CommandletContext because the whole file is headless by
// construction and needs no game window and no LocalPlayer, so ClientContext is
// deliberately absent. It does NOT set NonNullRHI (:106), so it stays runnable
// under a null-RHI commandlet; nothing below touches the RHI.
//
// The assertion helpers used below and their exact signatures, same header:
//   :2742  CORE_API bool TestTrue(const TCHAR* What, bool Value);
//   :2506  CORE_API bool TestFalse(const TCHAR* What, bool Value);
//   :2127  CORE_API bool TestEqual(const TCHAR* What, const float Actual,
//                                  const float Expected,
//                                  float Tolerance = UE_KINDA_SMALL_NUMBER);
//   :2124  CORE_API bool TestEqual(const TCHAR* What, const int32 Actual,
//                                  const int32 Expected);
//   :2386  CORE_API bool TestGreaterThan(const TCHAR* What, const float Actual,
//                                        const float Expected,
//                                        float Tolerance = UE_KINDA_SMALL_NUMBER);
//   :2384  CORE_API bool TestLessThan(const TCHAR* What, const float Actual,
//                                     const float Expected,
//                                     float Tolerance = UE_KINDA_SMALL_NUMBER);
//   :272   CORE_API void AddWarning(const FString& WarningMessage);
//   :2588  inline bool TestNotNull(const TCHAR* What, const ValueType* Pointer)
//
// THREE OF THOSE ARE LOAD-BEARING AND EASY TO GET WRONG:
//
//   * TestEqual HAS NO ENUM OVERLOAD. :2124-2142 lists int32, int64, SIZE_T,
//     float, double, FVector, FTransform, FRotator, FColor, FLinearColor,
//     const TCHAR*, FStringView, FString, FUtf8StringView, FText and FName —
//     and nothing else. So every enum comparison in this file casts BOTH sides
//     to int32 explicitly. Relying on the enum-to-integral conversion to pick
//     an overload works right up until the enum is not uint8-backed.
//   * The float TestGreaterThan / TestLessThan FAIL when the two values are
//     within Tolerance of each other: AutomationTest.cpp tests
//     FMath::IsNearlyEqual FIRST and errors on it. So a strict-boundary claim
//     like "landing is above the charge threshold" has to be stated with real
//     separation, and every one below is.
//   * TestLessThan(What, Actual, Expected) asserts Actual < Expected. Verified
//     in AutomationTest.cpp, not assumed from the name.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:32 already puts the flat
// module root on the include path (PublicIncludePaths.Add("GrandpaNight")),
// which is why this file writes "Character/GNCharacter.h"-style paths relative
// to that root and not "../". Everything included below is in Core, CoreUObject
// or Engine, all of which are already PUBLIC dependencies (Build.cs:14-16).
//
// ⛔ SUPERSEDED (RV20-F5): the block that stood here said "NOT YET EXECUTED.
// This file has been compiled by nothing and run by nothing". That was written
// while the build was off limits and had already stopped being true. Receipt
// from the 2026-11-23 -nullrhi run, _staging\testrun_w300final_nullrhi.log.copy:
//   :4491  Result={Success} Path={NightWithGrandpa.GNChase.Beats.ChaseLureReachesItsOwnGates}
//   :4594  Result={Success} Path={...Beats.ThreatStateMappingIsDeclaredNotForced}
//   :4613  Result={Success} Path={...Noise.ChaseTriggerFiresAtTheRightNoiseLevel}
//   :4619  Result={Success} Path={...Noise.FootstepRateLimitRejectsBurst}
//   :4625  Result={Success} Path={...Noise.NoiseLadderSeparatesGaitThresholds}
//   :4640  Result={Success} Path={...Stamina.DrainsAndRecoversMonotonically}
//   :4662  Result={Success} Path={...Stamina.ExhaustionBlocksSprintUntilReserveReturns}
//   :4684  Result={Success} Path={...Stamina.FallDeathEndsCHASE_2}
// (FootstepRateLimitRejectsBurst is the pre-split name of the cadence test
// below; the paths in this list are the roster of that run, not today's.)
// That receipt also settles the world fixture: the four world-backed paths in
// it ran and succeeded, so FScopedChaseWorld does build a usable world here.
// It is transcribed from the same engine-blessed pattern as
// GNNThreatCollisionTests.cpp's FScopedTestWorld (itself from
// Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93).
// If it ever stops building one, the world-backed tests SKIP with a warning
// naming the reason — a skipped assertion is not a passing one, so the skip is
// itself the signal to investigate rather than a pass.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// "Character/GNCharacter.h" is NOT at the module root: the file lives in
// Source/GrandpaNight/Character/. The include is therefore
// "Character/GNCharacter.h". Getting that wrong is a documented,
// previously-made mistake in this project (PHYSICS_REBUILD.md's refuted list),
// so it is written out rather than left to be corrected later.
#include "Character/GNCharacter.h"
#include "GrandpaNightGameMode.h"
#include "GNThreat.h"

// The friended test-only accessor. FGNCharacterTestAccessor::Tick reaches the
// protected AGNCharacter::Tick override. Making that Tick public is NOT an
// option, and Tests/GNTestAccessors.h says why at length: any gameplay code
// could then step a possessed pawn outside the engine's tick, which is a real
// encapsulation regression rather than a theoretical one.
#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

// The real-Tick footstep test observes the shipped [GNLog] chase-noise line,
// which is the only channel AGNCharacter exposes for a footstep (OnFootstepTaken
// is a BlueprintImplementableEvent and LastFootstepLocation is protected). These
// are the same four headers GNTerminalStateTests uses for its sink.
#include "HAL/CriticalSection.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/ScopeLock.h"

namespace GNChaseTestPrivate
{
	// Quoted in the file header. Exactly one filter (ProductFilter,
	// AutomationTest.h:156), at least one application context (:151).
	static constexpr EAutomationTestFlags GNChaseTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/**
	 * Refuse to run a contract that has no level and no fixture to run it
	 * against, loudly.
	 *
	 * WHY THIS RETURNS TRUE, AND WHY THAT IS STILL NOT A PASS.
	 *
	 * FAutomationTestBase has no "skip" concept. RunTest returning false reads
	 * as a FAILURE; RunTest returning true reads as a PASS. Both lie, because
	 * neither ran an assertion. The third option is to say so, and the only
	 * place a test can say so is the report. So this adds a WARNING — which the
	 * automation report shows next to the test name — and returns true, which
	 * is what the caller returns.
	 *
	 * Returning true keeps the suite green so that a real regression in a real
	 * contract is the only thing that turns the run red, and the warning keeps
	 * "passed" and "was never checked" from looking identical in the log. It is
	 * a compromise, not a claim: the test has NOT passed, it has declared that
	 * it could not run.
	 *
	 * WHY A SILENT GREEN WOULD BE WORSE. A green test on a fabricated fixture is
	 * the most expensive thing this suite can produce. It reads as evidence, it
	 * retires the concern from the task list, and nobody re-opens it — while
	 * the behaviour it claims to police is still unverified and quite possibly
	 * broken. A hole that reports itself is a hole with a ticket on it; a hole
	 * that reports itself as covered is a hole that gets built on. Every skip
	 * below therefore names, in the warning text, exactly what is missing and
	 * what WOULD close it.
	 */
	static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
	{
		Test.AddWarning(FString::Printf(
			TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
		return true;
	}

	/**
	 * ⛔ THE BEAT-TABLE CONTRACT IS A ROUND TRIP, NOT A DESCRIPTION OF A FIXED
	 * BUG. This helper used to be named ExpectBeatTableIsIndexedByOrdinal and its
	 * body was `Test.AddError(BeatTableOffByOneReport(...))` — an UNCONDITIONAL
	 * error, so every test that called it failed no matter what the code did. It
	 * was pinning a real production defect (FindChaseBeatRule indexed the table
	 * by the enum ORDINAL while the None sentinel occupies ordinal 0), that
	 * defect is fixed (GrandpaNightGameMode.cpp:2388 indexes with
	 * `static_cast<int32>(Beat) - 1`, and CheckChaseTriggers maps row N to enum
	 * N+1 at :2467), and the assertion was rewritten rather than deleted.
	 *
	 * WHY IT WAS REWRITTEN RATHER THAN DELETED, because the reasoning generalises.
	 * A test whose failure text describes a bug that no longer exists is worse
	 * than no test at all: it fails on green code, so the next reader concludes
	 * the fix did not land, goes and re-applies it, and re-breaks the thing. It
	 * also cannot be "just deleted to go green", because the contract it was
	 * standing on — row N must name the beat that reads row N — is real, and the
	 * exact class of mistake (a sentinel enumerator in an index-based mapping) is
	 * easy to reintroduce by adding a fourth beat.
	 *
	 * So the claim is now the OBSERVABLE contract, in both directions:
	 *
	 *   1. every row N has an enumerator that names it, and that enumerator
	 *      resolves back to row N — no shifted reads, no nullptr for a row the
	 *      table actually has;
	 *   2. every REAL enumerator resolves to a row, so a level that trims the
	 *      table gets nullptr for the beats it no longer has rather than a
	 *      neighbour's rule;
	 *   3. EGNChaseBeat::None names NO row. It is a sentinel, not a beat, and a
	 *      sentinel that indexes a table is how this whole family of bug starts.
	 *
	 * The round trip is asserted by comparing POINTERS — &ChaseBeatRules[N] — and
	 * not by comparing a field, because a field comparison cannot distinguish
	 * "the right row" from "a row that happens to agree on that one value". That
	 * distinction was the whole content of the old bug: the yard's lookup
	 * returned the tower row, and the tower row is what a lazy test would have
	 * accepted.
	 */
	static void ExpectBeatTableRoundTrips(FAutomationTestBase& Test, const AGrandpaNightGameMode& GameMode)
	{
		// The enumerator window a row can be named by. EGNChaseBeat is
		// None=0, YardSprint=1, TowerClimb=2, so rows map to values 1..2 and
		// CheckChaseTriggers refuses anything outside it (GrandpaNightGameMode.cpp
		// :2468-2477, which marks the row fired and logs "reason=no-enumerator").
		const int32 FirstRealBeat = static_cast<int32>(EGNChaseBeat::YardSprint);
		const int32 LastRealBeat = static_cast<int32>(EGNChaseBeat::TowerClimb);

		// (3) The sentinel, asserted first and separately. If this ever fails, every
		// round-trip failure below is a consequence of it, and reading them in this
		// order saves the next reader from diagnosing them one at a time.
		Test.TestNull(TEXT("EGNChaseBeat::None names no rule row — it is a sentinel, and a sentinel that "
			"indexes the table is how a row can ever be read by the wrong beat"),
			GameMode.FindChaseBeatRule(EGNChaseBeat::None));

		// (1) Row -> enumerator -> the SAME row.
		for (int32 Row = 0; Row < GameMode.ChaseBeatRules.Num(); ++Row)
		{
			const int32 BeatValue = Row + 1;
			if (BeatValue < FirstRealBeat || BeatValue > LastRealBeat)
			{
				// A table longer than the enum. CheckChaseTriggers already refuses
				// such a row and marks it fired (GrandpaNightGameMode.cpp:2468-2477), so
				// there is no beat to round-trip and saying so is the whole claim.
				Test.AddError(*FString::Printf(
					TEXT("row %d of ChaseBeatRules has no enumerator to name it: rows map to enum values %d..%d "
						 "because EGNChaseBeat::None occupies 0, and this table has %d rows. The runtime "
						 "refuses this row and marks it fired (GrandpaNightGameMode.cpp:2468-2477), so the "
						 "beat is silently lost for the whole night. Add the enumerator to EGNChaseBeat, or "
						 "drop the row."),
					Row, FirstRealBeat, LastRealBeat, GameMode.ChaseBeatRules.Num()));
				continue;
			}

			const EGNChaseBeat Beat = static_cast<EGNChaseBeat>(BeatValue);
			const FGNChaseBeatRule* const Resolved = GameMode.FindChaseBeatRule(Beat);

			Test.TestTrue(*FString::Printf(
				TEXT("row %d of ChaseBeatRules round-trips: the beat CheckChaseTriggers opens for it "
					 "(%s) resolves back to THAT row, not to a neighbour"),
				Row, AGrandpaNightGameMode::GNChaseBeatName(Beat)),
				Resolved == &GameMode.ChaseBeatRules[Row]);

			// The beat that resolved must be the one the row is WRITTEN for. Read
			// back off the beat the runtime reported rather than off the row, so a
			// shifted read is reported as the shifted beat it actually is.
			if (Resolved != nullptr)
			{
				Test.TestEqual(*FString::Printf(
						TEXT("and the row it resolves to is the one whose trigger hour and escape gate agree "
						 "with what %s is supposed to be (row 0 is the yard at 1.0h / 6000 cm radial, "
						 "row 1 is the tower at 3.0h / 1960 cm vertical)"),
						AGrandpaNightGameMode::GNChaseBeatName(Beat)),
					Resolved->TriggerGameHour, GameMode.ChaseBeatRules[Row].TriggerGameHour, 0.0f);
			}
		}

		// (2) Enumerator -> row, for every real beat, and the count of rows per beat
		// so a table with a row for nothing is visible.
		Test.TestEqual(TEXT("the beat table has one row per REAL beat (None is not a beat and must not "
			"consume a row, and must not leave one beat without one either)"),
			GameMode.ChaseBeatRules.Num(), LastRealBeat - FirstRealBeat + 1);

		for (int32 BeatValue = FirstRealBeat; BeatValue <= LastRealBeat; ++BeatValue)
		{
			const EGNChaseBeat Beat = static_cast<EGNChaseBeat>(BeatValue);
			Test.TestNotNull(
				*FString::Printf(TEXT("%s resolves to a rule row through the same accessor the runtime "
									  "uses — a null here means the beat can never be opened"),
					AGrandpaNightGameMode::GNChaseBeatName(Beat)),
				GameMode.FindChaseBeatRule(Beat));
		}
	}

	/**
	 * The design constants this suite pins, restated so a failure message can
	 * name what was expected without the reader opening the GDD. They are
	 * ASSERTED against the CDO in NoiseLadderSeparatesGaitThresholds, so they
	 * cannot silently drift: a designer retuning the character makes that test
	 * fail and say so, rather than these numbers quietly becoming fiction.
	 */
	static constexpr float GDDChargeThreshold = 0.75f;  // AGNThreat::ChargeHearingThreshold, GNThreat.h:66
	static constexpr float GDDStalkThreshold = 0.30f;  // AGNThreat::StalkHearingThreshold,  GNThreat.h:50

	/**
	 * The whole noise ladder, computed through the character's OWN accessor.
	 *
	 * GetGaitNoiseLoudness() is the same three lines EmitFootstepNoise runs
	 * (accessor at GNCharacter.cpp:1781-1788, the call it makes at :2249-2250),
	 * so a test through it cannot pass while the
	 * shipped path computes something else. That is the point of routing through
	 * it rather than re-deriving 0.55 * 0.45 here: a test that redoes the
	 * arithmetic tests its own arithmetic.
	 */
	struct FGNNoiseLadder
	{
		float Crouch = 0.0f;
		float Walk = 0.0f;
		float Landing = 0.0f;
		float Sprint = 0.0f;
	};

	static FGNNoiseLadder ReadNoiseLadder(const AGNCharacter* Character)
	{
		FGNNoiseLadder Ladder;
		Ladder.Crouch = Character->GetGaitNoiseLoudness(/*bSprinting=*/false, /*bCrouched=*/true);
		Ladder.Walk = Character->GetGaitNoiseLoudness(/*bSprinting=*/false, /*bCrouched=*/false);
		Ladder.Landing = Character->GetLandingNoiseLoudness();
		Ladder.Sprint = Character->GetGaitNoiseLoudness(/*bSprinting=*/true, /*bCrouched=*/false);
		return Ladder;
	}

	/**
	 * EGNChaseBeat as an int, because TestEqual has no enum overload and this
	 * file compares a beat against a CDO row. One helper rather than a cast at
	 * every call site, because a cast applied to the wrong enum compiles
	 * silently — both are uint8-backed — and then asserts the wrong thing with
	 * no diagnostic.
	 */
	inline int32 ChaseBeatToInt(EGNChaseBeat Beat)
	{
		return static_cast<int32>(Beat);
	}

	/** Same, and a SEPARATE function for the same reason: a ChaseBeatToInt
	 *  applied to an EGNChaseOutcome would compile and then assert the wrong
	 *  thing with no diagnostic at all. */
	inline int32 ChaseOutcomeToInt(EGNChaseOutcome Outcome)
	{
		return static_cast<int32>(Outcome);
	}

	/**
	 * Surface a finding in the automation report WITHOUT looking like a skip.
	 *
	 * FAutomationTestBase::TestTrue's What string is only printed on failure, so
	 * a passing assertion cannot carry a note. AddInfo (AutomationTest.h:1820)
	 * writes the line unconditionally and is reported as information, not as a
	 * warning — which matters, because a warning in this file means "contract
	 * not exercised" (see SkipWithReason) and a reader must be able to tell
	 * those two apart.
	 */
	static void AddFinding(FAutomationTestBase& Test, const FString& Finding)
	{
		Test.AddInfo(FString::Printf(TEXT("FINDING: %s"), *Finding));
	}

	/**
	 * A throwaway UWorld for the three world-backed tests.
	 *
	 * Sequence from Engine/Source/Developer/CQTest/Private/Components/
	 * ActorTestSpawner.cpp:83-90, the engine's own headless pattern:
	 *
	 *   :83  FWorldContext& WorldContext = GEngine->CreateNewWorldContext(EWorldType::Game);
	 *   :84  UWorld* Result = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
	 *   :87  WorldContext.SetCurrentWorld(Result);
	 *   :89  Result->InitializeActorsForPlay(FURL());
	 *
	 * UWorld::CreateWorld is World.cpp:2817, UWorld::InitializeActorsForPlay is
	 * World.h:3959, UWorld::DestroyWorld is World.h:3381.
	 *
	 * Two differences from CQTest, both deliberate and both matching the sibling
	 * fixture in GNNThreatCollisionTests.cpp:
	 *
	 *   * WORLD before CONTEXT. UWorld::CreateWorld is called with
	 *     bInformEngineOfWorld = false, and with that flag it never touches a
	 *     context (World.cpp:2817-2872 contains no CreateNewWorldContext), so
	 *     the only constraint is that the context exists before SetCurrentWorld.
	 *     Creating the world first means a failed create leaves no context for
	 *     this destructor to reach.
	 *   * DestroyWorld(false) rather than CQTest's true — the world-destroy
	 *     callbacks broadcast to editor-side listeners and a unit test has no
	 *     business reaching them.
	 *
	 * Unlike the sibling fixture this one does NOT require a physics scene: the
	 * three tests that use it assert stamina integration, the sprint gate and
	 * the threat's state, none of which simulates anything. So IsUsable() checks
	 * only that a world exists, which keeps them runnable under a null-RHI
	 * commandlet where the collision tests cannot be. That is also exactly why
	 * the fall-death contract has to skip rather than reuse this:
	 * OnMovementModeChanged is what records the fall's reference height, and a
	 * character teleported downward in a test never enters MOVE_Falling, so
	 * FallStartZ is never set and the test would measure nothing.
	 *
	 * InitializeActorsForPlay is NOT optional, but on its own it is NOT
	 * SUFFICIENT, and this comment used to claim the wrong thing: it said
	 * BeginPlay is dispatched by the route-initialisation block that sets
	 * bActorsInitialized. The real gate is
	 *
	 *     Actor.cpp:4546-4547
	 *         bool bRunBeginPlay = !bDeferBeginPlayAndUpdateOverlaps
	 *                              && (BeginPlayCallDepth > 0 || World->HasBegunPlay());
	 *
	 * — World->HasBegunPlay(). InitializeActorsForPlay sets bStartup and
	 * bActorsInitialized (World.cpp:6022-6023) and never sets bBegunPlay, which
	 * belongs to UWorld::BeginPlay, a call a hand-built test world never makes.
	 * So the fixture produced a world whose pawns had components and had been
	 * route-initialized but had NOT begun play — and the stamina pool is a member
	 * filled in BeginPlay (GNCharacter.cpp:447), so every number below was being
	 * measured off zero. That is the whole of the "a fresh character starts with a
	 * full pool ... but it was 0.000000" failure. The fix is the SetBegunPlay
	 * call below; UWorld::SetBegunPlay is public (World.h:1323, with
	 * GetBegunPlay at :1326) and sets exactly the flag Actor.cpp:4546 reads.
	 * UWorld::BeginPlay() is the wrong door — World.h:3967-3972 says it will not
	 * set BegunPlay on a world with no game mode, and a test world has none.
	 */
	struct FScopedChaseWorld
	{
		explicit FScopedChaseWorld(const TCHAR* InDebugName)
			: DebugName(InDebugName)
		{
			if (GEngine == nullptr)
			{
				return;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false, WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());

			// The line that was missing. Without it HasActorBegunPlay() is false and
			// every stamina number in this file is measured off an uninitialised
			// member — silently, with no warning and no assert.
			World->SetBegunPlay(true);
		}

		~FScopedChaseWorld()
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

		FScopedChaseWorld(const FScopedChaseWorld&) = delete;
		FScopedChaseWorld& operator=(const FScopedChaseWorld&) = delete;

		bool IsUsable() const { return World != nullptr; }

		FString UnusableReason() const
		{
			return FString::Printf(
				TEXT("no UWorld could be created for %s (GEngine is null in this process, or UWorld::CreateWorld refused)"),
				DebugName);
		}

		const TCHAR* DebugName;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
	};

	/** AlwaysSpawn, so a test never silently fails to get its pawn because a
	 *  synthesized world has no floor to land on. */
	static FActorSpawnParameters ChaseSpawnParams()
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return Params;
	}

	/**
	 * The [GNLog] capture the real-Tick footstep test reads.
	 *
	 * WHY A LOG SINK AND NOT AN EVENT. AGNCharacter exposes no footstep counter:
	 * `OnFootstepTaken` is a BlueprintImplementableEvent (GNCharacter.h:762) and
	 * `LastFootstepLocation` is protected. The [GNLog] `chase noise` line is the
	 * one shipped observation of a step, so it is what this fixture reads —
	 * under the same admission rule GNTerminalStateTests uses (category OR the
	 * `[GNLog]` marker), because that is the format a PIE run greps.
	 *
	 * ⛔ THE UNBUFFERED OVERRIDE IS NOT OPTIONAL. FOutputDevice::CanBeUsedOn-
	 * MultipleThreads defaults to false, and a buffered device is delivered on
	 * the engine's primary-log thread at a moment the test does not control.
	 * GNTerminalStateTests lost fifteen assertions to exactly that; the full
	 * derivation is on its FGNLogSink override (:400-473). Returning true here
	 * makes the callback synchronous, on the logging thread, in order.
	 */
	struct FGNChaseLogSink : public FOutputDevice
	{
		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
		{
			if (Category == FName(TEXT("LogGNLog")) || FString(V).Contains(TEXT("[GNLog]")))
			{
				FScopeLock Lock(&LinesCS);
				Lines.Add(FString(V));
			}
		}

		virtual bool CanBeUsedOnMultipleThreads() const override
		{
			return true;
		}

		void Reset()
		{
			FScopeLock Lock(&LinesCS);
			Lines.Reset();
		}

		int32 CountContaining(const TCHAR* Needle) const
		{
			FScopeLock Lock(&LinesCS);
			int32 Count = 0;
			for (int32 Index = 0; Index < Lines.Num(); ++Index)
			{
				if (Lines[Index].Contains(Needle))
				{
					++Count;
				}
			}
			return Count;
		}

		mutable FCriticalSection LinesCS;
		TArray<FString> Lines;
	};

	/** Attaches a sink for one test body and detaches it on every exit path. */
	struct FScopedChaseLogSink
	{
		explicit FScopedChaseLogSink(FGNChaseLogSink& InSink)
			: Sink(InSink)
		{
			if (GLog != nullptr)
			{
				GLog->AddOutputDevice(&Sink);
			}
		}

		~FScopedChaseLogSink()
		{
			if (GLog != nullptr)
			{
				GLog->RemoveOutputDevice(&Sink);
			}
		}

		FScopedChaseLogSink(const FScopedChaseLogSink&) = delete;
		FScopedChaseLogSink& operator=(const FScopedChaseLogSink&) = delete;

		FGNChaseLogSink& Sink;
	};
}

// ===========================================================================
// 1. THE NOISE LADDER SEPARATES. World-free, and first because if these
//    tunables ever stop straddling the two thresholds, every later claim about
//    chases and charges is arguing about a fiction.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseNoiseLadderSeparatesTest,
	"NightWithGrandpa.GNChase.Noise.NoiseLadderSeparatesGaitThresholds",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseNoiseLadderSeparatesTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	// Read the DESIGN off the classes, not off this file. AGNThreat's two
	// thresholds are public UPROPERTYs (GNThreat.h:50 and :67); the character's
	// noise values are reached through the BlueprintPure getters added for
	// exactly this purpose (GNCharacter.h, "Noise ladder, read side"). A
	// designer retuning either side breaks these assertions instead of quietly
	// invalidating them.
	const AGNCharacter* Character = GetDefault<AGNCharacter>();
	const AGNThreat* Threat = GetDefault<AGNThreat>();

	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	if (Character == nullptr || Threat == nullptr)
	{
		return false;
	}

	const FGNNoiseLadder Ladder = ReadNoiseLadder(Character);
	const float StalkThreshold = Threat->StalkHearingThreshold;
	const float ChargeThreshold = Threat->ChargeHearingThreshold;

	// The two thresholds themselves, pinned. These are the numbers the whole
	// stealth contract is written in terms of, and GNThreat.h:66 documents
	// ChargeHearingThreshold as the level sprint (1.65) and a landing (0.9) both
	// cross while walk (0.55) does not.
	TestEqual(TEXT("StalkHearingThreshold is the shipped 0.30 (GNThreat.h:50)"),
		StalkThreshold, GDDStalkThreshold);
	TestEqual(TEXT("ChargeHearingThreshold is the shipped 0.75 (GNThreat.h:66)"),
		ChargeThreshold, GDDChargeThreshold);

	// GDD.md:41 «Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство.»,
	// and the 3.0 multiplier that delivers it. Asserted so the ratio cannot be
	// edited into meaning something other than the GDD's two distances.
	TestEqual(TEXT("sprint loudness is exactly 3x walk (GDD.md:41, 120m / 40m)"),
		Character->GetSprintNoiseLoudnessMultiplier(), 3.0f);
	TestEqual(TEXT("crouch multiplier is the shipped 0.45"),
		Character->GetCrouchedNoiseMultiplier(), 0.45f);
	TestEqual(TEXT("the base footstep loudness is the shipped 0.55"),
		Character->GetFootstepNoiseLoudness(), 0.55f);

	// The ordering the whole design rests on, read as FOUR separate boundary
	// tests rather than one chained comparison, so a failure names WHICH rung
	// moved — which is the only useful thing a report can say about it.
	TestLessThan(TEXT("crouch is below StalkHearingThreshold, so it cannot pull him out of Wander"),
		Ladder.Crouch, StalkThreshold);
	TestGreaterThan(TEXT("walk is above StalkHearingThreshold, so it stalks"),
		Ladder.Walk, StalkThreshold);
	TestLessThan(TEXT("walk is below ChargeHearingThreshold, so walking alone can never cause a charge"),
		Ladder.Walk, ChargeThreshold);
	TestGreaterThan(TEXT("a landing is above ChargeHearingThreshold — the Blueprint-free route to Charge"),
		Ladder.Landing, ChargeThreshold);
	TestGreaterThan(TEXT("a sprint is above ChargeHearingThreshold — THE rung this whole pass exists to restore"),
		Ladder.Sprint, ChargeThreshold);

	// Strict ordering, so the ladder cannot be reordered without a failure.
	TestTrue(TEXT("ladder is strictly ordered crouch < walk < landing < sprint"),
		Ladder.Crouch < Ladder.Walk && Ladder.Walk < Ladder.Landing && Ladder.Landing < Ladder.Sprint);

	// The absolute values, pinned. These are the figures the GDD's 40 m / 120 m
	// were derived from, and they are also what the [GNLog] chase noise line
	// prints, so a PIE reader and this test quote the same numbers.
	TestEqual(TEXT("crouch is 0.55 x 0.45 = 0.2475"), Ladder.Crouch, 0.55f * 0.45f);
	TestEqual(TEXT("walk is 0.55"), Ladder.Walk, 0.55f);
	TestEqual(TEXT("landing is 0.9"), Ladder.Landing, 0.9f);
	TestEqual(TEXT("sprint is 0.55 x 3.0 = 1.65"), Ladder.Sprint, 0.55f * 3.0f);

	// The audible radii that fall out of the same numbers. The engine models
	// hearing LINEARLY in loudness and does NOT clamp the loudness to 1:
	// AISense_Hearing.cpp:144-149 reads
	//     const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);
	//     if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness)) continue;
	// so an event is heard out to HearingRange * Loudness and a 1.65 sprint is
	// genuinely 1.65x, not clamped down to the range. Epic documents the same
	// at AISense_Hearing.h:100.
	//
	// ⚠ AT THE SHIPPED HearingRange, NEITHER GDD.md:40 DISTANCE IS MET, AND THE
	// SHORTFALL IS IN THE OPPOSITE DIRECTION TO THE OBVIOUS ONE. GNThreat.h:77-95
	// derives the 40 m / 120 m pair from a range of 7273 — because
	// 4000 / 0.55 = 7273 is the RANGE at which a 0.55 walk reaches 4000 cm, and
	// 7273 x 1.65 = 12000 is the radius a 1.65 sprint then reaches — and then
	// states: "The default is deliberately still 4000. Raising it changes
	// L_ParkNight's feel by +82 % and that is an editor-side, PIE-measured
	// decision — see GAMEPLAY_LOOP.md §3.4, which splits this into a
	// zero-behaviour promotion (this) and a separate per-BP_Threat value change.
	// Do not fold the two."
	//
	// So at the shipped 4000 the radii are 22 m walking and 66 m sprinting —
	// the GDD's 40 m and 120 m are both UNREACHABLE, and the walk is HALF its
	// promised reach rather than double it. These are asserted as the shipped
	// facts, not as the design targets, because the code deliberately ships
	// 4000. The delta is reported through AddFinding rather than asserted,
	// because closing it is a PIE decision and not this suite's to make. The
	// assertion on HearingRange itself is a tripwire on the tripwire: if someone
	// edits the C++ default instead of BP_Threat, the +82 % feel change becomes
	// an unmeasured code change and this fails.
	const float HearingRange = Threat->HearingRange;
	const float WalkRadiusCm = HearingRange * Ladder.Walk;
	const float SprintRadiusCm = HearingRange * Ladder.Sprint;
	TestEqual(TEXT("HearingRange ships at 4000, NOT the 7273 that would hit GDD.md:40's 40 m and 120 m (GNThreat.h:97)"),
		HearingRange, 4000.0f);
	TestEqual(TEXT("so a walk is audible to 4000 x 0.55 = 2200 cm — 22 m, half of GDD.md:40's promised 40 m"),
		WalkRadiusCm, 2200.0f, 1.0f);
	TestEqual(TEXT("and a sprint to 4000 x 1.65 = 6600 cm — 66 m, short of GDD.md:40's promised 120 m"),
		SprintRadiusCm, 6600.0f, 1.0f);
	// RV20-F8: this used to be a strict `SprintRadiusCm > 3.0f * WalkRadiusCm`,
	// which held only by the last float bit (6600.000488 against 6600.0) and
	// would fail on a mathematically equivalent expression with the other
	// rounding. The design property is the RATIO, and it is asserted against the
	// live multiplier with a tolerance four orders of magnitude tighter than any
	// retune and wider than float noise.
	const float SprintMultiplier = Character->GetSprintNoiseLoudnessMultiplier();
	TestEqual(TEXT("the sprint radius is the sprint loudness multiplier times the walk radius, because the engine does not clamp loudness to 1"),
		SprintRadiusCm / WalkRadiusCm, SprintMultiplier, 1.e-4f);
	AddFinding(*this, FString::Printf(
		TEXT("GDD.md:40 promises «Дед слышит на 40 м. Бег (Shift) — на 120 м», and the shipped numbers give "
			"%.0f m walking and %.0f m sprinting. Both are SHORT, and the walk by a factor of %.1f, not a "
			"rounding margin. Hitting the GDD needs HearingRange 7273 (+%d %%): walk 22 m -> 40 m, sprint "
			"66 m -> 120 m. GNThreat.h:92-95 defers that to a per-BP_Threat, PIE-measured change and says "
			"explicitly 'Do not fold the two', so the value is NOT changed here — but every PIE reading of "
			"«he hears me across the park» is currently measuring against 22 m, not 40 m."),
		WalkRadiusCm / 100.0f, SprintRadiusCm / 100.0f, 4000.0f / WalkRadiusCm,
		FMath::RoundToInt((7273.0f / 4000.0f - 1.0f) * 100.0f)));

	// ⛔ NOT ASSERTED HERE, AND IT SHOULD BE. AGNCharacter's dying-bulb loudness
	// (0.35, GNCharacter.h:913-929) is a FOURTH loudness source and the only one
	// deliberately placed between the two thresholds, so that a dying flashlight
	// makes Grandpa COME and never makes him CHARGE. That is a gameplay promise
	// and it is true by exactly one number — but the number is a protected
	// UPROPERTY with no getter, and Tests/GNTestAccessors.h (which I own and
	// must not extend) exposes only Tick, GetPeekMaxDuration and
	// GetListenStaminaDrainRate.
	//
	// The sibling suite has the identical gap and works around it with a
	// literal: GNFearToolsTests.cpp
	// "NightWithGrandpa.GNFearTools.Noise.DyingLightSitsBetweenStalkAndCharge"
	// asserts `0.35f >= Grandpa->StalkHearingThreshold` — a hand-typed 0.35
	// compared against the real threshold, so a designer retuning
	// DyingFlashlightNoiseLoudness in C++ would not be caught by either file.
	// Asserting the literal here too would double the fiction rather than fix
	// it, which is precisely the failure mode this file's header refuses.
	// OPEN ITEM, and it is one line each side: add
	// GetDyingFlashlightNoiseLoudness() to the noise-ladder read side in
	// GNCharacter.h, then read it in BOTH suites instead of typing 0.35 twice.

	return true;
}

// ===========================================================================
// 2. THE FOOTSTEP CADENCE ARITHMETIC. World-free.
//
//    The rate limit is DISTANCE-based, not time-based (GNCharacter.cpp:517-525
//    measures FVector::Dist from LastFootstepLocation against
//    FootstepIntervalDistance), which is what makes the cadence a pure ratio of
//    the two speeds to the interval — so this needs no world and cannot skip.
//
//    ⛔ THE PREDICATE ITSELF IS NOT TESTED HERE, AND THIS BLOCK USED TO PRETEND
//    IT WAS (RV20-F1). It defined `Emits = TravelledCm >= Interval` — a COPY of
//    the product's comparison — and asserted against the copy. Changing `>=` to
//    `>` at GNCharacter.cpp:518, deleting the LastFootstepLocation reset, or
//    moving the velocity gate all left this test green. The real predicate, on
//    the real Tick, is the new test immediately below:
//    NightWithGrandpa.GNChase.Noise.FootstepRateLimitDrivesTheRealTick.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseFootstepCadenceTest,
	"NightWithGrandpa.GNChase.Noise.FootstepCadenceFollowsTheTwoSpeeds",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseFootstepCadenceTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	const AGNCharacter* Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (Character == nullptr)
	{
		return false;
	}

	const float Interval = Character->GetFootstepIntervalDistance();
	const float WalkSpeed = Character->GetWalkSpeed();
	const float SprintSpeed = Character->GetSprintSpeed();

	TestEqual(TEXT("FootstepIntervalDistance is the shipped 120 cm (GNCharacter.h)"), Interval, 120.0f);

	// ⛔ NO TRANSCRIBED PREDICATE HERE. The `Emits` lambda and the burst /
	// 119-120 / huge-frame assertions that used to sit here asserted a copy of
	// GNCharacter.cpp:518 and could not fail when the product line moved
	// (RV20-F1). The real predicate is driven through AGNCharacter::Tick in the
	// test immediately below; this test keeps only the ratio arithmetic that no
	// single Tick can express.
	//
	// The cadence the design depends on. At SprintSpeed 400 with a 120 cm
	// interval a sprinting player emits 3.33 steps/s, and at WalkSpeed 240 the
	// same player emits 2.00 — so sprinting nearly doubles how often he is told
	// where you are, on top of making each step 3x louder. That is the second
	// half of GDD.md:41's «почти самоубийство», and it is not asserted anywhere
	// else in the project.
	const float SprintStepsPerSecond = SprintSpeed / Interval;
	const float WalkStepsPerSecond = WalkSpeed / Interval;
	TestEqual(TEXT("sprinting emits 3.33 steps/s (400/120)"), SprintStepsPerSecond, 400.0f / 120.0f);
	TestEqual(TEXT("walking emits 2.00 steps/s (240/120)"), WalkStepsPerSecond, 240.0f / 120.0f);
	TestGreaterThan(TEXT("sprinting announces the player more often than walking does"),
		SprintStepsPerSecond, WalkStepsPerSecond);

	// And the speeds themselves, because the cadence above is only meaningful if
	// SprintSpeed really is above WalkSpeed — a designer who inverted them would
	// make sprinting both slower and more frequent and the test above would
	// still pass on the ratio.
	TestGreaterThan(TEXT("SprintSpeed is above WalkSpeed"),
		SprintSpeed, WalkSpeed);
	TestEqual(TEXT("SprintSpeed is the shipped 400 cm/s"), SprintSpeed, 400.0f);
	TestEqual(TEXT("WalkSpeed is the shipped 240 cm/s"), WalkSpeed, 240.0f);

	return true;
}

// ===========================================================================
// 2b. THE REAL FOOTSTEP PREDICATE, ON THE REAL Tick. Needs a world.
//
//     RV20-F1: the world-free block above used to assert a transcription of
//     GNCharacter.cpp:517-525. This drives the product line itself: a spawned
//     AGNCharacter is moved between manual Tick calls and the only shipped
//     observation of a step — the [GNLog] `chase noise` line — is counted.
//
//     THE THREE CLAUSES OF THE PRODUCT `if`, each with the drift it catches:
//       * `Move->IsMovingOnGround()` (:515) — asserted directly on the spawned
//         pawn, because a synthesized world has no floor and a mistaken
//         movement mode would make every assertion below vacuous;
//       * `GetVelocity().Size() > 40.0f` (:515) — 500 cm at zero velocity
//         emits nothing, then the same position with velocity emits one;
//       * `DistSinceLastStep >= FootstepIntervalDistance` plus the
//         `LastFootstepLocation` reset (:517-521) — 119 cm from the LAST STEP
//         emits nothing and 120 cm emits one, which also proves the reset:
//         with a stale origin the 119 cm move would itself be over the line.
//
//     WHY THE GAIT CHANGES: the shipped line is gated on a loudness CHANGE
//     (:2264-2265), so two walk steps in a row are deliberately one line. The
//     crouch half changes the loudness (0.55 -> 0.2475) and therefore makes
//     the second and third steps observable without weakening the product
//     gate.
//
//     ⚠ NOT OBSERVABLE THROUGH THIS CHANNEL: that a single huge frame emits
//     ONE step rather than one per interval crossed. The `if` shape guarantees
//     it in the product, but the log gate collapses repeated same-loudness
//     steps into one line, so a test here would measure the gate, not the
//     step. Recorded as a residual instead of asserted.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseFootstepRealTickTest,
	"NightWithGrandpa.GNChase.Noise.FootstepRateLimitDrivesTheRealTick",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseFootstepRealTickTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("footstep_real_tick"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	FGNChaseLogSink Sink;
	FScopedChaseLogSink ScopedSink(Sink);

	AGNCharacter* const Pawn = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNCharacter spawns"), Pawn);
	if (Pawn == nullptr)
	{
		return false;
	}

	Sink.Reset(); // drop the spawn/BeginPlay lines

	UCharacterMovementComponent* const Move = Pawn->GetCharacterMovement();
	TestNotNull(TEXT("the movement component resolves"), Move);
	if (Move == nullptr)
	{
		return false;
	}

	// A SHIPPED player pawn is in MOVE_Walking because it is POSSESSED:
	// possession reaches ACharacter::Restart (Pawn.cpp:535-545) which calls
	// CharacterMovement->SetDefaultMovementMode (Character.cpp:1382, :1395).
	// The spawn-time path needs bRunPhysicsWithNoController (Character.cpp:164-169),
	// which this fixture does not set and the product does not either. So without
	// this line the pawn would sit in MOVE_None, `IsMovingOnGround()` would be
	// false, and every assertion below would be vacuous through the product's
	// own first clause rather than through a defect.
	Move->SetMovementMode(MOVE_Walking);

	// The first clause of the product gate, pinned rather than assumed.
	TestTrue(TEXT("the pawn reports itself moving on the ground, so the footstep block is reachable"),
		Move->IsMovingOnGround());

	const float Interval = Pawn->GetFootstepIntervalDistance();
	TestEqual(TEXT("FootstepIntervalDistance is the shipped 120 cm"), Interval, 120.0f);

	const auto TickAt = [Pawn](const float X)
	{
		Pawn->SetActorLocation(FVector(X, 0.0f, 0.0f), /*bSweep=*/false,
			/*OutSweepHitResult=*/nullptr, ETeleportType::TeleportPhysics);
		FGNCharacterTestAccessor::Tick(*Pawn, 0.1f);
	};

	// --- clause 2: the velocity gate ---
	Move->Velocity = FVector::ZeroVector;
	TickAt(500.0f);
	TestEqual(TEXT("a 500 cm move at zero velocity emits no step"),
		Sink.CountContaining(TEXT("chase noise")), 0);

	Move->Velocity = FVector(400.0f, 0.0f, 0.0f);
	TickAt(500.0f);
	TestEqual(TEXT("the same position with walk velocity emits exactly one step"),
		Sink.CountContaining(TEXT("chase noise")), 1);
	TestEqual(TEXT("at the walk loudness, 0.5500"),
		Sink.CountContaining(TEXT("loudness=0.5500")), 1);
	// The step at 500 also reset LastFootstepLocation to 500; everything below
	// measures from there.

	// --- clause 3: the >= boundary, and the reset, in one pair ---
	// Crouch FIRST so the loudness changes and the emitted line is observable
	// (see the header: the log gate requires a loudness change). CMC::Crouch is
	// the engine implementation ACharacter::Crouch defers to on the movement
	// tick; bWantsToCrouch alone would do nothing here because the CMC never
	// ticks in this fixture.
	Move->Crouch(false);
	TestTrue(TEXT("the pawn is crouched"), Pawn->IsCrouched());

	TickAt(619.0f); // 119 cm from the step at 500
	TestEqual(TEXT("119 cm from the LAST STEP emits nothing"),
		Sink.CountContaining(TEXT("chase noise")), 1);

	TickAt(620.0f); // 120 cm from the step at 500
	TestEqual(TEXT("120 cm from the last step emits one (the comparison is >=, not >)"),
		Sink.CountContaining(TEXT("chase noise")), 2);
	TestEqual(TEXT("and it is the crouch gait at 0.2475"),
		Sink.CountContaining(TEXT("gait=crouch loudness=0.2475")), 1);

	// --- a third step, to prove the reset moves again ---
	// UnCrouch changes the loudness back, so the line is observable; the step
	// is taken at 740 (120 from the crouched step at 620). With a stale
	// LastFootstepLocation the 739 tick would already be over the line.
	Move->UnCrouch(false);
	TestFalse(TEXT("the pawn is standing again"), Pawn->IsCrouched());

	TickAt(739.0f);
	TestEqual(TEXT("119 cm from the second step emits nothing"),
		Sink.CountContaining(TEXT("chase noise")), 2);

	TickAt(740.0f);
	TestEqual(TEXT("120 cm from the second step emits one"),
		Sink.CountContaining(TEXT("chase noise")), 3);

	// --- the line itself carries the format a PIE reader greps ---
	TestEqual(TEXT("every step was written in the shipped [GNLog] chase noise format"),
		Sink.CountContaining(TEXT("[GNLog] chase noise gait=")), 3);

	return true;
}

// ===========================================================================
// 3. THE CHASE TRIGGER SEPARATES ON THE LIVE NUMBERS. World-free.
//
//    ⛔ RV20-F2: this header used to claim that moving the product comparison
//    would fail this test. It would not — the lambdas below RESTATE
//    `LastNoiseLoudness >= threshold` (GNThreat.cpp:1890-1892) instead of
//    reading it, and no rung here sits on a threshold, so even the restatement
//    would give the same answers with `>` instead of `>=`.
//
//    What this test really pins is the DATA: that the shipped gait loudnesses
//    and the shipped thresholds still straddle each other, so a retune cannot
//    silently collapse the ladder or open a charge on a walk. That is worth
//    asserting. The EXECUTION of the gate is covered by the real handler test
//    NightWithGrandpa.GNThreat.Perception.WalkStalksAndSprintCharges
//    (GNThreatPerceptionTests.cpp:294-298), which drives OnPerceptionUpdated
//    through four stimuli and is the test that fails if the comparison moves.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseTriggerNoiseLevelTest,
	"NightWithGrandpa.GNChase.Noise.ChaseTriggerFiresAtTheRightNoiseLevel",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseTriggerNoiseLevelTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	const AGNCharacter* Character = GetDefault<AGNCharacter>();
	const AGNThreat* Threat = GetDefault<AGNThreat>();
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	TestNotNull(TEXT("AGNThreat CDO resolves"), Threat);
	if (Character == nullptr || Threat == nullptr)
	{
		return false;
	}

	// bChargeOnLoudNoise is the level's kill switch for the escalation
	// (GNThreat.h:74-75). The default must be TRUE, because with it false the
	// whole charge-on-a-sprint route is disabled and this suite would be
	// asserting a game nobody is shipping.
	TestTrue(TEXT("bChargeOnLoudNoise ships true, or sprint can never cause a charge"),
		Threat->bChargeOnLoudNoise);

	const FGNNoiseLadder Ladder = ReadNoiseLadder(Character);
	const float StalkThreshold = Threat->StalkHearingThreshold;
	const float ChargeThreshold = Threat->ChargeHearingThreshold;

	// Restated from GNThreat.cpp:1890-1892:
	//     const bool bLoudEnoughToCharge = bChargeOnLoudNoise
	//         && LastNoiseLoudness >= ChargeHearingThreshold;
	//     const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;
	// A restatement, not a read of the product (RV20-F2) - see the header.
	const auto Charges = [ChargeThreshold](const float Loudness) { return Loudness >= ChargeThreshold; };
	const auto Stalks = [StalkThreshold](const float Loudness) { return Loudness >= StalkThreshold; };

	// One line per rung, and the expectation is the WHOLE escalation ladder
	// rather than only the sprint — a suite that asserted just "sprint charges"
	// would still be green if crouch also charged.
	TestFalse(TEXT("crouch 0.2475 does NOT charge"), Charges(Ladder.Crouch));
	TestFalse(TEXT("crouch 0.2475 does NOT stalk either — it is tracked but not acted on"),
		Stalks(Ladder.Crouch));
	TestFalse(TEXT("walk 0.55 does NOT charge — this is why a PIE session that only walks never sees Charge, and that is correct"),
		Charges(Ladder.Walk));
	TestTrue(TEXT("walk 0.55 DOES stalk"), Stalks(Ladder.Walk));
	TestTrue(TEXT("landing 0.9 DOES charge — the Blueprint-free route to Charge"), Charges(Ladder.Landing));
	TestTrue(TEXT("sprint 1.65 DOES charge — the route the GDD's chases are built on"), Charges(Ladder.Sprint));

	// The margins, stated as numbers rather than as booleans, because "just
	// above" is the part a designer is about to break. A walk is 0.2 BELOW the
	// charge threshold: the loudest thing a player can do without opening a
	// chase cannot escalate him, which is what makes the chase GATE load-bearing
	// rather than decorative.
	TestGreaterThan(TEXT("a walk has real headroom below the charge threshold, not a rounding accident"),
		ChargeThreshold - Ladder.Walk, 0.1f);
	TestGreaterThan(TEXT("a sprint clears the charge threshold by more than a factor of two"),
		Ladder.Sprint / ChargeThreshold, 2.0f);
	TestGreaterThan(TEXT("and a landing clears it by a margin too, so the Blueprint-free route is not a knife edge"),
		Ladder.Landing - ChargeThreshold, 0.1f);

	// The escalation is a LADDER, not a single switch, and the middle of it is
	// the interesting half: a landing charges him, which means hopping over a
	// gap is not a free action even though it makes no forward progress. That is
	// GNCharacter.h:1692-1702's stated reason for the 0.9 existing at all.
	TestTrue(TEXT("landing charges while walk only stalks — the escalation has three distinct bands"),
		Stalks(Ladder.Walk) && !Charges(Ladder.Walk) && Charges(Ladder.Landing));

	return true;
}

// ===========================================================================
// 4. THE TWO BEATS ARE GENUINELY DIFFERENT BEATS. World-free, reading the
//    CDO's table — the same rows the runtime walks through FindChaseBeatRule.
//
//    The distinction that matters most is the threat state: CHASE_1 is Charge
//    (GDD.md:168 «Дед в Charge») and CHASE_2 is Stalk (GDD.md:169, he climbs a
//    ladder behind you). If those two ever read the same, the project has one
//    chase with two names and this test says so.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseBeatsAreDistinctTest,
	"NightWithGrandpa.GNChase.Beats.CHASE_1AndCHASE_2AreDistinctBeats",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseBeatsAreDistinctTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	const AGrandpaNightGameMode* GameMode = GetDefault<AGrandpaNightGameMode>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameMode);
	if (GameMode == nullptr)
	{
		return false;
	}

	// GDD §12 names exactly two chases. A third row on the CDO would mean a
	// level or a designer added one, which is legitimate — but it would also
	// mean EGNChaseBeat has no enumerator for it, which CheckChaseTriggers
	// refuses at runtime (GrandpaNightGameMode.cpp:2468-2477). Asserted here so
	// the refusal is a known state rather than a surprise.
	TestEqual(TEXT("the shipped table has exactly the two beats GDD §12 names"),
		GameMode->ChaseBeatRules.Num(), 2);
	TestEqual(TEXT("and EGNChaseBeat has exactly the three enumerators (None + two beats)"),
		ChaseBeatToInt(EGNChaseBeat::TowerClimb) + 1, 3);

	// FindChaseBeatRule is public precisely so this file walks the same accessor
	// the runtime does. That is what stops the test asserting against a fiction:
	// a row that only exists at index 1 is the row StartChaseBeat will read.
	//
	// THE TABLE CONTRACT IS ASSERTED FIRST AND SEPARATELY, as a round trip rather
	// than as a description: every row must be named by a beat that resolves back
	// to that same row, and the None sentinel must name nothing at all. This is
	// stated as a contract rather than as the ordinal-indexing bug it used to pin
	// because that bug is fixed (GrandpaNightGameMode.cpp:2388 indexes with
	// `static_cast<int32>(Beat) - 1`), and a failure message naming a fixed defect
	// sends the next reader to re-apply it. See ExpectBeatTableRoundTrips.
	//
	// The per-beat assertions below are then free to state what the DESIGN wants
	// — CHASE_1 is a 1.0 h Charge with a 6 s pool, CHASE_2 a 3.0 h Stalk — without
	// each of them doubling as an index-integrity check.
	GNChaseTestPrivate::ExpectBeatTableRoundTrips(*this, *GameMode);

	const FGNChaseBeatRule* Yard = GameMode->FindChaseBeatRule(EGNChaseBeat::YardSprint);
	const FGNChaseBeatRule* Tower = GameMode->FindChaseBeatRule(EGNChaseBeat::TowerClimb);
	TestNotNull(TEXT("CHASE_1 has a rule row"), Yard);
	TestNotNull(TEXT("CHASE_2 has a rule row"), Tower);
	if (Yard == nullptr || Tower == nullptr)
	{
		return false;
	}

	// --- Triggers, distinct and in the GDD's order ---
	// CHASE_1 is the Phase 1->2 handoff, CHASE_2 the Phase 3->4 handoff
	// (GDD.md:168-169). Ordered, and neither before the first hour, because a
	// chase that opens at midnight is not a phase handoff.
	TestEqual(TEXT("CHASE_1 fires at the Phase 1->2 handoff, 1.0h"), Yard->TriggerGameHour, 1.0f);
	TestEqual(TEXT("CHASE_2 fires at the Phase 3->4 handoff, 3.0h"), Tower->TriggerGameHour, 3.0f);
	TestGreaterThan(TEXT("CHASE_2 fires after CHASE_1"),
		Tower->TriggerGameHour, Yard->TriggerGameHour);
	TestTrue(TEXT("neither beat fires before the first hour"),
		Yard->TriggerGameHour >= 1.0f && Tower->TriggerGameHour >= 1.0f);

	// --- The threat-state mapping, which is the load-bearing difference ---
	// BOTH sides cast to int32: TestEqual has no enum overload, and the enum's
	// numeric value is not the thing under test anyway — the MAPPING is.
	TestEqual(TEXT("CHASE_1 maps to Charge (GDD.md:168)"),
		static_cast<int32>(Yard->ExpectedThreatState), static_cast<int32>(EGNThreatState::Charge));
	TestEqual(TEXT("CHASE_2 maps to Stalk, not Charge — he climbs a ladder behind you (GDD.md:169)"),
		static_cast<int32>(Tower->ExpectedThreatState), static_cast<int32>(EGNThreatState::Stalk));
	TestTrue(TEXT("the two beats declare DIFFERENT threat states, which is the whole point"),
		Yard->ExpectedThreatState != Tower->ExpectedThreatState);

	// --- Durations ---
	TestEqual(TEXT("CHASE_1 is the GDD's 20 seconds, verbatim (GDD.md:168)"),
		Yard->DurationSeconds, 20.0f);
	TestGreaterThan(TEXT("CHASE_2 outlasts CHASE_1 — its danger is the drop, not the clock"),
		Tower->DurationSeconds, Yard->DurationSeconds);
	TestTrue(TEXT("both beats have a positive duration, or UpdateChase resolves them as Timeout on frame one"),
		Yard->DurationSeconds > 0.0f && Tower->DurationSeconds > 0.0f);

	// --- Stamina profiles, deliberately INVERTED between the two beats ---
	// The yard is flat and open: 2:1 recovery, so a panicked sprint costs more
	// than a clean one. The tower is narrow decking where the player stops
	// constantly: a bigger pool and a faster recovery, because the yard's ratio
	// would lock a climbing player out permanently.
	TestEqual(TEXT("CHASE_1 pool is 6 s"), Yard->StaminaPoolSeconds, 6.0f);
	TestEqual(TEXT("CHASE_1 recovery is 12 s — twice the pool, on open ground"),
		Yard->StaminaRecoverySeconds, 12.0f);
	TestEqual(TEXT("CHASE_2 pool is 8 s — bigger than CHASE_1's, for short bursts on decking"),
		Tower->StaminaPoolSeconds, 8.0f);
	TestEqual(TEXT("CHASE_2 recovery is 10 s — faster than CHASE_1's, because you stop more"),
		Tower->StaminaRecoverySeconds, 10.0f);
	TestGreaterThan(TEXT("CHASE_2's pool is larger than CHASE_1's"),
		Tower->StaminaPoolSeconds, Yard->StaminaPoolSeconds);
	TestLessThan(TEXT("CHASE_2's recovery is faster than CHASE_1's"),
		Tower->StaminaRecoverySeconds, Yard->StaminaRecoverySeconds);

	// The two recovery RATIOS are 2.0 and 1.25, and that difference is the
	// design. TestNotEqual has no float overload, so the comparison goes through
	// FString::Printf — which is one of the real overloads
	// (AutomationTest.h:2145-2148, `bool TestNotEqual(const TCHAR*, const FString&, const FString&)`).
	// Four decimals, so the assertion is about the SHAPE of the ratio and not
	// about float noise in the last bit.
	TestNotEqual(TEXT("the two recovery ratios are not the same number twice"),
		FString::Printf(TEXT("%.4f"), Yard->StaminaRecoverySeconds / Yard->StaminaPoolSeconds),
		FString::Printf(TEXT("%.4f"), Tower->StaminaRecoverySeconds / Tower->StaminaPoolSeconds));

	// --- The success gates are different SHAPES, not just different numbers ---
	// CHASE_2's is vertical (GDD.md:169 «вертикальная погоня по башне») and
	// CHASE_1's is radial («через двор к воротам завода»). UpdateChase tells them
	// apart on EscapeHeightCm being non-zero (GrandpaNightGameMode.cpp:2744-2759),
	// so a row that set both would make the radial branch dead code.
	TestGreaterThan(TEXT("CHASE_1's gate is radial"), Yard->EscapeRadiusCm, 0.0f);
	TestEqual(TEXT("CHASE_1 sets no height, which is what makes it radial"),
		Yard->EscapeHeightCm, 0.0f);
	TestEqual(TEXT("CHASE_1's escape radius is 6000 cm — the yard to the factory gates (GDD.md:168)"),
		Yard->EscapeRadiusCm, 6000.0f);
	TestGreaterThan(TEXT("CHASE_2's gate is a climb"), Tower->EscapeHeightCm, 0.0f);
	TestEqual(TEXT("CHASE_2 sets no radius, which is what makes it vertical"),
		Tower->EscapeRadiusCm, 0.0f);
	TestEqual(TEXT("CHASE_2's escape height is 1960 cm of Z - the authored ladder head"),
		Tower->EscapeHeightCm, 1960.0f);

	// The deck pitch is 420 cm (GNThreat.h:119-120, FlashlightVerticalLethalRange's
	// comment: "the tower's deck pitch is 420 cm").
	//
	// RETUNED 2026-09-29, and the test follows the derivation rather than the old
	// number. The value was 2400 cm. The 28.09 PIE evidence showed it could never
	// be satisfied - escape=0cm/2400cm ending outcome=Timeout - and the retune
	// moved it onto the ladder head the level actually has.
	//
	// An EARLIER finding claimed that comment called 2400 cm "six 420 cm deck
	// pitches" while 6 x 420 = 2520, so the comment was off by one pitch. That
	// is RETRACTED as moot: it described a value the code no longer ships, and
	// the retune rewrote it (the current derivation is at
	// GrandpaNightGameMode.cpp:197-255, the 2400 post-mortem at :228-238).
	//
	// What is asserted here is the bound that actually matters. 1960 cm is
	// 4.67 deck pitches, and the assert below is "at least four whole decks" -
	// a real traversal, and one that would go red if the gate were ever cut
	// below a climb. The 1960 comes from the authored ladder chain's top
	// placement, not from rounding a pitch count, so it is pinned exactly above.
	const float DeckPitch = 420.0f;
	TestGreaterThan(TEXT("CHASE_2's climb is at least four whole 420 cm decks, so it is a real traversal"),
		Tower->EscapeHeightCm, 4.0f * DeckPitch);
	AddFinding(*this, FString::Printf(
		TEXT("CHASE_2's escape height is 1960 cm = %.2f deck pitches, set to the authored ladder head. "
			"It is a vertical gate, so the horizontal term is ignored; the fall (FallDeathHeight 150 cm) is "
			"the other failure and is live the whole way up. CHASE_1 is untouched at 6000 cm radial, so "
			"this retune cannot weaken a beat that already worked."),
		Tower->EscapeHeightCm / DeckPitch));

	// --- The gaits, which is the second way the two beats differ ---
	// CHASE_1 you outrun; CHASE_2 you cannot outrun at all, you only have to
	// not fall. GrandpaNightGameMode.cpp:109-141 argues this at length and it
	// reduces to two numbers: ChargeSpeed against SprintSpeed, and StalkSpeed
	// against ChargeSpeed.
	const AGNCharacter* CharacterCDO = GetDefault<AGNCharacter>();
	const AGNThreat* ThreatCDO = GetDefault<AGNThreat>();
	TestNotNull(TEXT("AGNCharacter CDO resolves for the speed comparison"), CharacterCDO);
	TestNotNull(TEXT("AGNThreat CDO resolves for the speed comparison"), ThreatCDO);
	if (CharacterCDO != nullptr && ThreatCDO != nullptr)
	{
		TestGreaterThan(TEXT("Grandpa outruns a sprinting player, so CHASE_1 is not a footrace (Charge 520 vs Sprint 400)"),
			ThreatCDO->ChargeSpeed, CharacterCDO->GetSprintSpeed());
		TestGreaterThan(TEXT("and a stalk (260) is far slower than a charge (520) — the two beats are different GAITS, not just different numbers"),
			ThreatCDO->ChargeSpeed, ThreatCDO->StalkSpeed);
		TestEqual(TEXT("SprintSpeed is the shipped 400 cm/s"), CharacterCDO->GetSprintSpeed(), 400.0f);
		TestEqual(TEXT("WalkSpeed is the shipped 240 cm/s"), CharacterCDO->GetWalkSpeed(), 240.0f);
	}

	// --- The failure condition, GDD.md:170 ---
	// «Провал погони если Дед потерял (дистанция + время)». Both beats have one,
	// and both have a grace period, because a chase that a single corner can end
	// is not a 20-second beat.
	TestGreaterThan(TEXT("CHASE_1 has a lose distance (GDD.md:170)"), Yard->LoseDistanceCm, 0.0f);
	TestGreaterThan(TEXT("CHASE_1 has a grace period on it"), Yard->LoseGraceSeconds, 0.0f);
	TestGreaterThan(TEXT("CHASE_2 has a lose distance (GDD.md:170)"), Tower->LoseDistanceCm, 0.0f);
	TestGreaterThan(TEXT("CHASE_2 has a grace period on it"), Tower->LoseGraceSeconds, 0.0f);
	TestTrue(TEXT("and the grace is shorter than the beat it guards, or it could not be a guard"),
		Yard->LoseGraceSeconds < Yard->DurationSeconds
		&& Tower->LoseGraceSeconds < Tower->DurationSeconds);

	// The lose distance must be SMALLER than the escape radius on CHASE_1, or
	// the two gates are not in tension and the beat is a straight sprint. This
	// is the single number that makes the GDD's "he lost you" reading a
	// decision rather than a formality: you can reach the gates (6000 cm from
	// the origin) while he is still within 4500 cm of you, and running FURTHER
	// is how you lose him.
	TestLessThan(TEXT("CHASE_1's lose distance is tighter than its escape radius, so the gates are in tension"),
		Yard->LoseDistanceCm, Yard->EscapeRadiusCm);
	TestLessThan(TEXT("CHASE_2's lose distance is tighter than CHASE_1's — vertical contact is easier to break"),
		Tower->LoseDistanceCm, Yard->LoseDistanceCm);
	// And the gate has to be feasible inside the grace: a player who sprints for
	// the whole beat covers SprintSpeed * LoseGraceSeconds, and the gate has to
	// be further than that or losing him would be unavoidable.
	if (CharacterCDO != nullptr)
	{
		TestGreaterThan(TEXT("the lose gate is further than a full grace of sprinting, so it is a mistake and not a certainty"),
			Yard->LoseDistanceCm, CharacterCDO->GetSprintSpeed() * Yard->LoseGraceSeconds);
	}

	// --- A retired beat is a negative trigger hour, not a code change ---
	// CheckChaseTriggers skips and marks fired on `Rule.TriggerGameHour < 0.0f`
	// (GrandpaNightGameMode.cpp:2480-2486). Asserted against the accessor the
	// runtime uses, so the "retire a beat" path stays documented by a test.
	TestTrue(TEXT("a negative trigger hour is how a level retires a beat, and both shipped rows are active"),
		Yard->TriggerGameHour >= 0.0f && Tower->TriggerGameHour >= 0.0f);

	// --- The beat names, because the PIE greps are written against them ---
	// GNChaseBeatName is the stable, hand-rolled table (GrandpaNightGameMode.h
	// :311-315 explains why: UEnum::GetValueAsString resolves StaticEnum<T>(),
	// which does not link in this module). If these strings move, every
	// `grep "[GNLog] chase start beat=..."` in the harness silently stops
	// matching, so they are pinned.
	TestEqual(TEXT("CHASE_1's stable log name is CHASE_1_YardSprint"),
		FString(AGrandpaNightGameMode::GNChaseBeatName(EGNChaseBeat::YardSprint)),
		FString(TEXT("CHASE_1_YardSprint")));
	TestEqual(TEXT("CHASE_2's stable log name is CHASE_2_TowerClimb"),
		FString(AGrandpaNightGameMode::GNChaseBeatName(EGNChaseBeat::TowerClimb)),
		FString(TEXT("CHASE_2_TowerClimb")));
	TestEqual(TEXT("and the empty beat names itself None"),
		FString(AGrandpaNightGameMode::GNChaseBeatName(EGNChaseBeat::None)),
		FString(TEXT("None")));

	return true;
}

// ===========================================================================
// 5. THE NUMBERS HOLD THE ARITHMETIC THE DESIGN CLAIMS.
//
//    Split out of (4) because this is a different KIND of claim. (4) asks
//    "are these two beats different?" and (5) asks "do these numbers mean what
//    the comment above them says they mean?" — the failure mode being a beat
//    that is well-formed and internally distinct but arithmetically impossible.
//
//    The CHASE_1 block below is the load-bearing half, and it is also where the
//    rewritten file corrects the reconstruction: the old copy claimed the yard
//    gate was reachable with "2 x pool-seconds of sprint", i.e. 12 seconds of
//    sprint out of a 6-second pool. The real arithmetic is in the comment and
//    it is much tighter.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseDrainPlanArithmeticTest,
	"NightWithGrandpa.GNChase.Beats.DrainPlanArithmeticIsSelfConsistent",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseDrainPlanArithmeticTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	const AGrandpaNightGameMode* GameMode = GetDefault<AGrandpaNightGameMode>();
	const AGNCharacter* Character = GetDefault<AGNCharacter>();
	TestNotNull(TEXT("AGrandpaNightGameMode CDO resolves"), GameMode);
	TestNotNull(TEXT("AGNCharacter CDO resolves"), Character);
	if (GameMode == nullptr || Character == nullptr)
	{
		return false;
	}

	// The table contract, asserted separately here as well so that this test also
	// names it. The three affected tests calling one shared helper is deliberate:
	// a contract that is only checked in one of them is one rename away from gone.
	// See ExpectBeatTableRoundTrips for why this is a round trip and not a
	// description of the ordinal-indexing bug it replaces.
	GNChaseTestPrivate::ExpectBeatTableRoundTrips(*this, *GameMode);

	const FGNChaseBeatRule* Yard = GameMode->FindChaseBeatRule(EGNChaseBeat::YardSprint);
	const FGNChaseBeatRule* Tower = GameMode->FindChaseBeatRule(EGNChaseBeat::TowerClimb);
	TestNotNull(TEXT("CHASE_1 has a rule row"), Yard);
	TestNotNull(TEXT("CHASE_2 has a rule row"), Tower);
	if (Yard == nullptr || Tower == nullptr)
	{
		return false;
	}

	const float SecondsPerGameHour = GameMode->RealSecondsPerGameHour;
	const float WalkSpeed = Character->GetWalkSpeed();
	const float SprintSpeed = Character->GetSprintSpeed();

	// --- The beat must fit inside the night ---
	// 3.0h + 26 s at 80 s/hour is 3.325h, comfortably inside the 6.0h dawn. If a
	// designer shortens RealSecondsPerGameHour, this fails rather than letting a
	// chase run past the end of the night, which UpdateChase would resolve as a
	// Timeout for reasons that have nothing to do with the player.
	TestGreaterThan(TEXT("the clock rate is positive, or the hours below are meaningless"),
		SecondsPerGameHour, 0.0f);
	TestTrue(TEXT("CHASE_1's whole beat fits before the 6:00 dawn"),
		Yard->TriggerGameHour + Yard->DurationSeconds / SecondsPerGameHour < 6.0f);
	TestTrue(TEXT("CHASE_2's whole beat fits before the 6:00 dawn"),
		Tower->TriggerGameHour + Tower->DurationSeconds / SecondsPerGameHour < 6.0f);

	// --- The two beats must not OVERLAP ---
	// This is not cosmetic. StartChaseBeat REFUSES a second beat while one is
	// active (GrandpaNightGameMode.cpp:2531-2541): a trigger that lands mid-beat
	// is refused rather than replacing the open one, so an overlapping schedule
	// silently loses CHASE_2 for the whole night. CHASE_1 ends at
	// 1.0 + 20/80 = 1.25h and CHASE_2 opens at 3.0h, so there is an hour and
	// three quarters of slack at the shipped 80 s/hour.
	const float YardEndHour = Yard->TriggerGameHour + Yard->DurationSeconds / SecondsPerGameHour;
	TestLessThan(TEXT("CHASE_1 resolves before CHASE_2's trigger hour, so the second beat is never refused as already-active"),
		YardEndHour, Tower->TriggerGameHour);

	// The minimum clock rate at which that still holds, which is the honest form
	// of the guard: 20 s of beat has to fit in the 2 game hours between the two
	// trigger hours, so RealSecondsPerGameHour must exceed 10.0. The shipped 80
	// is eight times that. A designer who compresses the night past 8x will break
	// this and needs to know why.
	const float MinimumRateForNoOverlap =
		Yard->DurationSeconds / (Tower->TriggerGameHour - Yard->TriggerGameHour);
	TestGreaterThan(TEXT("the shipped clock rate leaves the two beats unable to overlap"),
		SecondsPerGameHour, MinimumRateForNoOverlap);
	AddFinding(*this, FString::Printf(
		TEXT("the minimum clock rate for CHASE_1 to resolve before CHASE_2's trigger hour is %.1f s per game "
			"hour; the shipped value is %.1f. A night would have to be compressed %.1fx before StartChaseBeat "
			"started refusing CHASE_2 as already-active (GrandpaNightGameMode.cpp:2531-2541), and that refusal "
			"loses the beat for the whole night without an error."),
		MinimumRateForNoOverlap, SecondsPerGameHour, MinimumRateForNoOverlap / SecondsPerGameHour));

	// --- CHASE_1's escape gate: the whole stamina economy, in four lines ---
	//
	// The gate is EscapeRadiusCm = 6000, measured from where the PLAYER stood
	// when the beat opened (GrandpaNightGameMode.cpp:2550-2558). Over 20 s:
	//
	//   walk only        240 x 20                            = 4800   SHORT
	//   one clean sprint  400 x 6 + 240 x (20 - 6)           = 5760   STILL SHORT
	//   spend, refill, spend
	//                     400 x 6 + 240 x 12 + 400 x 2       = 6080   80 cm of slack
	//
	// The middle line is the one the reconstruction got wrong, and it is the
	// load-bearing one: a player who empties the pool ONCE and does not get it
	// back cannot reach the factory gates inside the beat. Sprint is not merely
	// mandatory, it has to be spent TWICE with a full recovery in between, and
	// the second sprint is 2 s long.
	const float WalkOnlyDistance = WalkSpeed * Yard->DurationSeconds;
	const float OneSprintDistance = SprintSpeed * Yard->StaminaPoolSeconds
		+ WalkSpeed * (Yard->DurationSeconds - Yard->StaminaPoolSeconds);

	TestLessThan(TEXT("CHASE_1's escape gate is out of reach at a walk, so sprint is mandatory"),
		WalkOnlyDistance, Yard->EscapeRadiusCm);
	TestLessThan(TEXT("and ONE clean pool of sprint is still not enough — the gate needs the pool spent twice with a full refill between"),
		OneSprintDistance, Yard->EscapeRadiusCm);

	// The recovery has to refill the pool in exactly the authored 12 s, or the
	// second sprint is not available when the plan needs it. That 12 s is pinned
	// as a NUMBER against CHASE_1's own row above (`StaminaRecoverySeconds ==
	// 12.0f`), not re-derived here. RV20-F7: the assertion that used to stand in
	// this spot was `(Pool / Recovery) * Recovery == Pool`, which holds for any
	// positive pair and could not fail on a retune.

	// The plan's own timeline, which is the tightest thing in this file:
	// pool (6 s) + full recovery (12 s) + the remainder of the beat. The
	// remainder has to be POSITIVE, or there is no second sprint at all and the
	// gate is unreachable.
	const float RemainderAfterSpendAndRefill = Yard->DurationSeconds
		- Yard->StaminaPoolSeconds - Yard->StaminaRecoverySeconds;
	TestGreaterThan(TEXT("the beat is long enough to spend the pool, refill it, and sprint again"),
		RemainderAfterSpendAndRefill, 0.0f);

	// And the distance that plan actually covers. Asserted as "> the gate", with
	// the slack printed, because the slack IS the finding: it is 80 cm on a
	// 6000 cm gate, i.e. 1.3 %. Any retune of the gate, the duration, the pool
	// or either speed that moves it past 6080 makes CHASE_1 unwinnable, and this
	// is the line that says so.
	const float TwoSprintPlanDistance = SprintSpeed * Yard->StaminaPoolSeconds
		+ WalkSpeed * Yard->StaminaRecoverySeconds
		+ SprintSpeed * RemainderAfterSpendAndRefill;
	const float SlackCm = TwoSprintPlanDistance - Yard->EscapeRadiusCm;

	TestGreaterThan(TEXT("CHASE_1's escape gate IS reachable, with a second sprint after a full refill — the chase is winnable"),
		SlackCm, 0.0f);

	// The two retunes that would break it, derived rather than guessed. The plan
	// distance is 400 * (D - 18) + 5280 in D, so the beat has to be at least
	// (6000 - 5280) / 400 + 18 = 19.8 s for the gate to be reachable at all; the
	// shipped 20 s buys the 80 cm above. Anything at or below 19.8 s makes
	// CHASE_1 unwinnable, and no other test in the project would notice.
	const float MinimumDurationForTheGate =
		Yard->StaminaPoolSeconds + Yard->StaminaRecoverySeconds
		+ (Yard->EscapeRadiusCm - SprintSpeed * Yard->StaminaPoolSeconds
			- WalkSpeed * Yard->StaminaRecoverySeconds) / SprintSpeed;
	TestGreaterThan(TEXT("the beat is longer than the minimum duration at which its own gate could ever be reached"),
		Yard->DurationSeconds, MinimumDurationForTheGate);

	AddFinding(*this, FString::Printf(
		TEXT("CHASE_1's only winning stamina plan covers %.0f cm against a %.0f cm gate: %.0f cm of slack, "
			"%.2f %%. Reaching the gates needs one full %.0f s pool spent, a full %.0f s recovery, and a "
			"%.1f s second sprint. Two retunes make CHASE_1 silently UNWINNABLE and nothing else in the project "
			"would notice: shortening DurationSeconds below %.2f s, or narrowing EscapeRadiusCm below %.0f cm. "
			"Widening the gate instead makes the one-sprint plan work at %.0f cm, which removes the beat's whole "
			"decision — the gate and the lose distance are supposed to be in tension (GDD.md:170), and a gate "
			"that one clean sprint clears is not a gate."),
		TwoSprintPlanDistance, Yard->EscapeRadiusCm, SlackCm,
		100.0f * SlackCm / Yard->EscapeRadiusCm,
		Yard->StaminaPoolSeconds, Yard->StaminaRecoverySeconds,
		RemainderAfterSpendAndRefill,
		MinimumDurationForTheGate,
		Yard->EscapeRadiusCm - SlackCm,
		Yard->EscapeRadiusCm - (Yard->EscapeRadiusCm - OneSprintDistance)));

	// The corresponding statement for CHASE_2, which cannot be made: the escape
	// is a HEIGHT and there is no vertical traversal speed anywhere in the
	// module — no climb rate, no ladder speed, no mantle. So the beat's
	// feasibility is not a number this file can compute, and pretending
	// otherwise by inventing a climb speed would be a fabricated fixture. What
	// IS assertable is the shape UpdateChase branches on, and that the gate is a
	// pure Z delta with the horizontal term switched off.
	TestEqual(TEXT("CHASE_2's gate is read as a pure Z delta, with no horizontal term at all"),
		Tower->EscapeRadiusCm, 0.0f);
	AddFinding(*this, FString::Printf(
		TEXT("CHASE_2's %.0f cm climb CANNOT be checked against a traversal time by this file, because the "
			"module has no vertical-speed tunable of any kind - no climb rate, no ladder speed, no mantle "
			"time. The beat's feasibility is therefore UNVERIFIED by construction until someone measures a "
			"climb in PIE on L_TowerNight. See the Geometry test below for what would close it."),
		Tower->EscapeHeightCm));
	// SEPARATE AND WORSE, and visible in the same evidence: in the 28.09 PIE
	// session Grandpa sat at threat=(0,0,96) with contact=2970cm for BOTH
	// beats - CHASE_1 timed out at 20.00s and CHASE_2 at 26.00s, with the
	// threat position and the contact distance byte-identical on the start and
	// end lines. An escaped chase on an unsatisfiable gate is a gate problem. A
	// threat that never left spawn for 26 seconds while the player is 2970 cm
	// away is a MOVEMENT problem, and it is upstream of this gate entirely.
	// That is the honest reading of the two lines, and it is why retuning
	// EscapeHeightCm alone cannot be reported as fixing CHASE_2.

	return true;
}

// ===========================================================================
// 6. STAMINA DRAINS AND RECOVERS MONOTONICALLY AND STAYS IN [0, POOL].
//
//    Needs a world: the pool is a private member initialised in BeginPlay and
//    integrated in Tick, so there is nothing to read off a CDO.
//
//    Asserts the three properties the brief names — monotonic drain, monotonic
//    recovery, never negative — plus the never-above-pool half, which is the
//    one that was already true and would otherwise never be checked.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseStaminaDrainsAndRecoversTest,
	"NightWithGrandpa.GNChase.Stamina.DrainsAndRecoversMonotonically",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseStaminaDrainsAndRecoversTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("stamina"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* Character = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNCharacter spawns"), Character);
	if (Character == nullptr)
	{
		return false;
	}

	// BeginPlay has run (InitializeActorsForPlay in the fixture), so the pool
	// is initialised. Asserted rather than assumed, because every number below
	// is relative to it.
	const float Pool = Character->GetSprintStaminaPoolSeconds();
	TestGreaterThan(TEXT("the pool is positive after BeginPlay"), Pool, 0.0f);
	TestEqual(TEXT("a fresh character starts with a full pool (GNCharacter.cpp:447)"),
		Character->GetSprintStaminaSeconds(), Pool);

	// --- Drain ---
	//
	// The gate is opened through the ONE public entry a caller has, which is
	// the same call StartChaseBeat makes. There is deliberately no test-only
	// hook: exercising the real entry point is the only way this test proves
	// the real entry point works. SetSprintHeld is the Shift handler's own
	// function (GNCharacter.cpp:HandleSprintStart), so this is exactly what
	// holding Shift during a chase does.
	Character->SetChaseGateOpen(true);
	Character->SetSprintHeld(true);

	const float Step = 0.1f;
	const int32 DrainSteps = 40;  // 4.0 s
	float Previous = Character->GetSprintStaminaSeconds();
	bool bMonotonicDrain = true;
	bool bEverNegative = false;

	for (int32 StepIndex = 0; StepIndex < DrainSteps; ++StepIndex)
	{
		// Through the accessor, not Character->Tick: AGNCharacter::Tick is a
		// protected override and making it public would let gameplay code step a
		// pawn outside the engine's tick. See Tests/GNTestAccessors.h.
		FGNCharacterTestAccessor::Tick(*Character, Step);

		const float Current = Character->GetSprintStaminaSeconds();
		if (Current > Previous + KINDA_SMALL_NUMBER)
		{
			bMonotonicDrain = false;
		}
		if (Current < -KINDA_SMALL_NUMBER)
		{
			bEverNegative = true;
		}
		Previous = Current;
	}

	TestTrue(TEXT("stamina drains monotonically while Shift is held in a chase"), bMonotonicDrain);
	TestFalse(TEXT("stamina never goes negative"), bEverNegative);
	TestTrue(TEXT("sprint stayed engaged for the whole 4 s, which is less than the 6 s pool"),
		Character->IsChaseSprintActive());
	TestEqual(TEXT("4.0 s of sprint out of a 6.0 s pool leaves 2.0 s"),
		Character->GetSprintStaminaSeconds(), Pool - 4.0f, 0.001f);

	// The speed really is applied — the point of the whole system. Read off the
	// movement component rather than through a getter, so it is the actual
	// value the CharacterMovementComponent is using and not a cached copy of
	// the intent.
	TestEqual(TEXT("MaxWalkSpeed is the sprint speed while sprinting"),
		Character->GetCharacterMovement()->MaxWalkSpeed, Character->GetSprintSpeed());

	// --- Recovery ---
	Character->SetSprintHeld(false);

	Previous = Character->GetSprintStaminaSeconds();
	bool bMonotonicRecovery = true;
	bool bEverOverPool = false;

	for (int32 StepIndex = 0; StepIndex < 60; ++StepIndex)  // 6.0 s
	{
		FGNCharacterTestAccessor::Tick(*Character, Step);

		const float Current = Character->GetSprintStaminaSeconds();
		if (Current < Previous - KINDA_SMALL_NUMBER)
		{
			bMonotonicRecovery = false;
		}
		if (Current > Pool + KINDA_SMALL_NUMBER)
		{
			bEverOverPool = true;
		}
		Previous = Current;
	}

	TestTrue(TEXT("stamina recovers monotonically once Shift is released"), bMonotonicRecovery);
	TestFalse(TEXT("stamina never exceeds the pool"), bEverOverPool);
	TestEqual(TEXT("MaxWalkSpeed falls back to the walk speed when sprint stops"),
		Character->GetCharacterMovement()->MaxWalkSpeed, Character->GetWalkSpeed());

	// The recovery rate, from the shipped tunables: a 6 s pool over a 12 s
	// recovery is 0.5/s, so 6 s of not-sprinting refills exactly 3.0 s. Asserted
	// rather than left implied, because the 2:1 ratio IS the design ("a panicked
	// sprint costs more than a clean one") and a designer editing the recovery
	// time should see this fail.
	const float ExpectedRecovery = 60 * Step * (Pool / Character->GetSprintStaminaRecoverySeconds());
	TestEqual(TEXT("6.0 s of recovery adds exactly pool/recovery per second"),
		Character->GetSprintStaminaSeconds(), Pool - 4.0f + ExpectedRecovery, 0.001f);

	// The normalized read the HUD actually polls (GNUIStatics.cpp calls this
	// exact function), asserted to stay in its documented 0..1 range. A pool
	// edited to zero hands this a NaN, and a NaN in a widget is invisible.
	const float Normalized = Character->GetStaminaNormalized();
	TestTrue(TEXT("GetStaminaNormalized stays within 0..1"),
		Normalized >= 0.0f && Normalized <= 1.0f);
	TestTrue(TEXT("and is not NaN"), !FMath::IsNaN(Normalized));

	// The listen rate, for completeness of the ONE pool's two claimants: sprint
	// spends 1.0/s and listening 0.35/s out of the same 6 s, so the pool buys
	// 17.1 s of listening against 6 s of sprint. Read through the accessor the
	// test accessors header exposes, so the number is the shipped one.
	TestEqual(TEXT("the shared pool buys 6/0.35 = 17.1 s of listening, more than its 6 s of sprint"),
		Pool / FGNCharacterTestAccessor::GetListenStaminaDrainRate(*Character), 6.0f / 0.35f, 0.05f);

	return true;
}

// ===========================================================================
// 7. EXHAUSTION BLOCKS SPRINT, AND THE BLOCK SURVIVES THE PLAYER STILL
//    HOLDING SHIFT. Needs a world, for the same reason as (6).
//
//    This is the behaviour that did not exist before the chase work. The old
//    gate was `bSprintActive = bWantsSprint && Stamina > 0.0f`, a per-frame
//    comparison with no latch: a player mashing Shift on an empty bar re-entered
//    sprint on whichever frame recovery pushed the pool off zero and dropped out
//    again on the next — flickering between 240 and 400 cm/s, and emitting a
//    1.65-loudness footstep on every one of those frames, which is above the
//    0.75 charge threshold. Too tired to run, and repeatedly telling the whole
//    park you are trying to.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseExhaustionBlocksSprintTest,
	"NightWithGrandpa.GNChase.Stamina.ExhaustionBlocksSprintUntilReserveReturns",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseExhaustionBlocksSprintTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("exhaustion"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* Character = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNCharacter spawns"), Character);
	if (Character == nullptr)
	{
		return false;
	}

	const float Pool = Character->GetSprintStaminaPoolSeconds();
	TestGreaterThan(TEXT("the pool is positive after BeginPlay"), Pool, 0.0f);

	Character->SetChaseGateOpen(true);
	Character->SetSprintHeld(true);

	// Run the pool dry, and watch the tank the whole way.
	//
	// ⛔ THE ZERO CLAMP IS NOW ASSERTED AS A MINIMUM OVER EVERY FRAME OF THE
	// DRAIN, NOT AS A SINGLE POINT AT THE END OF IT. It used to be asserted after
	// 80 fixed ticks, against 0.0 with a 0.001 tolerance, and failed with
	// "expected 0.000000, but it was 0.950000". The comment six lines above it
	// already said the pool is NOT zero at that point — "two seconds of recovery,
	// which at 6/12 = 0.5 per second leaves 1.0 s in the tank" — so the assertion
	// contradicted its own derivation by fourteen lines, and no correct
	// implementation could have satisfied both.
	//
	// A single point would be fragile in the other direction: 60 ticks of 0.1f
	// accumulate to 5.9999968 rather than 6.0, so "exactly 60 ticks" is not
	// reliably "the frame the pool emptied", and the order of the drain and the
	// recovery inside UpdateSprint decides whether the engaging frame reads 0.0 or
	// 0.05. The property being claimed is not "the pool was zero on one
	// particular tick" — it is "the pool never went NEGATIVE, on any tick, while it
	// ran dry", and a running minimum is what states that. It is also a STRONGER
	// claim than the one it replaces: one sample can miss a negative excursion,
	// sixty cannot.
	const float Step = 0.1f;
	float MinimumPoolDuringDrain = TNumericLimits<float>::Max();
	int32 FramesToExhaust = 0;
	while (!Character->IsStaminaExhausted() && FramesToExhaust < 200)
	{
		FGNCharacterTestAccessor::Tick(*Character, Step);
		MinimumPoolDuringDrain = FMath::Min(MinimumPoolDuringDrain, Character->GetSprintStaminaSeconds());
		++FramesToExhaust;
	}

	TestGreaterThan(TEXT("the pool empties in a finite number of frames and the exhaustion latch engages"),
		static_cast<float>(FramesToExhaust), 0.0f);
	TestTrue(TEXT("and it emptied at roughly the authored pool length (6 s of a 6 s pool at 1.0/s per "
		"second), so the loop above is draining the pool and not failing fast"),
		FMath::Abs(static_cast<float>(FramesToExhaust) * Step - Pool) <= 0.5f);
	TestFalse(TEXT("sprint is refused once exhausted"), Character->IsChaseSprintActive());
	// THE CLAMP. Asserted over the whole drain rather than on one frame, because a
	// clamp that allows a negative pool is invisible one frame later: recovery
	// pulls the negative value back up and a single-point check passes on broken
	// code.
	TestTrue(TEXT("the pool reached zero on the way down"),
		MinimumPoolDuringDrain <= 0.001f);
	TestTrue(TEXT("and was never negative on ANY frame of the drain — the guarantee the clamp exists for, "
		"and the one a single end-of-run sample could not have caught"),
		MinimumPoolDuringDrain >= 0.0f);
	TestEqual(TEXT("and MaxWalkSpeed has fallen back to the walk speed, not stayed at the sprint speed"),
		Character->GetCharacterMovement()->MaxWalkSpeed, Character->GetWalkSpeed());

	// Two seconds of recovery, during which the latch holds and the pool refills:
	// at 6/12 = 0.5 per second that is about 1.0 s in the tank, which is
	// deliberately just under the 2.1 s resume line.
	for (int32 StepIndex = 0; StepIndex < 20; ++StepIndex)
	{
		FGNCharacterTestAccessor::Tick(*Character, Step);
	}
	TestTrue(TEXT("two seconds of recovery have put about 1.0 s back in the tank, which is deliberately "
		"below the 2.1 s resume line so the latch test below is a boundary and not a margin"),
		Character->GetSprintStaminaSeconds() > 0.5f && Character->GetSprintStaminaSeconds() < 1.5f);

	// The latch must HOLD while Shift is STILL down. This is the assertion that
	// would have failed against the old `Stamina > 0` gate: recovery runs the
	// whole time, so the pool is climbing, and an unlatched implementation
	// flickers sprint back on the frame the pool leaves zero. Aggregated into a
	// bool rather than asserted 20 times, so a failure is one line naming the
	// condition instead of twenty near-identical ones.
	bool bStayedRefused = true;
	for (int32 StepIndex = 0; StepIndex < 20; ++StepIndex)  // 2.0 s more recovery
	{
		FGNCharacterTestAccessor::Tick(*Character, Step);
		if (Character->IsChaseSprintActive())
		{
			bStayedRefused = false;
		}
	}
	TestTrue(TEXT("sprint stays refused while the latch holds, even with the pool now positive and Shift never released"),
		bStayedRefused);

	// Read the resume line off the class rather than writing 0.35 here, so that
	// tuning SprintResumeStaminaFraction makes this fail instead of making the
	// test quietly assert a number the game no longer uses.
	const float ResumeAt = Pool * Character->GetSprintResumeStaminaFraction();
	TestEqual(TEXT("the resume line is 0.35 of the pool, i.e. 2.1 s of a 6 s pool"),
		ResumeAt, Pool * 0.35f, 0.001f);
	TestTrue(TEXT("after 4.0 s of total recovery the pool is still below the resume line"),
		Character->GetSprintStaminaSeconds() < ResumeAt);
	TestTrue(TEXT("the exhaustion latch is still engaged below the resume line"),
		Character->IsStaminaExhausted());

	// Cross the line. At 0.5/s recovery, 2.1 s of pool needs 4.2 s from empty;
	// from the 2.0 s the loop above left, two more frames are enough.
	int32 FramesToRecover = 0;
	while (Character->IsStaminaExhausted() && FramesToRecover < 40)
	{
		FGNCharacterTestAccessor::Tick(*Character, Step);
		++FramesToRecover;
	}
	TestGreaterThan(TEXT("crossing the resume line does clear the latch, and it takes a finite number of frames"),
		static_cast<float>(FramesToRecover), 0.0f);
	TestFalse(TEXT("the exhaustion latch is cleared"), Character->IsStaminaExhausted());
	TestTrue(TEXT("sprint is available again once the reserve is back, with Shift never released"),
		Character->IsChaseSprintActive());

	// Closing the chase stops sprint immediately: SetChaseGateOpen(false) drops a
	// held Shift AND re-resolves the gait on the same call
	// (AGNCharacter::SetChaseGateOpen, the closing edge — `bSprintHeld = false`
	// followed by an unconditional `ApplySprintGait()`).
	//
	// ⚠ THESE TWO ASSERTIONS FAILED IN THE RUN OF 2026-09-28 AND THE PRODUCTION
	// FIX FOR THEM IS IN THE CURRENT SOURCE, so they are expected to pass on the
	// next build rather than to stay red. They read
	//
	//     "closing the chase stops sprint immediately"      expected false, was true
	//     "and the speed falls back to the walk speed"       expected 240, was 400
	//
	// which is the exact signature of a gait that is only re-resolved on the next
	// Tick: `bSprintActive` stayed true and `MaxWalkSpeed` stayed at SprintSpeed
	// for the frame the gate closed on. The fix is the unconditional
	// `ApplySprintGait()` in the closing edge, and it is asserted HERE rather than
	// relaxed, because "a state that is only corrected on the following tick is a
	// state that is briefly a lie" is the property worth pinning. Left red on
	// purpose if it is still red after a build: that would mean the re-resolve is
	// not actually reached.
	Character->SetChaseGateOpen(false);
	TestFalse(TEXT("closing the chase stops sprint immediately"), Character->IsChaseSprintActive());
	TestEqual(TEXT("and the speed falls back to the walk speed"),
		Character->GetCharacterMovement()->MaxWalkSpeed, Character->GetWalkSpeed());

	// But closing the chase must NOT clear the exhaustion latch — and to test
	// that, there has to BE a latch to survive. The one above was legitimately
	// cleared when the reserve came back, so the pool is emptied a second time
	// first. Sprint re-engaged at the end of the previous block, so this takes
	// about two seconds of ticks.
	Character->SetChaseGateOpen(true);
	Character->SetSprintHeld(true);
	int32 FramesToReExhaust = 0;
	while (!Character->IsStaminaExhausted() && FramesToReExhaust < 200)
	{
		FGNCharacterTestAccessor::Tick(*Character, Step);
		++FramesToReExhaust;
	}
	TestTrue(TEXT("the pool empties a second time and the latch engages again"),
		Character->IsStaminaExhausted());
	TestGreaterThan(TEXT("and it took a finite number of frames rather than never engaging"),
		static_cast<float>(FramesToReExhaust), 0.0f);

	Character->SetChaseGateOpen(false);
	TestTrue(TEXT("closing the chase does NOT clear the exhaustion latch — a player who emptied the bar in "
		"CHASE_1 is still out of breath when the beat ends, and a chase that restored full stamina on its way "
		"out would make the pool free"),
		Character->IsStaminaExhausted());

	// RefillSprintStamina is the one deliberate escape hatch, and StartChaseBeat
	// is its only caller (GrandpaNightGameMode.cpp:2568). That it is a separate,
	// explicitly-called function is what makes the latch above a real latch.
	Character->RefillSprintStamina();
	TestFalse(TEXT("RefillSprintStamina does clear the latch, and it is the only thing that does"),
		Character->IsStaminaExhausted());
	TestEqual(TEXT("and it refills the pool exactly"),
		Character->GetSprintStaminaSeconds(), Pool, 0.001f);

	return true;
}

// ===========================================================================
// 8. THE GATES' SHAPES AND VALUES, PLUS AN HONEST RED. The escape/lose gates
//    are geometry-relative and neither level has proven its gate in PIE, so
//    what is decidable headlessly is asserted and the rest FAILS.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseEscapeGateNeedsALevelTest,
	"NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseEscapeGateNeedsALevelTest::RunTest(const FString& Parameters)
{
	// ⛔ THIS USED TO BE `SkipWithReason` - AddWarning + `return true`, with zero
	// assertions - and it FIRED, so it contributed a Success to the suite's green
	// count while measuring nothing. It is now a Fail on purpose, with real
	// assertions above the failure. See the block at the bottom for why, and see
	// the note there about SkipWithReason being lexically inside a helper, which
	// is why a body-level sweep cannot find these.
	//
	// These two gates are the only part of the chase that is not testable from
	// a CDO:
	//
	//   * CHASE_1's escape is 6000 cm from the beat origin, and the origin is
	//     the PLAYER's position at the moment the beat opens
	//     (GrandpaNightGameMode.cpp, ChaseOrigin = PlayerCharacter ?
	//     PlayerCharacter->GetActorLocation() : FVector::ZeroVector). Whether
	//     6000 cm from wherever the player happens to stand in L_ParkNight is
	//     actually the factory gates is a question about L_ParkNight, and
	//     answering it with a bare UWorld would answer a different question.
	//   * CHASE_2's escape is 1960 cm of Z, measured from the player's own Z at
	//     the moment the beat opens, same as CHASE_1's radius. Whether 1960 cm
	//     of climb exists inside L_TowerNight is a question about the TOWER, and
	//     answering it with a bare UWorld would answer a different question.
	//
	// THE PREMISE THIS TEST USED TO REST ON WAS FALSE, and it is struck here
	// rather than quietly dropped. It said L_TowerNight "DOES NOT EXIST
	// (AGENTS.md 3.1 - 2 of 4 maps)". Measured 2026-09-29: four .umap exist,
	// not two. So the map was never the blocker, and this contract is not
	// retired - it is LIVE.
	//
	// IT ALSO USED TO FIND A REAL DEFECT, and that finding is now RESOLVED. It
	// read the tower's climbable span off the shell alone:
	//
	//   SM_Tower_ShaftShell, actor scale 1.0, world bounds
	//     min (-520, -520,  270)   max ( 520,  520, 1712)   size (1040, 1040, 1442)
	//
	// (from _staging\geo\gen_level_shells_report.json, meshes[0].bounds_world).
	// With SM_Tower_Ground's top face at z = -22, a player climbing from the
	// ground slab to the very crown of that shell has gained
	//
	//     1712 - (-22) = 1734 cm
	//
	// against a 2400 cm gate - 666 cm short, so CHASE_2 could only ever end
	// Timeout, Captured or Lost in that level. That was a genuine design defect.
	//
	// THE ARITHMETIC WAS WRONG ABOUT WHAT THE SHELL IS, and fixing the number
	// without fixing that is how the defect would have survived. The shell tops
	// at 1712 because it is the ENCLOSURE, authored to close the void - it is
	// not the summit, and climbing its crown was never the intended route. The
	// summit geometry is the ladder chain and the roof deck: SM_TowerLadder
	// placements end with a head at z = 1960, and SM_TowerRoofDeck crowns at
	// 2170. So the authored climb is 1960 cm from the ground, and the real gap
	// against the old gate was 440 cm, not 666 cm.
	//
	// EscapeHeightCm is therefore now 1960 (GrandpaNightGameMode.cpp:213),
	// set to the authored ladder head rather than to a pitch count. The gate is
	// satisfiable in that level, with 210 cm of margin over the ladder head
	// against the roof deck. That is the fix, and it is why this test no longer
	// reports a defect: there is no defect left to report here.
	//
	// WHAT IS STILL UNPROVEN IS NARROWER AND STATED PLAINLY: no PIE run has
	// opened CHASE_2, climbed the ladder, and reached `chase end ... outcome=
	// Escape`. The 28.09 session is reported elsewhere as ending that beat on
	// Timeout, which is consistent with the old unsatisfiable gate and does not
	// tell us about the new one. Chasing that log line is not done here: the
	// 2026-09-29 citation sweep found that 110 of 223 explicit log citations in
	// this repo point past EOF and 16 resolve to the WRONG CONTENT, so a line
	// number inherited from an earlier brief is not evidence. The check must
	// re-verify the full filename and the exact text in the current session
	// before it is quoted.
	//
	// The escape= and lose= fields on the chase start line already print both
	// gate values, so a designer can compare them against the level in the
	// editor and retune the row with no recompile.
	//
	// Asserting this against an invented origin would be the worst outcome: a
	// green test on fabricated geometry is worse than no test, because it looks
	// like evidence. That reasoning is KEPT and it is why there is no world-free
	// "does the gate fire" assertion below.
	//
	// =======================================================================
	// ⛔⛔ WHY THIS TEST IS RED INSTEAD OF GREEN. The brief for this change was
	// explicit: "a skip that reports Success is worse than a failure", so a
	// contract that cannot be exercised must say so by FAILING.
	//
	// AddError, not TestTrue(false) and not SkipWithReason. AddError records the
	// failure on the test's own result whatever RunTest returns, which is what
	// makes the assertions ABOVE still run and still be reported - a test that
	// returns early red tells you one thing, and this one can tell you four
	// things plus the residual.
	//
	// CONSEQUENCE TO EXPECT, stated before anyone reads a count: this test was a
	// Success and becomes a Fail. The suite's green number drops by one and its
	// red number rises by one. That is the intended result, not a regression. The
	// project's own precedent is GNCutsceneEndpointTests.cpp:347-372, which
	// retired the opposite reasoning - "a suite that is red for content nobody has
	// authored yet stops being read" - as "self-defeating rather than prudent",
	// for exactly this reason: the three cutscenes shipped with cut_tracks=0 and
	// the green sheet is what stopped anyone reading the deficit printed above it.
	// =======================================================================
	using namespace GNChaseTestPrivate;

	// ---- WHAT IS DECIDABLE HEADLESSLY, AND ASSERTED ---------------------------
	// World-free, no invented origin: the two rows are the RIGHT rows, and each
	// carries the gate SHAPE UpdateChase branches on. Read through
	// FindChaseBeatRule so the runtime's own accessor is what is under test.
	//
	// The shape matters as much as the value. GrandpaNightGameMode.cpp:1644 reads
	// `if (Rule->EscapeHeightCm > 0.0f)` and takes the VERTICAL gate, and only its
	// else-branch reads EscapeRadiusCm. So a row with both fields at 0 is a beat
	// whose escape gate does not exist, and a row with both non-zero silently
	// ignores its radius. Neither is a number a value assertion alone would catch.
	{
		const AGrandpaNightGameMode* const Defaults = GetDefault<AGrandpaNightGameMode>();
		TestNotNull(TEXT("the AGrandpaNightGameMode CDO resolves"), Defaults);
		if (Defaults == nullptr)
		{
			return false;
		}
		ExpectBeatTableRoundTrips(*this, *Defaults);

		const FGNChaseBeatRule* const Yard =
			Defaults->FindChaseBeatRule(EGNChaseBeat::YardSprint);
		const FGNChaseBeatRule* const Tower =
			Defaults->FindChaseBeatRule(EGNChaseBeat::TowerClimb);
		if (!TestNotNull(TEXT("CHASE_1 has a rule row on the CDO"), Yard)
			|| !TestNotNull(TEXT("CHASE_2 has a rule row on the CDO"), Tower))
		{
			return false;
		}

		// Row identity before values. FindChaseBeatRule once returned the TOWER row
		// for a CHASE_1 query, and every field assertion then reported a symptom of
		// a cause: "CHASE_1 DECLARES Charge ... expected 2, was 1 (Stalk)", "the
		// beat's escape gate is the 6000 cm radius ... expected 6000, was 0". Each
		// is a correct claim about a row that was not the row meant. The unique
		// trigger hour is the cheapest way to say "you are reading the wrong row".
		TestEqual(TEXT("the row returned for CHASE_1 is the yard row - its 1.0 h trigger is "
			"unique to it and cannot be confused with a stale value"),
			Yard->TriggerGameHour, 1.0f);
		TestEqual(TEXT("and the row returned for CHASE_2 is the tower row"),
			Tower->TriggerGameHour, 3.0f);

		// THE SHAPES.
		TestTrue(TEXT("CHASE_1 is RADIAL: a zero EscapeHeightCm is what tells UpdateChase "
			"to take the horizontal branch at GrandpaNightGameMode.cpp:1652"),
			Yard->EscapeHeightCm <= 0.0f);
		TestTrue(TEXT("CHASE_2 is VERTICAL: a non-zero EscapeHeightCm makes UpdateChase "
			"ignore the radius entirely (:1644-1651)"),
			Tower->EscapeHeightCm > 0.0f);
		TestFalse(TEXT("and CHASE_1 carries no vertical gate at all, because a non-zero "
			"EscapeHeightCm would make UpdateChase ignore its radius entirely"),
			Yard->EscapeHeightCm > 0.0f);
		TestFalse(TEXT("and CHASE_2 carries no radial gate, for the mirror reason"),
			Tower->EscapeRadiusCm > 0.0f);

		// THE VALUES, at the figures the constructor wrote, with the derivations
		// quoted from the product source rather than from this file.
		//
		// ⛔ EscapeHeightCm = 1960 IS THE ROW THAT WAS ONCE WRONG, so this is the one
		// assertion here with a documented history behind it. It was 2400; 2400 was
		// unsatisfiable because it was read off SM_Tower_ShaftShell's 1712 cm crown,
		// which is the shaft ENCLOSURE and not the summit
		// (GrandpaNightGameMode.cpp:196-209). The real climb is the ladder chain to
		// z=1960 with SM_TowerRoofDeck at 2170, so the shortfall was 440 cm and the
		// gate is now the conservative ladder head. Pinning 1960 means that mistake,
		// made once and written down, cannot be made again silently.
		TestEqual(TEXT("CHASE_2's escape gate is 1960 cm, the authored ladder head on "
			"L_TowerNight - it was 2400, which no level geometry can satisfy "
			"(GrandpaNightGameMode.cpp:196-226)"),
			Tower->EscapeHeightCm, 1960.0f, 0.001f);
		TestEqual(TEXT("CHASE_1's escape gate is the 6000 cm yard radius (GDD.md:168)"),
			Yard->EscapeRadiusCm, 6000.0f, 0.001f);

		// The tension the header argues is the beat, so it is asserted rather than
		// described: running for the gates must not mean breaking contact.
		TestTrue(TEXT("and the two lose gates sit inside their escape gates in DISTANCE "
			"terms, which is the decision the beat is made of"),
			Yard->LoseDistanceCm < Yard->EscapeRadiusCm);
		TestGreaterThan(TEXT("CHASE_2's lose gate is positive, so 'lost him' is reachable"),
			Tower->LoseDistanceCm, 0.0f);
	}

	// ---- WHAT IS NOT DECIDABLE, AND WHY -----------------------------------------
	// The residual, stated as a FAILURE with everything a reader needs to close it.
	AddError(TEXT("CONTRACT NOT EXERCISED - this test is RED on purpose, and the residual is "
		"LEVEL GEOMETRY, not a missing seam. Decided above, world-free: both rows are the "
		"right rows, each carries the gate SHAPE UpdateChase branches on "
		"(GrandpaNightGameMode.cpp:1644), and the values are the shipped 6000 cm yard "
		"radius and 1960 cm tower climb with the 2400 regression pinned. NOT decided: "
		"that those gates are SATISFIABLE IN THEIR OWN LEVELS. Both are measured from the "
		"player's live position at the moment the beat opens (ChaseOrigin = "
		"PlayerCharacter->GetActorLocation(), GrandpaNightGameMode.cpp:1502), so answering "
		"them needs L_ParkNight's real layout - is 6000 cm from the authored PlayerStart "
		"actually the factory gates - and L_TowerNight's real climb. This file's fixture "
		"(FScopedChaseWorld) synthesizes an empty world, and asserting against an invented "
		"origin would be the exact green-on-fabricated-geometry failure its own header "
		"refuses. MINIMAL SEAM THAT WOULD CLOSE IT: a map-backed world fixture that "
		"loads L_ParkNight and L_TowerNight and reads actor bounds. It is deliberately NOT "
		"built here - AGENTS.md 3 trap 7 records that swapping worlds inside a test cost a "
		"run (EditorServer.cpp:1951, 'World Memory Leaks: 1 leaks objects and packages'), "
		"and it must load ONCE per map, not per query. UNTIL THEN the proof is a PIE run: "
		"open CHASE_2 in L_TowerNight, climb the ladder, and read '[GNLog] chase end "
		"beat=CHASE_2 outcome=Escape'. Do NOT quote a line number for that log - the "
		"2026-09-29 citation sweep found most inherited log line numbers in this repo "
		"point past EOF, and NightWithGrandpa_2.log has since rotated and holds no [GNLog] "
		"chase line at all. NOTE FOR ANY FUTURE SWEEP: this file's SkipWithReason is "
		"lexically inside a helper (GNChaseTestPrivate::SkipWithReason, :273-278 - "
		"AddWarning then `return true`), so a body-level grep for AddInfo / AddWarning / "
		"SkipWithReason returns ZERO across the "
		"whole suite. The helper has to be resolved by hand. That is why this one was "
		"missed for a week."));
	return true;
}

// ===========================================================================
// 9. A FALL ENDS CHASE_2. The reachable half is now EXERCISED; the physics
//    half is still a PIE observation and is named as such.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseFallDeathNeedsPhysicsTest,
	"NightWithGrandpa.GNChase.Stamina.FallDeathEndsCHASE_2",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseFallDeathNeedsPhysicsTest::RunTest(const FString& Parameters)
{
	// ⛔⛔ THE SEAM THIS TEST ASKED FOR EXISTS. It was added after this body was
	// written, and the skip below was never revisited. Quoted, because the whole
	// verdict turns on it:
	//
	//     // Tests/GNTestAccessors.h:160-163
	//     static void SetPlayerCharacter(AGrandpaNightGameMode& GameMode, AGNCharacter* const InPlayer)
	//     {
	//         GameMode.PlayerCharacter = InPlayer;
	//     }
	//
	// Its own docstring says it writes "the same member BeginPlay writes, so the
	// state under test is the shipping state and not a parallel one", and it names
	// the exact failure it was added for: on a synthesized UWorld the
	// GetPlayerCharacter latch "came back null, so every contract downstream of it
	// skipped". That is the blocker this test listed at :1868 ("Closing it needs one
	// test-only setter in a header this lane does not own"). It is no longer a
	// blocker, so half (b) below is asserted instead of skipped.
	//
	// GDD.md:169 «падение = смерть» is CHASE_2's other failure mode, alongside
	// losing him, and it is ALREADY implemented: AGNCharacter::Landed compares
	// the drop against FallDeathHeight (150 cm) and calls TriggerDeath
	// (Landed at GNCharacter.cpp:955, threshold at :963, death at :965 -
	// re-derived 2026-12-06; the :738/:746/:748 this comment used to cite had
	// drifted, and FallDeathHeight = 150.0f is at GNCharacter.h:1690, not
	// :1092), and
	// UpdateChase then resolves the beat as Captured off PlayerCharacter->IsDead()
	// (GrandpaNightGameMode.cpp:2733-2737 - also re-derived; this comment used to
	// say :1180-1183).
	//
	// TWO CLAIMS HERE WERE FALSE OR MISDIRECTED. Both are struck, and what
	// replaces them is the actual blocker - which is worse for this test than
	// either of the things it was standing on.
	//
	// (1) "PIE it, on L_TowerNight, which does not exist yet." FALSE. It exists:
	//     Content\GrandpaNight\Maps\L_TowerNight.umap, re-measured 219 867 B
	//     (AGENTS.md §4, fourth truth pass; the 114 544 B here was stale - and a
	//     .umap size is a moving target, so re-measure before quoting it).
	//     The level was never the blocker for this contract.
	//
	// (2) "untouched by this work" - TRUE, and it was never the reason. Re-checked
	//     this session rather than inherited: this session's GrandpaNightGameMode
	//     addition is ProjectAdoptedThreatOntoNavMesh (declared .h:788, defined
	//     .cpp:1284, called from threat adoption at :994/:1603), a separate
	//     function reached from threat adoption that touches nothing in
	//     UpdateChase, TriggerDeath or the fall arithmetic; and GNThreat.cpp's
	//     addition is move-request observability (GNPathRequestResultName :67,
	//     GNLogNavRequest :278, reported at :564/:586 from the four MoveToLocation
	//     calls at :2039/:2059/:2080/:2121). Neither reaches the fall path, and
	//     GNCharacter.h - where FallDeathHeight = 150.0f (:1325) lives - was last
	//     written 28.09 15:29, before this session. So the path is still
	//     pre-existing. It also does not matter, which is the point below.
	//
	// THE REAL BLOCKER, AND IT IS THE HEADLESS-REACHABLE HALF, NOT THE PHYSICS
	// HALF. The contract is two halves and only one of them needs a floor:
	//
	//   (a) AGNCharacter::Landed -> TriggerDeath above 150 cm. Genuinely needs a
	//       physics scene, a floor, and a real fall, because
	//       OnMovementModeChanged (GNCharacter.cpp:940) is what records FallStartZ
	//       (:951) and a character teleported downward never enters MOVE_Falling.
	//       FScopedChaseWorld deliberately does not require a physics scene (unlike
	//       the sibling fixture in GNNThreatCollisionTests.cpp) so the three tests
	//       above stay runnable under a null-RHI commandlet. That reasoning holds.
	//
	//   (b) UpdateChase resolving an open beat as Captured off PlayerCharacter
	//       ->IsDead() (GrandpaNightGameMode.cpp:2733-2737 - the line numbers this
	//       comment used, :1180-1183, have drifted; re-read in this session).
	//       Needs NO physics at all - just a world, a beat, and a PlayerCharacter
	//       whose latch is set. The latch is what the seam provides, so (b) is
	//       asserted below and (a) remains a PIE observation.
	//
	// WHY (b) NEEDS THE NEGATIVE CONTROL, and it is the reason this was allowed to
	// be written at all rather than staying a skip. GrandpaNightGameMode.cpp:2733-2737 reads
	//
	//     if (!PlayerCharacter || PlayerCharacter->IsDead())
	//         { EndChaseBeat(EGNChaseOutcome::Captured); return; }
	//
	// so a NULL PlayerCharacter resolves the beat as CAPTURED FOR FREE. A test
	// that asserted only "the outcome is Captured" would therefore pass on a
	// fixture where the wiring silently regressed to null - which is the exact
	// failure this file's header calls the most expensive thing the suite can
	// produce. So the order below is load-bearing:
	//
	//   1. assert the latch is non-null FIRST, so the null case is a named
	//      failure rather than a silent gift;
	//   2. open the beat with the player ALIVE and assert it does NOT resolve -
	//      this is the control, and it is the assertion that makes step 4 mean
	//      something;
	//   3. TriggerDeath on the player;
	//   4. assert the SAME open beat now resolves as Captured.
	//
	// Steps 2 and 4 differ in exactly one input, IsDead(), so together they pin
	// the causal claim rather than the outcome.
	//
	// A NOTE ON WHAT TRIGGERDEATH DOES AND DOES NOT DO HERE, so nobody reads more
	// into step 3 than is there. It latches bDead (GNCharacter.cpp:2310) and calls
	// GM->NotifyPlayerDied() - but only via World->GetAuthGameMode, and this
	// fixture's GameMode was SPAWNED, not installed as the world's AuthGameMode, so
	// that call does not happen and nothing resolves the beat behind the test's
	// back. That is deliberate: step 4 must be the only thing that closes the beat,
	// or the assertion is not testing UpdateChase.

	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("fall_death"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	AGNCharacter* const Player = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	if (!TestNotNull(TEXT("an AGNCharacter spawns"), Player))
	{
		return false;
	}

	AGrandpaNightGameMode* const GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(
		ChaseSpawnParams());
	if (!TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode))
	{
		return false;
	}

	// ---- STEP 0: THE ROW IS THE ROW -------------------------------------------------
	// Before any value is read off the Tower row. FindChaseBeatRule once returned
	// the YARD row for a CHASE_2 query (the index-by-ordinal bug, retired), and
	// every per-field assertion below would then have been a correct claim about
	// the wrong row. The round trip plus the row's unique 3.0 h trigger cannot be
	// confused with a stale value; see ExpectBeatTableRoundTrips.
	GNChaseTestPrivate::ExpectBeatTableRoundTrips(*this, *GameMode);
	const FGNChaseBeatRule* const TowerRule =
		GameMode->FindChaseBeatRule(EGNChaseBeat::TowerClimb);
	if (!TestNotNull(TEXT("CHASE_2 has a rule row on the instance"), TowerRule))
	{
		return false;
	}
	TestEqual(TEXT("the row FindChaseBeatRule(TowerClimb) returns is the row the constructor "
		"wrote for CHASE_2 - checked by its unique 3.0 h trigger, so it cannot be confused "
		"with the yard row's 1.0 h"),
		TowerRule->TriggerGameHour, 3.0f);

	// ---- STEP 1: THE WIRING, BEFORE ANY OUTCOME IS READ ---------------------------
	FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Player);

	TestNotNull(TEXT("the game mode's player is wired - without this, :2733-2737 resolves the beat "
		"as Captured for a NULL player and every outcome assertion below would be free"),
		GameMode->GetPlayerCharacter());
	TestFalse(TEXT("and the player starts alive, or 'a fall killed them' asserts nothing"),
		Player->IsDead());

	// ---- STEP 2: THE GATE, AND THEN THE NEGATIVE CONTROL -------------------------
	// No threat is spawned, and that is what keeps this control clean:
	//   * GetChaseContactDistance() returns 0 without a threat
	//     (GrandpaNightGameMode.cpp:2396-2401) and the LosesHim branch is guarded
	//     on `Threat` anyway (:2779), so "he is far away" cannot end the beat;
	//   * the player has not moved, so (PlayerLoc.Z - ChaseOrigin.Z) is 0 and the
	//     1960 cm vertical gate cannot fire (:2750-2756);
	//   * DeltaSeconds is 0, so ChaseElapsedSeconds stays 0 and CHASE_2's 26 s
	//     duration cannot expire it (:2811).
	// So the ONLY way this beat can close is a death, which is the claim.
	TestFalse(TEXT("a fresh game mode has resolved no chase yet, so 'resolved as Captured' "
		"below cannot be the initial state handed to us"),
		GameMode->GetLastChaseOutcome() == EGNChaseOutcome::Captured);

	// StartChaseBeat is the only writer of the character's sprint gate
	// (GrandpaNightGameMode.cpp:2573) and EndChaseBeat the only one that closes it
	// (:2673), so BOTH edges are observable here - and a gate left open is a player
	// who can sprint with no chase running, which is the same shape of stranded
	// state the input lock has to be careful about.
	GameMode->StartChaseBeat(EGNChaseBeat::TowerClimb);
	TestTrue(TEXT("CHASE_2 is open"), GameMode->IsChaseActive());
	TestEqual(TEXT("and it is the beat that was asked for"),
		ChaseBeatToInt(GameMode->GetActiveChaseBeat()),
		ChaseBeatToInt(EGNChaseBeat::TowerClimb));
	TestTrue(TEXT("and opening it pushed the sprint gate open on the character - "
		"StartChaseBeat is the only writer of it"),
		Player->IsChaseActive());

	GameMode->UpdateChase(0.0f);

	TestTrue(TEXT("CONTROL: with a LIVE player, UpdateChase leaves the beat OPEN - so the "
		"Captured below is caused by the death and not by the fixture"),
		GameMode->IsChaseActive());
	TestTrue(TEXT("CONTROL: and the outcome is still None, not Captured"),
		GameMode->GetLastChaseOutcome() == EGNChaseOutcome::None);

	// ---- STEP 3: THE FALL'S OUTCOME, WITHOUT THE PHYSICS --------------------------
	// TriggerDeath is the exact call AGNCharacter::Landed makes at GNCharacter.cpp:965
	// once DropHeight > FallDeathHeight. Calling it directly is the whole point:
	// the LANDING arithmetic needs a physics scene and a real fall, and asserting
	// it headlessly would mean teleporting the pawn downward, which never enters
	// MOVE_Falling and so never records FallStartZ - a green test on a fabricated
	// fall, which is the thing this test used to refuse to do.
	Player->TriggerDeath();
	TestTrue(TEXT("TriggerDeath latched the character"), Player->IsDead());

	// ---- STEP 4: THE CONTRACT ------------------------------------------------------
	GameMode->UpdateChase(0.0f);

	TestFalse(TEXT("THE CONTRACT: the same open beat resolves as soon as the player is dead"),
		GameMode->IsChaseActive());
	TestEqual(TEXT("...as Captured, off PlayerCharacter->IsDead() (GrandpaNightGameMode.cpp:2733-2737)"),
		ChaseOutcomeToInt(GameMode->GetLastChaseOutcome()),
		ChaseOutcomeToInt(EGNChaseOutcome::Captured));
	TestEqual(TEXT("...and the beat it closed is CHASE_2, so nothing else closed it"),
		ChaseBeatToInt(GameMode->GetLastChaseBeat()),
		ChaseBeatToInt(EGNChaseBeat::TowerClimb));
	TestFalse(TEXT("...and the sprint gate went with it, so a resolved chase cannot leave the "
		"player sprinting into a beat that is no longer running"),
		Player->IsChaseActive());

	// And the beat's declared pool is the one it ran with. CHASE_2 declares 8 s
	// (GrandpaNightGameMode.cpp:169) against CHASE_1's 6 s (:158), so a wrong row
	// shows up here as well as in the outcome.
	TestEqual(TEXT("and the pool CHASE_2 declared is the one it ran with (8 s, not the "
		"yard's 6 s) - a wrong row would show up here as well as in the outcome"),
		TowerRule->StaminaPoolSeconds, 8.0f, 0.001f);

	// ---- WHAT IS STILL NOT ASSERTED, STATED PLAINLY -------------------------------
	// (a) The LANDING arithmetic - AGNCharacter::Landed comparing DropHeight against
	//     FallDeathHeight 150 cm - is still unexercised and still needs a PIE fall in
	//     L_TowerNight. It is reported with AddFinding rather than SkipWithReason
	//     because THIS TEST NOW ASSERTS SOMETHING THAT CAN FAIL: it has a control, a
	//     wiring check, and four outcome assertions, so it is not a green hole. It
	//     used to be, and that is what the audit counted.
	GNChaseTestPrivate::AddFinding(*this,
		TEXT("HALF (a) REMAINS UNEXERCISED and is PIE-only: AGNCharacter::Landed's DropHeight "
			"> FallDeathHeight (150 cm) comparison at GNCharacter.cpp:963-965 cannot run "
			"headlessly, because a teleported pawn never enters MOVE_Falling and so never "
			"records FallStartZ in OnMovementModeChanged. Half (b) - UpdateChase resolving "
			"an open beat as Captured off IsDead() - is asserted above, with a live-player "
			"control, and is no longer skipped. To close (a): run L_TowerNight in PIE, open "
			"CHASE_2, fall off the ladder, and read '[GNLog] chase end beat=CHASE_2 "
			"outcome=Captured'. Do NOT quote a line number for that log - the 2026-09-29 "
			"citation sweep found most inherited line numbers in this repo point past EOF, "
			"and NightWithGrandpa_2.log has since rotated and holds no [GNLog] chase line "
			"at all."));

	return true;
}

// ===========================================================================
// 10. THE THREAT-STATE MAPPING IS DATA, NOT FORCED.
//
//     GDD.md:168 puts CHASE_1 in Charge and GDD.md:169 has CHASE_2 following up
//     a ladder. The GameMode DECLARES which state each beat is designed around,
//     logs it beside the threat's ACTUAL state, and deliberately does not call
//     AGNThreat::SetState: SetState is private to GNThreat.cpp, and forcing it
//     would delete the noise ladder the stealth game runs on and would make a
//     chase reachable by a completely silent player
//     (GrandpaNightGameMode.h:270-284 argues this at length).
//
//     So the property under test is: opening a beat leaves the AI where it was.
//     Needs a world, because the only way to observe the AI's state is to have
//     one.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseThreatStateMappingIsDeclaredNotForcedTest,
	"NightWithGrandpa.GNChase.Beats.ThreatStateMappingIsDeclaredNotForced",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseThreatStateMappingIsDeclaredNotForcedTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("declared_not_forced"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	// The threat FIRST, so the game mode's SpawnThreat adopts it off the placed-
	// actor path (GrandpaNightGameMode.cpp:982-998) rather than needing a
	// ThreatClass. Order matters only for realism; the assertions below are on
	// the threat's own state either way.
	AGNThreat* Threat = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector(1500.0f, 0.0f, 0.0f), FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNThreat spawns"), Threat);
	if (Threat == nullptr)
	{
		return false;
	}

	AGrandpaNightGameMode* GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(ChaseSpawnParams());
	TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode);
	if (GameMode == nullptr)
	{
		return false;
	}

	// RV20-F12: the premise of every assertion below is that the game mode
	// ADOPTED this placed threat. Without this line a broken adoption leaves
	// GameMode->Threat null, StartChaseBeat then has nothing to force, and the
	// whole test passes on a vacuous premise.
	TestTrue(TEXT("the game mode adopted the placed threat the test goes on to observe"),
		GameMode->Threat == Threat);

	// The threat's state and speed BEFORE any beat. AGNThreat::BeginPlay ends
	// with SetState(EGNThreatState::Wander) (GNThreat.cpp:1459), which applies
	// WanderSpeed to the movement component.
	const EGNThreatState StateBefore = Threat->GetThreatState();
	const float SpeedBefore = Threat->GetCharacterMovement()->MaxWalkSpeed;
	TestEqual(TEXT("a freshly begun Grandpa is in Wander"), static_cast<int32>(StateBefore),
		static_cast<int32>(EGNThreatState::Wander));
	TestEqual(TEXT("and walks at WanderSpeed"), SpeedBefore, Threat->WanderSpeed);

	// The DECLARATION, read through the same accessor the runtime uses.
	//
	// THE TABLE CONTRACT IS ASSERTED BEFORE THE VALUES, and it is asserted as a
	// round trip: this instance's row N must be named by a beat that resolves back
	// to row N, and EGNChaseBeat::None must name nothing. See
	// ExpectBeatTableRoundTrips.
	//
	// WHY THE ROUND TRIP AND NOT A FIELD ASSERTION, which is the whole content of
	// the bug this call used to pin. The yard's lookup once returned the TOWER
	// row, and every per-field assertion below then reported a symptom rather than
	// a cause:
	//
	//   "CHASE_1 DECLARES Charge as its expected state"   expected 2, was 1  (Stalk)
	//   "the rule's ExpectedThreatState is still Charge"   expected 2, was 1  (Stalk)
	//   "CHASE_1's declared pool is 6 s"                   expected 6, was 8
	//   "the beat's escape gate is the 6000 cm radius"    expected 6000, was 0
	//
	// Every one of those is the CHASE_2 row's value, and every one of them is a
	// correct assertion about a row that was not the row the test meant. The
	// round trip is what says "you are reading the wrong row" instead, and the
	// value assertions below are then free to be about the design.
	//
	// The bug is fixed: FindChaseBeatRule indexes with `static_cast<int32>(Beat)
	// - 1` (GrandpaNightGameMode.cpp:2388) and CheckChaseTriggers maps row N to
	// enum N+1 (:2467), so the assertions here state what the design wants
	// (GDD.md:168 — CHASE_1 is Charge, a 6 s pool, a 6000 cm ground-plane escape
	// radius) and are right to pass.
	GNChaseTestPrivate::ExpectBeatTableRoundTrips(*this, *GameMode);

	const FGNChaseBeatRule* YardRule = GameMode->FindChaseBeatRule(EGNChaseBeat::YardSprint);
	TestNotNull(TEXT("CHASE_1 has a rule row on the instance"), YardRule);
	if (YardRule == nullptr)
	{
		return false;
	}
	// Stated separately from the value assertion, because the value assertion
	// below cannot distinguish "wrong state" from "wrong row", and here it is the
	// row. This one can.
	TestEqual(TEXT("the row FindChaseBeatRule(YardSprint) returns is the row the constructor wrote for CHASE_1 — "
		"checked by its 1.0 h trigger, which is unique to the yard row and cannot be confused with a stale value"),
		YardRule->TriggerGameHour, 1.0f);
	TestEqual(TEXT("CHASE_1 DECLARES Charge as its expected state (GDD.md:168)"),
		static_cast<int32>(YardRule->ExpectedThreatState), static_cast<int32>(EGNThreatState::Charge));

	// Open the beat.
	GameMode->StartChaseBeat(EGNChaseBeat::YardSprint);

	TestEqual(TEXT("the beat is now active"), ChaseBeatToInt(GameMode->GetActiveChaseBeat()),
		ChaseBeatToInt(EGNChaseBeat::YardSprint));
	TestTrue(TEXT("and IsChaseActive agrees"), GameMode->IsChaseActive());

	// THE CONTRACT. Opening a beat that is designed around Charge did not put
	// Grandpa into Charge. If the mapping were forced, this would be Charge and
	// the test would fail — which is the point: a chase that drags the AI into
	// Charge by fiat would delete the noise ladder and make a chase reachable by
	// a completely silent player.
	TestEqual(TEXT("opening a CHASE_1 beat did NOT force the threat into Charge — the mapping is declared, not forced"),
		static_cast<int32>(Threat->GetThreatState()), static_cast<int32>(StateBefore));
	TestTrue(TEXT("and the threat is still in Wander, not Charge"),
		Threat->GetThreatState() == EGNThreatState::Wander);

	// The SECOND, independent witness. SetState is the only thing in the module
	// that writes MaxWalkSpeed on the threat, and each state writes its own
	// speed (GNThreat.cpp:1639-1647). A forced Charge would have written 520 and
	// left WanderSpeed at 170. Checking the number rather than the enum means
	// the assertion survives a change to how states are stored.
	TestEqual(TEXT("MaxWalkSpeed is unchanged too, so nothing wrote ChargeSpeed over WanderSpeed"),
		Threat->GetCharacterMovement()->MaxWalkSpeed, SpeedBefore);
	TestTrue(TEXT("and ChargeSpeed really is a different number from WanderSpeed, so the assertion above could have failed"),
		Threat->ChargeSpeed != Threat->WanderSpeed);

	// And the DECLARED value was not mutated by opening the beat either — it is
	// data on the row, and the row is the thing the harness greps on the start
	// line as `expectedState=`.
	TestEqual(TEXT("the rule's ExpectedThreatState is still Charge after the beat opened"),
		static_cast<int32>(YardRule->ExpectedThreatState), static_cast<int32>(EGNThreatState::Charge));

	// The one thing StartChaseBeat DOES drive: the character's sprint gate.
	// That is a real, observable consequence of the mapping being data — the
	// beat opens the gate and the noise ladder decides what the AI does, rather
	// than the beat deciding.
	TestEqual(TEXT("CHASE_1's declared pool is 6 s, which the beat would have pushed onto the character had there been one"),
		YardRule->StaminaPoolSeconds, 6.0f, 0.001f);
	TestEqual(TEXT("and the beat's escape gate is the 6000 cm radius it declares"),
		YardRule->EscapeRadiusCm, 6000.0f, 0.001f);

	// Close the beat cleanly so the world fixture's EndPlay sweep is not the
	// first thing that ever touched this GameMode's chase state.
	GameMode->EndChaseBeat(EGNChaseOutcome::Timeout);
	TestFalse(TEXT("the beat is closed"), GameMode->IsChaseActive());
	TestEqual(TEXT("and the closed beat is recorded as itself"),
		ChaseBeatToInt(GameMode->GetLastChaseBeat()), ChaseBeatToInt(EGNChaseBeat::YardSprint));
	TestEqual(TEXT("with the outcome it resolved as"),
		ChaseOutcomeToInt(GameMode->GetLastChaseOutcome()), ChaseOutcomeToInt(EGNChaseOutcome::Timeout));
	TestEqual(TEXT("and the threat is STILL unmoved after the beat closed"),
		static_cast<int32>(Threat->GetThreatState()), static_cast<int32>(EGNThreatState::Wander));

	return true;
}

// ===========================================================================
// 11. THE BEAT MAKES ITSELF HEARD.
// ===========================================================================
//
// The defect this pins was measured in a packaged build on 2026-11-05 (w92
// run E): a player held S for 8 s from spawn, then stood still, and won the
// night - both beats resolved on their own gates without the antagonist ever
// approaching (`_staging/w92_runE.log:2039`/`:2178`, `night survived ...
// elapsed_s=359.939` at `:2381`). A beat that changes the music and hands the
// player a sprint pool but never makes a sound is not a chase.
//
// WHAT IS ASSERTED, and why each half can fail:
//   1. The loudness is at least the charge threshold, so the stimulus the beat
//      emits can actually promote a Wanderer - the same gate a sprint footstep
//      passes (GNThreat.cpp:1890-1892).
//   2. Loudness x HearingRange covers EVERY gate the beat sets, so the sound
//      arrives from outside the beat's own lose and escape radii. This is the
//      half that fails first if the rows are retuned against a fixed loudness:
//      6 600 cm against CHASE_1's 6 000 cm escape is 600 cm of margin, and
//      the test prints both numbers rather than trusting them.
//   3. Opening a beat emits exactly one lure, and bChaseEmitsLure=false emits
//      none - the property is the off switch, so it is asserted as one.
//
// WHAT IS NOT ASSERTED HERE: that the AI *hears* it. That needs a ticking
// perception system, which this fixture does not have (it never calls
// World->Tick). The behavioural proof is the packaged run, and the honest
// statement of it lives in the receipt, not in this file.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseLureReachesItsOwnGatesTest,
	"NightWithGrandpa.GNChase.Beats.ChaseLureReachesItsOwnGates",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseLureReachesItsOwnGatesTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("chase_lure"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	AGNThreat* Threat = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector(1500.0f, 0.0f, 0.0f), FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNThreat spawns"), Threat);
	if (Threat == nullptr)
	{
		return false;
	}

	AGrandpaNightGameMode* GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(ChaseSpawnParams());
	TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode);
	if (GameMode == nullptr)
	{
		return false;
	}

	// The lure is emitted at the player's position, so a pawn has to exist.
	// A null PlayerCharacter is what test 10 runs with, and that is exactly why
	// test 10 stays green with the lure in place: the beat still does not write
	// the threat's state, it only reports a noise.
	AGNCharacter* Player = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNCharacter spawns"), Player);
	if (Player == nullptr)
	{
		return false;
	}
	FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Player);

	// RV20-F6: the state the beat must NOT write, captured before the beat. A
	// fresh threat is in Wander from BeginPlay's own SetState (GNThreat.cpp:1459).
	const EGNThreatState StateBeforeLure = Threat->GetThreatState();

	// (1) The loudness DERIVED from the reach still clears the first rung that
	// can promote. The loudness is not authored any more (w93: authoring it is
	// how the beat ended up 76 cm short of its own opening distance), so this
	// asserts the derivation, not a constant.
	const float LureLoudness = GameMode->ChaseLureReachCm / Threat->HearingRange;
	TestTrue(TEXT("the beat's derived lure loudness is heard as a sprint (>= ChargeHearingThreshold)"),
		LureLoudness >= Threat->ChargeHearingThreshold);
	TestTrue(TEXT("and therefore well past the stalk threshold"),
		LureLoudness >= Threat->StalkHearingThreshold);

	// (2) Reach against every row's own gates, and against the widest opening a
	// beat has been MEASURED at in a packaged run.
	//
	// The floor is measured, and it has already moved once: 6 676 cm was the
	// widest on the first attempt (`contact=6676cm`, _staging/w93_lure_run1.log:
	// 2048), and a later run with the SAME input opened at 6 883 cm
	// (`_staging/w93_lure_run2.log:2050`) - 2 058 cm wider than the run that
	// produced a kill. The beat's opening distance depends on where the wanderer
	// happens to be when the clock reaches the hour, so the reach has to be
	// authored against the park's span, not against one lucky run.
	//
	// The first version authored the loudness instead (1.65 -> 6 600 cm) and
	// missed the very first measured opening by 76 cm: a threshold that is 76 cm
	// short is indistinguishable from no threshold at all.
	const float ReachCm = GameMode->ChaseLureReachCm;
	AddInfo(FString::Printf(TEXT("lure reach %.0f cm = loudness %.2f x hearing range %.0f cm"),
		ReachCm, LureLoudness, Threat->HearingRange));

	constexpr float MeasuredWorstOpeningCm = 6883.0f;
	TestTrue(TEXT("the lure carries to the widest opening distance measured in a packaged run (6883 cm)"),
		ReachCm >= MeasuredWorstOpeningCm);

	const EGNChaseBeat Beats[] = { EGNChaseBeat::YardSprint, EGNChaseBeat::TowerClimb };
	for (const EGNChaseBeat Beat : Beats)
	{
		const FGNChaseBeatRule* Rule = GameMode->FindChaseBeatRule(Beat);
		TestNotNull(TEXT("the beat has a rule row on the instance"), Rule);
		if (Rule == nullptr)
		{
			continue;
		}

		if (Rule->LoseDistanceCm > 0.0f)
		{
			const FString Message = FString::Printf(
				TEXT("%s: the lure is audible from its own lose distance (reach %.0f cm >= lose %.0f cm)"),
				AGrandpaNightGameMode::GNChaseBeatName(Beat), ReachCm, Rule->LoseDistanceCm);
			TestTrue(*Message, ReachCm >= Rule->LoseDistanceCm);
		}
		if (Rule->EscapeRadiusCm > 0.0f)
		{
			const FString Message = FString::Printf(
				TEXT("%s: the lure is audible from its own escape radius (reach %.0f cm >= escape %.0f cm)"),
				AGrandpaNightGameMode::GNChaseBeatName(Beat), ReachCm, Rule->EscapeRadiusCm);
			TestTrue(*Message, ReachCm >= Rule->EscapeRadiusCm);
		}
	}

	// (3) One lure per beat, and the off switch works.
	const int32 Before = GameMode->ChaseLureCount;
	GameMode->StartChaseBeat(EGNChaseBeat::YardSprint);
	TestEqual(TEXT("opening a beat emits exactly one lure"), GameMode->ChaseLureCount, Before + 1);

	// What the beat ACTUALLY asked the character to report, not a second
	// computation of the same formula. Without this the loudness could be
	// hardcoded at the call site - which is precisely how the first version
	// shipped a 6 600 cm reach against a 6 676 cm opening - and every assertion
	// above would stay green, because they all re-derive from ChaseLureReachCm.
	TestTrue(TEXT("the emitted loudness is the derived one, not a literal at the call site"),
		FMath::IsNearlyEqual(Player->LastChaseNoiseLoudness, LureLoudness, 1.e-3f));

	// RV20-F6: this used to exclude only `Charge`, so a regression that wrote
	// `Stalk` — the weaker escalation state, and the one CHASE_2 declares — would
	// have passed while the message claimed nothing was written. It now compares
	// against the captured pre-beat state.
	TestEqual(TEXT("the lure did not put the threat into a state of its own accord"),
		static_cast<int32>(Threat->GetThreatState()), static_cast<int32>(StateBeforeLure));
	GameMode->EndChaseBeat(EGNChaseOutcome::Timeout);

	// (4) The gate observes the DERIVATION, not today's value. Assertion (3)
	// pins ChaseLureReachCm / 4000, so a literal `2.0f` at the call site would
	// still pass it. Halving the range the loudness is derived from must double
	// what the character is asked to report; a constant cannot follow.
	Threat->HearingRange = 2000.0f;
	const int32 BeforeNarrowEars = GameMode->ChaseLureCount;
	GameMode->StartChaseBeat(EGNChaseBeat::YardSprint);
	TestEqual(TEXT("a second beat emits its own lure"), GameMode->ChaseLureCount, BeforeNarrowEars + 1);
	TestTrue(TEXT("the loudness follows the hearing range it is derived from, so a literal cannot pass"),
		FMath::IsNearlyEqual(Player->LastChaseNoiseLoudness, GameMode->ChaseLureReachCm / 2000.0f, 1.e-3f));
	GameMode->EndChaseBeat(EGNChaseOutcome::Timeout);
	Threat->HearingRange = 4000.0f;

	const int32 Quiet = GameMode->ChaseLureCount;
	GameMode->bChaseEmitsLure = false;
	GameMode->StartChaseBeat(EGNChaseBeat::TowerClimb);
	TestEqual(TEXT("bChaseEmitsLure=false emits none, so the property is a real off switch"),
		GameMode->ChaseLureCount, Quiet);
	GameMode->EndChaseBeat(EGNChaseOutcome::Timeout);
	GameMode->bChaseEmitsLure = true;

	return true;
}

// ===========================================================================
// 12. A BEAT CANNOT LOSE A GAP IT NEVER HAD - outside its own lose radius.
// ===========================================================================
//
// SCOPE, because the heading overstates the mechanism if it says "a player".
// The latch arms on `distance <= Rule->LoseDistanceCm` (<= 45 m for CHASE_1,
// <= 30 m for CHASE_2), not on contact. That is the right line: the lose gate
// is "outside LoseDistanceCm for GraceSeconds", so "was inside the lose
// distance once" is exactly "there was a gap this beat could lose". An opening
// INSIDE the radius still latches on the first tick and can still resolve
// LosesHim after the grace with the player standing still - and it should,
// because inside that radius is by definition the band where the beat counts
// the player as live. What this fixes is the multi-kilometre case below.
//
// The defect, measured in a packaged build on 2026-11-05 (w93):
// `chase start beat=CHASE_1_YardSprint ... contact=6676cm ... lose=4500cm/3.0s`
// (_staging/w93_lure_run1.log:2048) followed by `chase end ... outcome=LosesHim
// elapsed=3.00s of 20.0s ... contact=6279cm threatState=Wander` (`:2060`). The
// gap never came within 6 279 cm of the player, the antagonist was in Wander the
// whole time, and the beat still awarded the SUCCESS outcome "you lost him" -
// for a distance the player was already standing at when the bell rang.
// The same run's CHASE_2 is sharper still: he DID hear that one (`:2186` opens
// at contact=3641cm, `:2195` `threat state -> Charge`) and the beat still
// resolved `outcome=LosesHim elapsed=2.02s ... contact=3901cm threatState=Charge`
// (`:2209`) - a charging antagonist scored as lost. w92 run B and run D show
// the same shape at 3 182 cm and 7 030 cm (Research/w92_end_of_night §8b).
//
// The latch is asserted from both sides, because only one side can fail on the
// old code: the "not yet" half is the regression, and the "and then it can"
// half stops a fix that simply deletes the lose gate.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseContactMustBeEstablishedTest,
	"NightWithGrandpa.GNChase.Beats.ContactMustBeEstablishedBeforeItCanBeLost",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseContactMustBeEstablishedTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("contact_latch"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	// Far from the bell on purpose: 7 000 cm against CHASE_1's 4 500 cm lose
	// distance. That is the shape of the packaged run that produced this test.
	AGNThreat* Threat = World.World->SpawnActor<AGNThreat>(
		AGNThreat::StaticClass(), FVector(7000.0f, 0.0f, 0.0f), FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNThreat spawns"), Threat);
	if (Threat == nullptr)
	{
		return false;
	}

	AGrandpaNightGameMode* GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(ChaseSpawnParams());
	TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode);
	if (GameMode == nullptr)
	{
		return false;
	}

	AGNCharacter* Player = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNCharacter spawns"), Player);
	if (Player == nullptr)
	{
		return false;
	}
	FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Player);

	const FGNChaseBeatRule* Yard = GameMode->FindChaseBeatRule(EGNChaseBeat::YardSprint);
	TestNotNull(TEXT("CHASE_1 has a rule row"), Yard);
	if (Yard == nullptr)
	{
		return false;
	}

	GameMode->StartChaseBeat(EGNChaseBeat::YardSprint);
	TestTrue(TEXT("the beat is open"), GameMode->IsChaseActive());
	TestFalse(TEXT("no contact is established at the bell"), GameMode->HasChaseContactBeenEstablished());
	TestTrue(TEXT("and the opening gap really is beyond the rule's own lose distance"),
		GameMode->GetChaseContactDistance() > Yard->LoseDistanceCm);

	// (1) THE REGRESSION. Run past the grace period with the gap never closed.
	// The old code ends the beat here as LosesHim at exactly 3.00 s.
	const float Step = 0.25f;
	const int32 PastGraceSteps = FMath::CeilToInt(Yard->LoseGraceSeconds / Step) + 4;
	for (int32 i = 0; i < PastGraceSteps; ++i)
	{
		FGNGameModeTestAccessor::UpdateChase(*GameMode, Step);
	}
	TestTrue(TEXT("a beat that was never in contact is still running after its grace period"),
		GameMode->IsChaseActive());
	TestEqual(TEXT("and nothing has been recorded as LosesHim"),
		ChaseOutcomeToInt(GameMode->GetLastChaseOutcome()), ChaseOutcomeToInt(EGNChaseOutcome::None));

	// (2) Bring him inside the lose distance once. Contact establishes.
	FGNGameModeTestAccessor::MoveThreat(*Threat, FVector(1000.0f, 0.0f, 0.0f));
	FGNGameModeTestAccessor::UpdateChase(*GameMode, Step);
	TestTrue(TEXT("contact latches once the gap is inside the lose distance"),
		GameMode->HasChaseContactBeenEstablished());

	// (3) NOW he can lose you. This half stops the fix from becoming "delete
	// the lose gate": a real break of a real contact still resolves LosesHim.
	FGNGameModeTestAccessor::MoveThreat(*Threat, FVector(7000.0f, 0.0f, 0.0f));
	for (int32 i = 0; i < PastGraceSteps; ++i)
	{
		FGNGameModeTestAccessor::UpdateChase(*GameMode, Step);
	}
	TestFalse(TEXT("the beat has resolved"), GameMode->IsChaseActive());
	TestEqual(TEXT("and it resolved as LosesHim, which is what the gate is for"),
		ChaseOutcomeToInt(GameMode->GetLastChaseOutcome()), ChaseOutcomeToInt(EGNChaseOutcome::LosesHim));

	return true;
}

// ===========================================================================
// 13. A MISSING THREAT IS NOT CONTACT.
// ===========================================================================
//
// The latch in 12 has two sides, and the null one is the one that is easy to
// get wrong: `if (Threat && far) {...} else { latch = true; }` latches contact
// off a null pointer, so a beat whose threat failed to adopt or spawn would
// still believe it had been in contact - the exact setup-failure-as-gameplay
// outcome the surrounding comment says it refuses to report. The gate must
// require a threat before it may claim contact.
//
// This cannot be arranged by "not spawning a threat": the GameMode spawns its
// own when the level placed none (GrandpaNightGameMode.cpp:1000-1022), so the fixture
// clears the latch instead.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNChaseNoThreatIsNotContactTest,
	"NightWithGrandpa.GNChase.Beats.NoThreatIsNotContact",
	GNChaseTestPrivate::GNChaseTestFlags)

bool FGNChaseNoThreatIsNotContactTest::RunTest(const FString& Parameters)
{
	using namespace GNChaseTestPrivate;

	FScopedChaseWorld World(TEXT("no_threat"));
	if (!World.IsUsable())
	{
		return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
	}

	AGrandpaNightGameMode* GameMode = World.World->SpawnActor<AGrandpaNightGameMode>(ChaseSpawnParams());
	TestNotNull(TEXT("an AGrandpaNightGameMode spawns"), GameMode);
	if (GameMode == nullptr)
	{
		return false;
	}

	AGNCharacter* Player = World.World->SpawnActor<AGNCharacter>(
		AGNCharacter::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, ChaseSpawnParams());
	TestNotNull(TEXT("an AGNCharacter spawns"), Player);
	if (Player == nullptr)
	{
		return false;
	}
	FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Player);

	FGNGameModeTestAccessor::ClearThreat(*GameMode);

	const FGNChaseBeatRule* Yard = GameMode->FindChaseBeatRule(EGNChaseBeat::YardSprint);
	TestNotNull(TEXT("CHASE_1 has a rule row"), Yard);
	if (Yard == nullptr)
	{
		return false;
	}

	GameMode->StartChaseBeat(EGNChaseBeat::YardSprint);
	TestTrue(TEXT("the beat is open"), GameMode->IsChaseActive());

	const float Step = 0.25f;
	const int32 PastGraceSteps = FMath::CeilToInt(Yard->LoseGraceSeconds / Step) + 4;
	for (int32 i = 0; i < PastGraceSteps; ++i)
	{
		FGNGameModeTestAccessor::UpdateChase(*GameMode, Step);
	}

	TestFalse(TEXT("a missing threat does not latch contact"), GameMode->HasChaseContactBeenEstablished());
	TestTrue(TEXT("and the beat is still running rather than resolving against nothing"),
		GameMode->IsChaseActive());
	TestEqual(TEXT("with no outcome recorded"), ChaseOutcomeToInt(GameMode->GetLastChaseOutcome()),
		ChaseOutcomeToInt(EGNChaseOutcome::None));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
