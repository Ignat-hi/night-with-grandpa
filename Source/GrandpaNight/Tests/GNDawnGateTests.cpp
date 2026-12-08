// Night with Grandpa — THE DAWN GATE.
//
// ⛔ WHY THIS FILE EXISTS. Measured 2026-10-04, a full 360 s PIE night on
// L_ParkNight printed
//     night survived state=Win night_hours=6.000 elapsed_s=360.006
//         event=OnNightSurvived
// while the player pawn sat at z = -427516 — 4.3 km BELOW THE WORLD — and had
// been there for seconds. The win came off the CLOCK ALONE: Tick's
//     if (CurrentGameHour >= 6.0f) { ResolveWin(FName(TEXT("dawn_timer"))); }
// asked nothing about the player at all. An empty world, a pawn that fell out
// of the level, and a corpse all satisfied it, and all three printed
// "you survived".
//
// The project's own record already knows this trap and records that it has
// bitten before: AGENTS.md §4 ("`L_ParkNight` pawn") retires a 360 s
// OnNightSurvived receipt as VOID because the night behind it had no player in
// it. Two nights, the same false claim, a week apart.
//
// This file is the executable half of the fix. The predicate itself lives in
// GrandpaNightGameMode.cpp (EvaluateDawnGate + the gate block inside
// ResolveWin); this file exists to prove the predicate is load-bearing, i.e.
// that it changes the outcome rather than merely being present in the file.
//
// ===========================================================================
// HOW THIS FAILS ON THE OLD CODE, EXACTLY
// ===========================================================================
//
// Every assertion below is driven through the SAME two channels that were green
// before the fix, and both of them invert:
//
//   Block A (player below the floor) — old code: Win.   new code: Lose.
//   Block B (no player pawn at all)  — old code: Win.   new code: Lose.
//   Block C (live player, the control) — Win on BOTH, and it is the reason
//                                          A and B mean anything.
//
// Block C is not decoration. A predicate of the shape "return false" would
// satisfy A and B while making the game unwinnable, and every assertion in A
// and B would still be green. C is the positive control that closes that door,
// and it is asserted as hard as the negatives: if the gate ever refuses every
// night, C fails.
//
// ⛔ AND THE ORDER MATTERS FOR THE SAME REASON. A and B are the defect's own
// reproduction — the measured pawn height in A is the literal value from the
// 2026-10-04 receipt, not a round number invented for the test.
//
// ===========================================================================
// ONE THING THIS FILE DELIBERATELY DOES NOT TEST
// ===========================================================================
//
// The gate has a `PlayerIsDead` branch, and there is no test for it, on purpose.
// The only way to set `bDead` through public API is AGNCharacter::TriggerDeath(),
// and TriggerDeath calls GM->NotifyPlayerDied() (GNCharacter.cpp:2349), which
// latches bNotifiedDeath — so the night clock STOPS at Tick's early-out and the
// dawn gate is never reached at all. A test that "covered" the dead-player branch
// would therefore be asserting the DEATH PATH'S result, not the gate's, and
// would pass for a reason that has nothing to do with what it names. That is
// this project's trap-8 shape — a test that asserts something other than its own
// subject — so the branch is left uncovered and said so here rather than faked.
//
// ===========================================================================
// THE CONFLICT WITH EXISTING GREEN TESTS
// ===========================================================================
//
// ⛔ STALE CONFLICT NOTE, CORRECTED 2026-12-07 (w99 lane B2). This block used to
// say that every `NightWithGrandpa.GNTerminal.*` world "spawns ONLY the game
// mode and never a pawn", so those tests won an empty world and "will fail, and
// they SHOULD fail". That was TRUE when this file was written and is FALSE now:
// FScopedTerminalWorld gained a required player-pawn block (spawn plus the
// FGNGameModeTestAccessor latch AFTER BeginPlay), which the fixture's own
// comment calls "not optional" — GNTerminalStateTests.cpp:836-897. So the
// terminal tests win their nights WITH a live pawn at the origin inside the
// world, which the gate admits, and the two suites agree on what a win is.
//
// This file still owns no path in GNTerminalStateTests.cpp; the correction is
// recorded here because a reader who trusts the old paragraph would expect a
// failing suite that does not fail.
// ===========================================================================

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Character/GNCharacter.h"
#include "GrandpaNightGameMode.h"
#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNDawnGateTestPrivate
{
	// Quoted in the file header. The macro's own static asserts enforce exactly
	// one filter, compared against EAutomationTestFlags_FilterMask
	// (AutomationTest.h:156; the asserts are :4602-4608), and at least one
	// application context, compared against EAutomationTestFlags_
	// ApplicationContextMask (:151; the assert is :4601).
	static constexpr EAutomationTestFlags GNDawnGateTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	// 10 s per game hour, so a night is 60 s of wall time. Matches
	// GNTerminalStateTests.cpp:1434 (GNTestSecondsPerGameHour) so the two files'
	// frame counts are directly comparable — 120 frames is 12 game hours, which
	// crosses dawn on frame ~61 and keeps going, exactly as the sibling file's
	// long comment at :1290-1315 explains it must.
	static constexpr float SecondsPerGameHour = 10.0f;
	static constexpr int32 Frames = 120;
	static constexpr float FrameSeconds = 1.0f;

	// The measured defect value, verbatim, from the 2026-10-04 PIE receipt:
	// the player pawn's Z while `state=Win event=OnNightSurvived` was written.
	static constexpr double MeasuredFallZ = -427516.0;

	// The control's height, and a real one rather than a round number: z = 124
	// is L_ParkNight's authored PlayerStart_1 Z (AGENTS.md §4). It has to be
	// comfortably above the gate's fallback floor (-10000 cm) and it is.
	static constexpr double AuthoredStartZ = 124.0;

	// Ledger tokens. The leading space is load-bearing and is not decoration —
	// GrandpaNightGameMode.h:1158-1160 explains that the tokens carry it so they
	// cannot be matched as a substring of "current_state=", which is what a
	// refusal line prints.
	static const TCHAR* StateWinToken = TEXT(" state=Win");
	static const TCHAR* StateLoseToken = TEXT(" state=Lose");

	// The refusal line's field is `reason=`, not `trigger=` — see
	// LogTerminalRefused's own contract, which deliberately prints neither
	// `trigger=` nor `outcome=` nor `event=` so a refusal can never be counted
	// as a result.
	static const TCHAR* ReasonNoPlayerToken = TEXT("reason=dawn_gate_no_player");
	static const TCHAR* ReasonBelowFloorToken = TEXT("reason=dawn_gate_player_below_floor");

	// The earned win's trigger, on the RESULT line. Distinct from both reason
	// tokens, which is what lets a reader tell an earned win from a gated loss.
	static const TCHAR* EarnedWinTriggerToken = TEXT("trigger=dawn_timer");

	static int32 StateToInt(EGNTerminalState State) { return static_cast<int32>(State); }
	static int32 OutcomeToInt(EGNNightOutcome Outcome) { return static_cast<int32>(Outcome); }

	/**
	 * One throwaway night.
	 *
	 * Modelled on GNTerminalStateTests.cpp's FScopedTerminalWorld and on
	 * GameplayHomeTests.cpp's FScopedDeferredBeginWorld, and the two things that
	 * matter are copied rather than reinvented:
	 *
	 *   * a real UGameInstance, Init()'d and attached BEFORE the game mode is
	 *     spawned, because GNMenuSystem and UGNAudioDirector are
	 *     UGameInstanceSubsystems and resolve through
	 *     UGameplayStatics::GetGameInstance() (GrandpaNightGameMode.cpp:942).
	 *     Without it, BeginPlay logs resolve failures on three subsystems.
	 *   * World->SetBegunPlay(true) BEFORE the game mode is spawned, because
	 *     AActor::PostActorConstruction dispatches BeginPlay only when
	 *     World->HasBegunPlay() is already true (Actor.cpp:4546) — see
	 *     GNTerminalStateTests.cpp:717 (SetBegunPlay) then :813 (the spawn).
	 *     Spawning first, as this fixture used to, tested the game mode
	 *     pre-BeginPlay — the "reading pre-BeginPlay state silently" trap the
	 *     sibling fixture already had to fix once.
	 *
	 * NO PLAY PAWN IS SPAWNED HERE, and that is the point of the fixture rather
	 * than an omission: it makes "no player pawn" the default state, which is
	 * Block B's subject. Each block that needs a survivor spawns and latches its
	 * own, in SpawnAndLatch().
	 */
	struct FScopedDawnGateWorld
	{
		explicit FScopedDawnGateWorld(FAutomationTestBase& InTest)
			: Test(InTest)
		{
		}

		/**
		 * FAIL rather than warn-and-pass when the fixture cannot build its world.
		 *
		 * ⛔ THIS RETURNS false, AND IT USED TO RETURN true (RV26-11). The old
		 * shape — `Test.AddWarning("CONTRACT NOT EXERCISED ...")` + `return true` —
		 * reports `Result={Success}` in the automation log, because the tally in
		 * `_staging/run_suite.ps1` counts `Test Completed ... Result={Success}`
		 * lines and a warning is not part of that token. The run proves it:
		 * CoverageNeedsTheLevel reported Success while emitting that warning
		 * (testrun_w98b_nullrhi.log:6858 and :6860). "NOT RUN, not a pass" was in
		 * the comment and not in the mechanism.
		 *
		 * A fixture that cannot build its world is now a NAMED FAILURE, which is
		 * what D5 of the w99 dispatch requires of any batch whose report
		 * identifies a warn-and-pass guard. The warning is kept as well, so a
		 * reader of the failure still sees the one-line reason and the project's
		 * greppable "CONTRACT NOT EXERCISED" prefix.
		 */
		bool Skip(const FString& Reason) const
		{
			Test.AddWarning(FString::Printf(
				TEXT("CONTRACT NOT EXERCISED (this is a FAILURE, not a skip): %s. This needs a headless UWorld; see "
					 "FScopedDawnGateWorld in this file."), *Reason));
			Test.AddError(FString::Printf(
				TEXT("the dawn-gate fixture could not build a world: %s"), *Reason));
			return false;
		}

		FString UnusableReason() const
		{
			if (World == nullptr)
			{
				return TEXT("CreateWorld returned null (no GEngine, or the world could not be created)");
			}
			if (GameMode == nullptr)
			{
				return TEXT("SpawnActor<AGrandpaNightGameMode> returned null - the subject of every test "
					"here, so a world without one verifies nothing");
			}
			return FString();
		}

		/**
		 * Spawns a player pawn AT (0, 0, InZ), teleports it there, and latches it
		 * onto the game mode.
		 *
		 * ORDER IS THE WHOLE SUBJECT AND IT IS NOT SUBTLE. BeginPlay assigns
		 * PlayerCharacter unconditionally (GrandpaNightGameMode.cpp:690, from
		 * UGameplayStatics::GetPlayerCharacter(this, 0)), so a latch written
		 * BEFORE BeginPlay runs is silently overwritten with null and the test
		 * would then be measuring Block B while claiming to measure A. The
		 * fixture therefore calls SetBegunPlay before the game-mode spawn and the
		 * latch happens here, afterwards — the order both sibling fixtures use.
		 * GameplayHomeTests.cpp:475-490 documents the same trap after hitting it.
		 */
		AGNCharacter* SpawnAndLatch(double InZ)
		{
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

			AGNCharacter* const Pawn = World->SpawnActor<AGNCharacter>(
				FVector(0.0, 0.0, InZ), FRotator::ZeroRotator, SpawnParams);
			if (Pawn == nullptr)
			{
				return nullptr;
			}

			// Teleport, not a sweep, and not None: a CharacterMovementComponent
			// will otherwise fight a large Z change and the pawn can end up
			// somewhere other than where the test put it. The gate reads
			// GetActorLocation() at dawn, so the pawn's real position is the
			// assertion's input and it has to be the one that was asked for.
			Pawn->SetActorLocation(FVector(0.0, 0.0, InZ), /*bSweep=*/false,
				/*OutSweepHitResult=*/nullptr, ETeleportType::TeleportPhysics);

			FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, Pawn);
			return Pawn;
		}

		/** Drives the night clock by hand, exactly as the shipping Tick does. */
		void TickTheNight()
		{
			for (int32 Frame = 0; Frame < Frames; ++Frame)
			{
				FGNGameModeTestAccessor::Tick(*GameMode, FrameSeconds);
			}
		}

		int32 Count(const TCHAR* Needle) const
		{
			return GameMode->CountTerminalAuditContaining(Needle);
		}

		~FScopedDawnGateWorld()
		{
			// The game instance goes before the world, for the ordering reason
			// GNTerminalStateTests.cpp:906-910 gives: Shutdown() tears down the
			// subsystem collection the director's pooled components are
			// parented to, and destroying the world first would leave those alive
			// until the next GC — a cross-test leak a pool invites.
			if (GameInstance != nullptr)
			{
				GameInstance->Shutdown();
				GameInstance->RemoveFromRoot();
				GameInstance = nullptr;
			}

			if (World == nullptr)
			{
				return;
			}

			// ⛔ UWorld::EndPlay, NOT A HAND-ROLLED RouteEndPlay LOOP (RV26-07).
			// The loop this replaces iterated actors and called RouteEndPlay on
			// each, which is only the first of the three things a world teardown
			// owes: EndPlay also calls OnWorldEndPlay on every UWorldSubsystem
			// (World.cpp:6210-6213) and clears bBegunPlay (:6215), which is what
			// silences the engine's "missing call to EndPlay" warning. Its own
			// guard skips worlds that never began play (World.cpp:6199-6203), so
			// this fixture — which calls SetBegunPlay(true) in Build() — always
			// takes the full path.
			World->EndPlay(EEndPlayReason::LevelTransition);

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

		FScopedDawnGateWorld(const FScopedDawnGateWorld&) = delete;
		FScopedDawnGateWorld& operator=(const FScopedDawnGateWorld&) = delete;

		UWorld* World = nullptr;
		AGrandpaNightGameMode* GameMode = nullptr;
		UGameInstance* GameInstance = nullptr;
		FWorldContext* WorldContext = nullptr;

		/** The test object, held so Skip() can emit its warning and its failure. */
		FAutomationTestBase& Test;

		bool Build()
		{
			if (GEngine == nullptr)
			{
				return false;
			}

			const FName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::GloballyUnique);

			World = UWorld::CreateWorld(EWorldType::Game, /*bInformEngineOfWorld=*/false,
				WorldName, GetTransientPackage());
			if (World == nullptr)
			{
				return false;
			}

			World->AddToRoot();
			WorldContext = &GEngine->CreateNewWorldContext(EWorldType::Game);
			WorldContext->SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());

			GameInstance = NewObject<UGameInstance>(GEngine);
			if (GameInstance != nullptr)
			{
				GameInstance->AddToRoot();

				// Init(), NOT InitializeStandalone(): the latter creates its own
				// world context and a dummy world, which would give this fixture
				// a second context and make every later subsystem lookup resolve
				// against the wrong world (GNTerminalStateTests.cpp:778-794).
				GameInstance->Init();

				if (WorldContext != nullptr)
				{
					WorldContext->OwningGameInstance = GameInstance;
				}
				World->SetGameInstance(GameInstance);
			}

			// ⛔ BEFORE THE SPAWN, AND THIS ORDER IS THE FIX (RV26-02) — the
			// comment here used to say "AFTER the game mode, so BeginPlay actually
			// runs", which is exactly backwards. AActor::PostActorConstruction
			// dispatches BeginPlay only when World->HasBegunPlay() is already true
			// (Actor.cpp:4546, the `bRunBeginPlay` line; the dispatch is :4566), so
			// spawning first and calling SetBegunPlay afterwards produced a game
			// mode whose BeginPlay NEVER RAN. UWorld::SetBegunPlay itself only
			// assigns bBegunPlay and broadcasts the event (World.cpp:4947-4959); it
			// does not iterate actors. The sibling fixture does it in this order —
			// GNTerminalStateTests.cpp:717 (SetBegunPlay) then :813 (the spawn) —
			// and records why. The latch in SpawnAndLatch() still happens after
			// BeginPlay, which is what keeps it from being overwritten with null.
			World->SetBegunPlay(true);

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			GameMode = World->SpawnActor<AGrandpaNightGameMode>(SpawnParams);
			if (GameMode == nullptr)
			{
				return false;
			}

			// A positive rate for every block. Set explicitly rather than relying
			// on the member's 80.0 default (GrandpaNightGameMode.h:516) so a night
			// is 60 s in this file no matter what the shipped default is, and so a
			// reader can see the clock is being driven deliberately.
			GameMode->RealSecondsPerGameHour = SecondsPerGameHour;

			// Emptied HERE so every count below starts from zero, including in a
			// configuration where BeginPlay decides to log something. A count is
			// only evidence if the thing it counts could not have been recorded
			// before the block started.
			GameMode->ClearTerminalAuditLog();

			return true;
		}
	};
}

// ===========================================================================
// THE DAWN GATE — a win has to mean a survivor was there.
//
// Three blocks, and the third is what makes the first two mean anything.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDawnGateRequiresASurvivorTest,
	"NightWithGrandpa.GNDawnGate.WinRequiresALivePlayerInsideTheWorld",
	GNDawnGateTestPrivate::GNDawnGateTestFlags)

bool FGNDawnGateRequiresASurvivorTest::RunTest(const FString& Parameters)
{
	using namespace GNDawnGateTestPrivate;

	// -----------------------------------------------------------------------
	// BLOCK A — the measured defect, reproduced at its measured height.
	//
	// A real, live, latched player pawn at z = -427516. Not dead, not null,
	// just 4.3 km below the world. This is the state the 2026-10-04 receipt
	// was in when it wrote `state=Win event=OnNightSurvived`.
	//
	// ⛔ AND AN HONEST LIMITATION, STATED RATHER THAN HIDDEN: the pawn is
	// PLACED at that height, it does not PHYSICALLY FALL there. Only the game
	// mode's Tick is driven (FGNGameModeTestAccessor::Tick), never
	// UWorld::Tick, so the CharacterMovementComponent never runs and the pawn
	// does not move. Simulating the fall instead would couple this contract to
	// frame rate and gravity, and would test the movement component rather than
	// the gate.
	//
	// That is not a gap, because the gate reads GetActorLocation() ONCE, at
	// dawn: what it must reject is the STATE at that moment, and this block
	// presents exactly the state the receipt was in at that moment. The fall
	// itself is a different lane's subject (GNVerbDriver's floor guard, which is
	// what allowed the pawn to get here in the first place).
	// -----------------------------------------------------------------------
	{
		FScopedDawnGateWorld World(*this);
		if (!World.Build())
		{
			return World.Skip(World.UnusableReason());
		}

		AGNCharacter* const Pawn = World.SpawnAndLatch(MeasuredFallZ);
		if (Pawn == nullptr)
		{
			return World.Skip(TEXT("SpawnActor<AGNCharacter> returned null, so the gate's "
				"below-floor branch cannot be exercised."));
		}

		// The precondition, asserted so the block cannot pass for the wrong
		// reason: a null pawn would fail the very same assertions this block
		// makes, by the NoPlayerPawn branch instead of the below-floor branch.
		// Without this line, Block A and Block B would be indistinguishable.
		TestEqual(TEXT("PRECONDITION: the pawn is latched, so it is Block A and not Block B"),
			World.GameMode->GetPlayerCharacter() == Pawn, true);
		TestFalse(TEXT("PRECONDITION: the pawn is alive, so the gate cannot be passing because it is dead"),
			Pawn->IsDead());
		TestEqual(TEXT("PRECONDITION: and it really is 4.3 km below the world, at the measured Z"),
			Pawn->GetActorLocation().Z, MeasuredFallZ, 1.0);

		World.TickTheNight();

		// ---- THE LOAD-BEARING ASSERTION ----
		// OLD CODE: Win.  NEW CODE: Lose.
		TestEqual(TEXT("a night that reaches 6:00 with the player 4.3 km below the world is NOT a win"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));

		TestEqual(TEXT("and no win line exists at all — the exact receipt this gate exists to prevent"),
			World.Count(StateWinToken), 0);

		TestEqual(TEXT("the loss is recorded exactly once, through the audited ResolveLose"),
			World.Count(StateLoseToken), 1);

		// The CAUSE, on its own greppable line, and separately from the result.
		TestEqual(TEXT("and the gate says why, in a reason token no result line carries"),
			World.Count(ReasonBelowFloorToken), 1);

		TestEqual(TEXT("the night's result reads as caught, not survived"),
			OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::Caught));

		// The night must actually END. A gate that merely declined would leave
		// CurrentGameHour >= 6.0 forever and re-evaluate every frame; this is
		// what proves the gate resolves the night rather than stalling it.
		TestTrue(TEXT("and the night is over — the gate resolves rather than declining and re-firing per frame"),
			World.GameMode->IsNightOver());
	}

	// -----------------------------------------------------------------------
	// BLOCK B — no player pawn at all. The "empty world wins" case, which is
	// the shape the project has already been fooled by twice.
	//
	// Nothing is spawned and nothing is latched. This used to be byte-for-byte
	// the world GNTerminalStateTests.cpp's FScopedTerminalWorld builds; that
	// fixture now spawns its own required pawn (GNTerminalStateTests.cpp:836-897),
	// so this block is the only place the no-player case is exercised.
	// -----------------------------------------------------------------------
	{
		FScopedDawnGateWorld World(*this);
		if (!World.Build())
		{
			return World.Skip(World.UnusableReason());
		}

		TestEqual(TEXT("PRECONDITION: this world genuinely has no player pawn, which is the subject"),
			World.GameMode->GetPlayerCharacter() == nullptr, true);

		World.TickTheNight();

		// ---- ALSO LOAD-BEARING ----
		// OLD CODE: Win.  NEW CODE: Lose.
		TestEqual(TEXT("a night that reaches 6:00 in a world with no player is NOT a win"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));

		TestEqual(TEXT("and no win line exists at all"),
			World.Count(StateWinToken), 0);

		TestEqual(TEXT("the loss is recorded exactly once"),
			World.Count(StateLoseToken), 1);

		TestEqual(TEXT("and the gate names the missing player specifically, not the floor"),
			World.Count(ReasonNoPlayerToken), 1);

		TestTrue(TEXT("and the night is over rather than stalled"),
			World.GameMode->IsNightOver());
	}

	// -----------------------------------------------------------------------
	// BLOCK C — THE POSITIVE CONTROL. A live player, inside the world, at the
	// park's authored PlayerStart height. This night IS won.
	//
	// This is the block that stops A and B from being satisfiable by a gate
	// that simply refuses everything. It is asserted as hard as they are.
	// -----------------------------------------------------------------------
	{
		FScopedDawnGateWorld World(*this);
		if (!World.Build())
		{
			return World.Skip(World.UnusableReason());
		}

		AGNCharacter* const Pawn = World.SpawnAndLatch(AuthoredStartZ);
		if (Pawn == nullptr)
		{
			return World.Skip(TEXT("SpawnActor<AGNCharacter> returned null, so an earned win "
				"cannot be shown — which would leave Blocks A and B satisfiable by a gate "
				"that never permits a win."));
		}

		World.TickTheNight();

		// THE ANTI-VACUITY ASSERTION. If this fails, the gate is refusing every
		// night and the game is unwinnable — which is a different shipped defect,
		// and one that A and B would both happily hide.
		TestEqual(TEXT("CONTROL: a live player at the authored PlayerStart height DOES win the night"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));

		TestEqual(TEXT("CONTROL: exactly one win line, so the gate did not also log a loss"),
			World.Count(StateWinToken), 1);

		TestEqual(TEXT("CONTROL: and no loss line, so the gate is not refusing-and-also-winning"),
			World.Count(StateLoseToken), 0);

		// The earned win keeps the ORIGINAL trigger. An existing green
		// assertion in GNTerminalStateTests.cpp:1687 requires the literal
		// "trigger=dawn_timer" on the win line, and the gate must not have
		// changed that contract for a night that genuinely was survived.
		TestEqual(TEXT("CONTROL: an earned win still carries trigger=dawn_timer, unchanged"),
			World.Count(EarnedWinTriggerToken), 1);

		TestEqual(TEXT("CONTROL: the night's result reads as survived"),
			OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::Survived));
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS