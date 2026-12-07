// Night with Grandpa — automation tests for the night loop's terminal states.
//
// THIS FILE WAS REWRITTEN FROM SCRATCH, AND THAT IS A FACT ABOUT ITS HISTORY
// ----------------------------------------------------------------------
// The previous copy was destroyed by a scripted-edit accident: 'G' was
// replaced with 'a' and 'F' with 'G' throughout, which mangled 409 + 251 tokens
// and destroyed the two things this file most depends on — the names it calls
// (FOutputDevice became GOutputDevice, AGrandpaNightGameMode became
// AarandpaNightaameMode, TestFalse became TestGalse) and the log tokens it
// asserts on ("OnNightFailed" became "OnNightGailed", "FORMAT" became
// "GORMAT"). There is no git history, no backup and no shadow copy, so it was
// reconstructed from the mangled-but-readable text plus the real code
// (GrandpaNightGameMode.h/.cpp, which is the authority and was untouched).
//
// FIVE DEFECTS THE RECONSTRUCTION FIXED, each commented at its call site:
//   1. Dump() and Reset() were each defined TWICE in the log sink, which is a
//      compile error (a redefinition inside one class).
//   2. CountContainingExact() used FString::Contains, whose second parameter
//      defaults to ESearchCase::IgnoreCase (UnrealString.h.inl:1177). An
//      "exact-case" helper that is silently case-insensitive makes every
//      exact-case assertion in the file vacuous. It now passes
//      ESearchCase::CaseSensitive explicitly.
//   3. The state= tokens were raw substrings, and a refusal line prints
//      `current_state=Jumpscare`, which CONTAINS `state=Jumpscare`. Any test
//      that entered a beat twice and then counted `state=Jumpscare` over-counted
//      by exactly the number of refusals — and the idempotency test enters the
//      beat twice on purpose. The tokens now carry a leading space, which the
//      real line has ("... night terminal state=Win ...") and the refusal line
//      does not ("... current_state=Win ...").
//   4. The hand-off test asserted GetTerminalState() == Death immediately after
//      the hand-off AND then == Lose. Those cannot both be true, and Lose is
//      what the code actually leaves behind: CommitDeath sets Death, then calls
//      ResolveLose, which overwrites it inside the same call chain
//      (GrandpaNightGameMode.cpp:1885-1936). Death is only observable from inside
//      OnDeathCommitted and in the log line, which is exactly what the enum's
//      own comment says (GrandpaNightGameMode.h:56-63).
//   5. A frame count was compared with a four-argument TestEqual
//      (Frames, 60, 1). There is no four-argument INTEGER TestEqual — only the
//      float and double overloads carry a Tolerance (AutomationTest.h:2124 vs
//      :2127-2128) — so that line could not compile. It is a TestTrue over a
//      +/-1 window now, with the reason at the call site.
//
//   A sixth thing was simply absent rather than wrong, and is called out where
//   it matters: the jumpscare's reachability evidence (dist_to_threat /
//   attack_distance) is written on a SECOND line, not the state line, so the
//   two are now searched for with two different tokens.
//
// WHAT THIS FILE COVERS
// ---------------------
// OUTCOME #5 ("timer to dawn; jumpscare/death; win/lose") has five properties
// that can each be false while the code still looks right, and each gets a test
// that fails if it is false:
//
//   1. REACHABILITY  — every terminal beat is reachable from a game mode that
//                      was constructed and begun play in a real UWorld, and each
//                      writes a line that names the state, the trigger, the
//                      elapsed night time and the outcome.
//   2. IDEMPOTENCY   — the state machine CAN be re-entered (NotifyPlayerDied is
//                      reached from two places in the same frame, GNCharacter.cpp
//                      :2349 via TriggerDeath and GNThreat.cpp:1650-1676), so entering
//                      each terminal state three times must produce exactly one
//                      transition and logged refusals for the rest.
//   3. MUTUAL EXCLUSION — a win and a loss are mutually exclusive and a second
//                      attempt at either is refused, from either direction.
//   4. THE DAWN TIMER — reaches exactly one win however the frames land, and is
//                      TIME based rather than frame-count based.
//   5. THE JUMPSCAR HAND-OFF — the beat has a real duration and lands in death,
//                      not in a state that merely looks terminal.
//
// WHY THE LOG LINES ARE ASSERTED AND NOT JUST MENTIONED
// The PIE harness reads the night's outcome out of Saved/Logs by string match,
// not by calling anything: `_staging/build/verify_loop.py:1505-1506` counts a
// night as won by `"OnNightSurvived" in l or "night survived" in l.lower()` and
// as lost by `"OnNightFailed" in l or "night failed" in l.lower()`. That is a
// FORMAT contract with a live consumer, and a format nobody asserts is a format
// that breaks silently the first time somebody tidies a log message. So the
// tokens are asserted here, by capturing the real log through a real
// FOutputDevice rather than by re-deriving the string from the same constants
// the implementation uses — a test that rebuilt the expected line out of the
// same literals would agree with a broken format, because both sides would move
// together.
//
// The two halves are NOT interchangeable, and that is the whole trap:
//   * "night survived" is tested against `l.lower()`, so the prose must be lower
//     case. The event name alone cannot satisfy it — "OnNightSurvived".lower()
//     is "onnightsurvived", which contains no space.
//   * the test is a RAW substring on the line. It is NOT LogCursor.has(), which
//     is the whitespace-insensitive one (verify_loop.py:286-289 and :323-324);
//     S21 does not use it. So the prose must be separated by a single space,
//     not a tab and not an underscore.
//
// ⛔ WHAT S21 CANNOT SEE, recorded here so the next reader does not have to
// rediscover it. S21 runs inside the "jumpscare_and_death" PIE session
// (verify_loop.py:2596-2599), in which the player is KILLED — so a win cannot
// occur there and `survived_lines` will read 0 no matter what the C++ does. The
// win line is only observable in the later "dawn_and_win" session. S21 also
// returns FAIL unconditionally at :1507 rather than conditionally, so it cannot
// be flipped to PASS from C++ at all; what this file can do, and does, is
// guarantee that both tokens exist in the format the stage greps for, so that
// fixing the harness is a one-line change rather than an archaeology exercise.
//
// THE TWO OBSERVATION CHANNELS, AND WHICH CLAIM USES WHICH
// --------------------------------------------------------
// Every assertion in this file used to read the process log through FGNLogSink.
// That did not work, and it did not work for a reason nobody had measured: the
// device was BUFFERED. FOutputDevice::CanBeUsedOnMultipleThreads returns false
// (OutputDevice.h:209-212), so FOutputDeviceRedirectorState::AddOutputDevice
// filed FGNLogSink among the buffered devices, and the engine runs a dedicated
// primary thread (LaunchEngineLoop.cpp:2803) which is therefore NOT the
// thread this file logs from. Every line was queued (OutputDeviceRedirector.cpp
// :863) and delivered on that worker thread at a moment the test did not
// control, so the capture was always a PREFIX of the run, cut wherever the last
// drain happened to fall.
//
// The signature was unmistakable and completely misleading: lines logged early
// in a block were present, lines logged immediately before the assertion that
// read them were not, and Saved\Logs had every one of them because the file
// device is buffered too and nobody ever removes it. Twenty errors reading
// "state=Win is written exactly once ... but it was 0", and fifteen more
// "expected a line, got an empty string", all pointing at production.
//
// ⛔ FGNLogSink NOW OVERRIDES CanBeUsedOnMultipleThreads TO RETURN TRUE, which
// puts it in the unbuffered set and makes every line arrive synchronously, on
// the thread that logged it, in order. The full derivation is on that override
// and it is not a matter of taste. The two claims below are asserted again.
//
// AGrandpaNightGameMode ALSO records the SAME lines in memory, on the object
// that produced them, with byte-identical text (GrandpaNightGameMode.h:1162-1173)
// — and that ledger was added because the sink was believed dead. It is not
// dead, but it is a genuinely different observation and it is kept: the game is
// observed two ways, and each claim goes to the channel that can actually answer
// it:
//
//   "HOW MANY times did this happen?"  ->  the AUDIT LEDGER. Counts, always run.
//        Read through CountTerminalAuditContaining, which is CASE-SENSITIVE
//        (GrandpaNightGameMode.cpp:3540 passes ESearchCase::CaseSensitive
//        explicitly — FString::Contains defaults to IgnoreCase, and a helper that
//        looks exact but is not has already caused one false pass in this project).
//
//   "What FIELDS did the line carry?"  ->  the LOG SINK, GATED. Asserted whenever
//        the sink is alive; when it is not, RequireLogShape registers a
//        "CONTRACT NOT EXERCISED (this is not a pass):" warning naming the claim.
//        Never silently dropped, never counted as a pass.
//
// WHY THE SPLIT IS THE RIGHT SHAPE AND NOT A COMPROMISE. The ledger can count
// but cannot hand a line back — the game mode's public surface is deliberately
// exactly three functions (count, clear, is-live), because a test needs to COUNT
// and to CLEAR, never to rewrite or re-read the ledger. So per-line field claims
// have exactly one possible channel, and that channel is the one the harness can
// switch off. The right response to "the harness took my channel away" is to say
// so once, loudly, per claim — not to delete the contract and not to fail the
// suite over a property of the runner.
//
// Dead-channel discipline, applied to both: one named error for a dead LEDGER
// (an object on the object under test has no configuration in which it is
// empty), one warning for a dead SINK (a device the engine is free to stop
// dispatching to, and a format claim is worth a warning rather than a failure).
// Never N counts of 0 presented as N game defects. And the exception both of
// them now share, for the one block whose subject is that nothing is written:
// that block says so up front (bExpectTransitions) and proves the channel live
// with a positive control instead.
//
// THE WORLD: DEFERRED / SYNTHESISED, AND SAID SO
// These tests do not use PIE, a loaded level, or UWorld::SetGameMode. Each gets
// a throwaway UWorld built the way Epic's own harness builds one
// (Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93
// and :13-30), and each spawns AGrandpaNightGameMode directly into it.
//
// WHY NOT UWorld::SetGameMode(GURL()): that path is AGameModeBase::InitGame,
// which spawns an AGameSession (Engine/Source/Runtime/Engine/Private/
// GameModeBase.cpp:82-92) and then walks into session registration and
// ProcessAutoLogin (:99-102). A synthesized world has no UGameInstance, so that
// is a second and much larger thing to stand up in order to test five boolean
// transitions. Spawning the game mode directly is sufficient and total, with
// one caveat recorded at the fixture: AGameModeBase::PreInitializeComponents
// (GameModeBase.cpp:116-144) DOES run on a spawn into an initialized world, and
// it spawns an AGameStateBase and a network manager. That is harmless here —
// UWorld::CreateWorld -> InitializeNewWorld has already spawned the
// AWorldSettings it reads (World.cpp:2260) — and it is the reason a game mode
// spawned into one of these worlds has a GameState and nothing else.
//
// CONSEQUENCE, STATED PLAINLY: these tests prove the game mode's own state
// machine. They do NOT prove the AI reaches Attack, because a synthesized world
// has no navmesh and no placed BP_Threat — see the navmesh note in the summary
// that accompanied this file. Reachability of the DEATH PATH from gameplay is
// S13_THREAT_NAV and S19's job, in PIE, with a navmesh.
//
// TEST MACRO AND FLAGS, QUOTED FROM THE INSTALLED UE 5.9 HEADER
// ------------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4773-4778
//
//     #define IMPLEMENT_SIMPLE_AUTOMATION_TEST( TClass, PrettyName, TFlags ) \
//         IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE(TClass, FAutomationTestBase, \
//             PrettyName, TFlags, __FILE__, __LINE__) \
//         namespace { TClass TClass##AutomationTestInstance( TEXT(#TClass) ); }
//
// …which expands through the macro at :4595-4608. That one carries the two
// static_asserts that decide the flag choice below:
//
//   :4601  static_assert(!!((TFlags) & EAutomationTestFlags_ApplicationContextMask),
//              "AutomationTest has no application flag. It shouldn't run.")
//   :4602-4608  static_assert( one of exactly-one-of
//              SmokeFilter | EngineFilter | ProductFilter | PerfFilter |
//              StressFilter | NegativeFilter, from EAutomationTestFlags_FilterMask )
//
// and the masks themselves, quoted:
//
//   :151  EAutomationTestFlags_ApplicationContextMask = EditorContext |
//              ClientContext | ServerContext | CommandletContext | ProgramContext
//   :156  EAutomationTestFlags_FilterMask = SmokeFilter | EngineFilter |
//              ProductFilter | PerfFilter | StressFilter | NegativeFilter
//   :90-147  the flag enum; the two values used here are EditorContext (:94) =
//            0x00000001 and ProductFilter (:140) = 0x04000000
//
// ProductFilter, not EngineFilter, because these assert a PROJECT design
// decision rather than engine behaviour — the same call GNAudioDirectorTests.cpp
// and GNNThreatCollisionTests.cpp make. EditorContext | CommandletContext
// because nothing here needs a game window or a LocalPlayer. It does NOT set
// NonNullRHI (:106), so the file stays runnable under a null-RHI commandlet;
// nothing below touches the RHI.
//
// The whole body is inside `#if WITH_DEV_AUTOMATION_TESTS`, because
// IMPLEMENT_SIMPLE_AUTOMATION_TEST is only defined `#if WITH_AUTOMATION_WORKER`
// (AutomationTest.h:4772-4773) and a macro that does not exist cannot be
// skipped with #if. The mangled copy's `#endif` was present but this is
// re-checked on every rewrite because its absence is a silent cascade failure
// rather than a diagnostic.
//
// NO Build.cs CHANGE IS REQUIRED. GrandpaNight.Build.cs:93 puts the flat module
// root on the include path (PublicIncludePaths.Add("GrandpaNight")), which is
// why this file writes "GrandpaNightGameMode.h" and not
// "../GrandpaNightGameMode.h" — the argument is at length in
// GNNitMathTests.cpp:27-39. Everything included below is Core, CoreUObject or
// Engine, all already PUBLIC dependencies (Build.cs:14-16).
//
// EXECUTED, AND GREEN — THIS BLOCK USED TO SAY "NOT YET EXECUTED" (RV20-F5).
// The 2026-11-23 `-nullrhi` run records a Success verdict for all five tests in
// this file: _staging/testrun_w300final_nullrhi.log.copy:5331 (DawnTimer),
// :5382 (IdempotentUnderReentry), :5415 (JumpscareHasADuration), :5510
// (ReachabilityAndLogFormat), :5593 (WinAndLoseAreMutuallyExclusive). So both
// former UNVERIFIED items are settled: the file compiles, and a synthesized
// EWorldType::Game world DOES yield a usable game mode in this configuration.
// The suite command is `_staging/run_suite.ps1`; the filter it passes is
// `GrandpaNight+NightWithGrandpa`.
// ⚠ What is still not covered: the SAME fixture's behaviour in a CLIENT or
// SERVER context is unexercised (the flags below deliberately do not include
// them), and a skipped runner (`IsUsable() == false`) still reports a warning
// rather than a failure — by design, so a dead fixture is visible as a warning
// and not as five invented game defects.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// "GrandpaNightGameMode.h" resolves against GrandpaNight.Build.cs:32 (file header).
#include "GrandpaNightGameMode.h"

// AGNCharacter, for the player pawn the constructor spawns and latches.
//
// ⛔ A real include, NOT a forward declaration, and not optional.
// GrandpaNightGameMode.h:19 declares `class AGNCharacter;` and stops there, so
// the pointer type alone compiles -- and then World->SpawnActor<AGNCharacter>
// needs the COMPLETE type to construct the actor, and
// PlayerPawn->SetActorLocation needs it to call through. A forward declaration
// would produce a C2027-ish "incomplete type" deep in the template rather than
// at the include, which is a much worse place to find it. This is the same
// include the dawn-gate fixture uses for the same spawn
// (Tests/GNDawnGateTests.cpp, `#include "Character/GNCharacter.h"`), and the
// path resolves against GrandpaNight.Build.cs:32 the same way.
#include "Character/GNCharacter.h"

// The friended test-only accessor. FGNGameModeTestAccessor::Tick reaches the
// protected AGrandpaNightGameMode::Tick override. The reconstructed copy of this
// file called GameMode->Tick() directly, which does not compile: Tick is
// declared in the class's protected section (GrandpaNightGameMode.h:602) behind
// the WITH_DEV_AUTOMATION_TESTS friend. See Tests/GNTestAccessors.h for why the
// alternative — making Tick public — is not on the table.
#include "Tests/GNTestAccessors.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/CriticalSection.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/ScopeLock.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNTerminalStateTestPrivate
{
	// Quoted in the file header. Exactly one filter (ProductFilter,
	// AutomationTest.h:156), at least one application context (:151).
	static constexpr EAutomationTestFlags GNTerminalTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::CommandletContext | EAutomationTestFlags::ProductFilter;

	/**
	 * Captures this module's log lines so a test can assert on what was actually
	 * written, rather than on what the code was supposed to write.
	 *
	 * WHY THIS IS AN FOutputDevice AND NOT A STRING BUILT FROM THE SAME CONSTANTS
	 * The whole point of the log format is that an external process — the PIE
	 * harness — reads it by substring. A test that rebuilt the expected line out
	 * of the same literals the implementation uses would agree with a broken
	 * format, because both sides would move together. This captures the bytes
	 * that reached the log, so a rename of the log category, a stray tab between
	 * "night" and "failed", or a dropped "OnNightFailed" all fail here.
	 *
	 * MECHANICS, from the installed UE 5.9 source (E:\fortnite\UE_5.9):
	 *   * FOutputDeviceRedirector::Get() — Misc/OutputDeviceRedirector.h:63,
	 *     `static CORE_API FOutputDeviceRedirector* Get()`. Preferred over the
	 *     `GLog` macro (CoreGlobals.h:95, `#define GLog GetGlobalLogSingleton()`)
	 *     because it is the typed accessor.
	 *   * AddOutputDevice / RemoveOutputDevice — :70 and :77, both CORE_API.
	 *   * FOutputDevice::Serialize is the ONLY pure virtual
	 *     (Misc/OutputDevice.h:150), so it is the one implemented here. That is
	 *     sufficient even though UE_LOG funnels through the record overload:
	 *     FOutputDeviceRedirector::SerializeRecord broadcasts SerializeRecord to
	 *     each unbuffered device, and the default FOutputDevice::SerializeRecord
	 *     formats the record and calls Serialize(*Text, Verbosity, Category).
	 *
	 * THREADING: Lines IS guarded, and that is new. Being unbuffered (see
	 * CanBeUsedOnMultipleThreads below) is exactly the promise that the engine
	 * will hand this device every line, on whichever thread logged it, with no
	 * serialisation of its own — so the guard is the price of the promise and
	 * not a separate worry. It is taken only on ADMITTED lines, after the
	 * category/marker test, so it costs nothing on the rest of the process's log
	 * traffic; the readers take it once each.
	 *
	 * ⚠ NO VERBOSITY FILTER, DELIBERATELY. The beat path logs its skipped
	 * presentation halves as Warning ("no PlayerController", "no UGameInstance",
	 * "no APlayerCameraManager"), and those lines are part of what a headless
	 * run produces. Filtering them out would hide the fact that a headless
	 * world has no camera and no audio, which is a thing a reader of this
	 * report needs to know.
	 *
	 * ⚠ THE SINK IS PROCESS-WIDE, NOT PER-TEST. FOutputDeviceRedirector is a
	 * global, so every LogGNLog line written anywhere in this process while the
	 * sink is attached is captured. Automation tests run sequentially on one
	 * thread, so nothing can interleave inside a single RunTest body — but the
	 * counts below are "lines in this capture", not "lines this test caused",
	 * and every token they search for is one only this file's code emits.
	 */
	struct FGNLogSink : public FOutputDevice
	{
		/**
		 * The literal every LogGNLog line carries, as a named constant rather than
		 * a string typed at each call site. It is the project's own greppable
		 * marker: every UE_LOG in GNNitCalibration.cpp, GrandpaNightGameMode.cpp
		 * and GNAudioDirector.cpp opens with "[GNLog] ", and _staging's
		 * verify_loop.py matches on that same text. Keying the capture on it makes
		 * this fixture depend on the SHIPPED LOG FORMAT — which is the thing these
		 * tests are actually about — rather than on an FName comparison that is
		 * one rename away from silently capturing nothing.
		 */
		static const TCHAR* GNLogMarker()
		{
			return TEXT("[GNLog]");
		}

		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
		{
			// The category is compared as a literal rather than via
			// LogGNLog.GetCategoryName() (Logging/LogCategory.h:53, which returns
			// an FLogCategoryName, not an FName) to keep the assertion on the
			// name the DECLARE_LOG_CATEGORY_EXTERN macro at GNAudioDirector.h:193
			// actually produces. If the category is ever renamed this filter stops
			// matching — which is why the marker test below exists: it catches the
			// case where the CATEGORY stops matching but the shipped format has not
			// changed, so the capture cannot go quietly empty.
			//
			// ⛔ THE MARKER IS A SECOND, INDEPENDENT ADMISSION TEST, ADDED
			// 2026-09-28, AND IT IS NOT REDUNDANT. In the first run of this suite
			// every single log assertion in this file reported 0 — "state=Win is
			// written exactly once ... but it was 0", "writes exactly one win
			// line ... but it was 0", "the night is won ... but it was 0" — while
			// the log FILE for the same run plainly contained
			//
			//   [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived
			//   night_hours=6.000 elapsed_s=60.000 event=OnNightSurvived
			//
			// So the lines reached the process, the state assertions that do not
			// read the log passed, and only the log-reading ones failed. That
			// pattern says the CAPTURE was empty, not that the game misbehaved —
			// and twenty identical "expected 1, was 0" errors pointing at the game
			// is the single most misleading thing a broken fixture can produce.
			// Admitting on EITHER the category name OR the shipped marker means the
			// capture survives a category rename, and VerifyCaptureIsLive() below
			// turns a still-empty capture into one honest diagnostic instead of
			// twenty.
			if (Category == FName(TEXT("LogGNLog")) || FString(V).Contains(GNLogMarker()))
			{
				// Locked, and only here. The admission test above touches nothing
				// shared, so the whole process's log traffic pays nothing for it.
				FScopeLock Lock(&LinesCS);
				Lines.Add(FString(V));
			}
		}

		/**
		 * ⛔ MAKE THE DEVICE UNBUFFERED. THIS ONE OVERRIDE IS THE FIX FOR FIFTEEN
		 * ASSERTION ERRORS THAT ALL READ LIKE GAME DEFECTS AND NONE OF THEM WERE.
		 *
		 * FOutputDevice::CanBeUsedOnMultipleThreads returns false
		 * (OutputDevice.h:209-212), so a device that does not override it is filed
		 * as BUFFERED by FOutputDeviceRedirectorState::AddOutputDevice, which
		 * routes it to BufferedOutputDevices rather than UnbufferedOutputDevices
		 * (the `if (OutputDevice->CanBeUsedOnMultipleThreads())` branch). And
		 * "buffered" is not a performance detail, it changes WHERE the line is
		 * delivered and WHEN.
		 *
		 * The chain, from the installed UE 5.9 source:
		 *
		 *   1. LaunchEngineLoop.cpp:2803 calls
		 *      `GLog->TryStartDedicatedPrimaryThread()` unless -NoLogThread, and
		 *      FOutputDeviceRedirectorState::ThreadLoop makes THAT worker thread
		 *      the primary one (OutputDeviceRedirector.cpp:489,
		 *      `PrimaryThreadId.store(ThreadId)`). PrimaryThreadId is initialised
		 *      at :182 to whoever constructed the redirector, i.e. the game
		 *      thread — so after engine init the game thread is NOT primary.
		 *   2. A UE_LOG on the automation thread therefore runs
		 *      FOutputDeviceRedirector::SerializeRecord (:824). Its synchronous
		 *      broadcast goes to UnbufferedOutputDevices (:833) — which excludes
		 *      this sink — and its buffered broadcast is gated on
		 *      `State->IsPrimaryThread(ThreadId)` (:845), which is FALSE.
		 *   3. So the record falls through to `State->BufferedItems.Enqueue(Record)`
		 *      (:863) and is delivered to this device later, ON THE WORKER THREAD,
		 *      at a moment the test does not control.
		 *
		 * BroadcastTo (:240-256) filters on the panic thread and nothing else, so
		 * an UNBUFFERED device is invoked synchronously on the logging thread, in
		 * emission order, every time. That is the whole contract this fixture
		 * needs and the only reason the count of "what was in the capture at the
		 * moment I asked" is worth anything.
		 *
		 * WHY THIS LOOKED LIKE A GAME DEFECT, AND WHY IT WAS NOT. With a
		 * truncated capture the pattern is: a line logged EARLY in a block is
		 * present, because the engine logged a great deal after it and the worker
		 * eventually drained; a line logged LAST, immediately before the
		 * assertion that reads it, is absent, because nothing has woken the
		 * worker in between. That is why ` state=Jumpscare` and
		 * `night beat jumpscare duration=` were captured and ` state=Death`,
		 * ` state=Lose`, ` state=Win` and `night terminal refused` were not, in
		 * the same world and the same sink lifetime. Fifteen assertions read
		 * "expected a line, got an empty string" and every one of them pointed
		 * at production.
		 *
		 * ⛔ AND IT EXPLAINS WHY Saved\Logs HAS EVERY LINE. FOutputDeviceFile is
		 * ALSO buffered (it overrides CanBeUsedOnAnyThread at OutputDeviceFile.h
		 * :152, not CanBeUsedOnMultipleThreads, so it lands in the same buffered
		 * array) — but nobody ever removes it, so the worker keeps draining the
		 * queue long after this test's body has finished and the file ends up
		 * complete and in order. The file is the whole run; the sink was only
		 * ever a prefix of it, cut wherever the last drain happened to fall. The
		 * two channels disagreed about the game, and neither of them was wrong
		 * about what the game did.
		 *
		 * ⛔ FOutputDeviceRedirector::Flush() IS NOT THE ALTERNATIVE AND WAS
		 * CHECKED BEFORE CHOSEN. It is a silent no-op unless the CALLING thread
		 * holds the primary lock (:957-960, `if (FOutputDevicesPrimaryScopeLock
		 * Lock(*State); Lock.IsLocked())`), and by step 1 above the automation
		 * thread does not. A barrier that cannot be taken from here is not a
		 * barrier.
		 *
		 * The engine's own automation log device makes itself unbuffered with
		 * this exact override and this exact reasoning — see
		 * AutomationTest.h:1470-1472, "Make it unbuffered by returning true",
		 * and again at :1521-1523 (UE 5.9 lines; the 5.8.3 pair cited here was
		 * :1342-1350 and :1393-1401).
		 */
		virtual bool CanBeUsedOnMultipleThreads() const override
		{
			return true;
		}

		/** How many lines the capture holds. Zero is a broken fixture, never a
		 *  passing test — see VerifyCaptureIsLive. */
		int32 NumCaptured() const
		{
			FScopeLock Lock(&LinesCS);
			return Lines.Num();
		}

		/** Drop the capture. Defined ONCE. */
		void Reset()
		{
			FScopeLock Lock(&LinesCS);
			Lines.Reset();
		}

		/**
		 * A lower-casing substring count used to live here as `CountContaining`,
		 * and it was DELETED rather than kept (RV20-F10): zero call sites remained
		 * — the prose counts go through CountAudit/the ledger and the only sink
		 * count is CountContainingExact — and its case-folding behaviour is the
		 * exact trap this file's header documents. An unused WEAKER alternative
		 * next to the strict helper is an invitation for a future test to call the
		 * helper that cannot fail. CountContainingExact below is the one helper.
		 */

		/**
		 * Same test with the needle's casing PRESERVED, for the event names.
		 *
		 * ESearchCase::CaseSensitive is passed EXPLICITLY, and that is the whole
		 * point of the function. FString::Contains' second parameter defaults to
		 * ESearchCase::IgnoreCase (UnrealString.h.inl:1177), so a helper that
		 * relies on the default is a case-insensitive helper wearing an
		 * "Exact" name — which makes every exact-case assertion written against
		 * it vacuous, and vacuous assertions are the one failure mode a test
		 * suite cannot detect in itself.
		 *
		 * ⛔ INDEXED, NOT RANGE-FOR, AND THAT IS A BUG FIX. This used to be
		 * `for (const FString& Line : Lines)`, and it tripped an engine ensure
		 * every run:
		 *
		 *     Ensure condition failed: !CurrentNum || CurrentNum[0] == InitialNum
		 *     [File:...Containers/Array.h] [Line: 375]
		 *     Array has changed during ranged-for iteration!
		 *     [Callstack] TCheckedPointerIterator<FString const,int,0>::UEOpEquals
		 *     [Callstack] FGNLogSink::CountContainingExact()  GNTerminalStateTests.cpp:330
		 *
		 * The check at Array.h:375 compares the address of the array's FIRST
		 * ELEMENT against the address captured when the loop started. A TArray
		 * that appends reallocates, the first element moves, and the comparison
		 * fails — so the ensure fires whenever a log line arrives mid-count.
		 *
		 * WHY A LINE ARRIVES MID-COUNT IS NOT A MYSTERY AND NOT THREADING. These
		 * helpers run on the automation thread, but the FOutputDeviceRedirector
		 * broadcast that is delivering the line under test is itself what pushes
		 * new lines into this same array, and the framework's own reporting path
		 * (the LogAutomationController lines interleaved with these failures in
		 * the run log) re-enters the redirector. Whether the append lands between
		 * the loop's first compare and its last is down to which device in the
		 * broadcast list runs first on a given frame. The race is not the
		 * interesting part; the ARRAY REALLOCATION UNDER AN ITERATOR is, and that
		 * is undefined behaviour whether or not the append came from another
		 * thread.
		 *
		 * An index loop re-reads Lines.Num() and Lines[i] on every step, so it
		 * survives a reallocation: it simply does not see lines that arrive after
		 * it started, which is the honest semantics for "count what was in the
		 * capture at the moment I asked". FirstContaining below is written the
		 * same way for the same reason (and the old CountContaining helper that
		 * was also written this way is deleted — RV20-F10).
		 *
		 * ⛔ AND NOW THE LOCK MAKES THAT TRIVIALLY TRUE. The ensure described
		 * above is gone, because a reader holding LinesCS and the
		 * redirector-driven append both need it, so the array cannot move under
		 * this loop at all. The index form is kept rather than reverted to a range
		 * for, because it is what a reader of this function should expect to be
		 * able to reason about, and because the ensure it silenced is a real
		 * engine assert that somebody will read one day and ask about.
		 */
		int32 CountContainingExact(const TCHAR* Needle) const
		{
			FScopeLock Lock(&LinesCS);
			int32 Count = 0;
			for (int32 Index = 0; Index < Lines.Num(); ++Index)
			{
				if (Lines[Index].Contains(Needle, ESearchCase::CaseSensitive))
				{
					++Count;
				}
			}
			return Count;
		}

		/**
		 * The FIRST line containing Needle, case-insensitively, or an empty
		 * string. Exists so a test can assert on the CONTENT of one specific line
		 * rather than on the union of every line captured — asserting on the
		 * union would let a field present on the jumpscare line satisfy a claim
		 * about the loss line, which is exactly the kind of assertion that passes
		 * for the wrong reason.
		 */
		FString FirstContaining(const TCHAR* Needle) const
		{
			const FString LowerNeedle = FString(Needle).ToLower();
			// Indexed rather than range-for, and under the lock: see
			// CountContainingExact.
			FScopeLock Lock(&LinesCS);
			for (int32 Index = 0; Index < Lines.Num(); ++Index)
			{
				if (Lines[Index].ToLower().Contains(LowerNeedle, ESearchCase::CaseSensitive))
				{
					return Lines[Index];
				}
			}
			return FString();
		}

		/** RAII: attached for the lifetime of the fixture, always detached. */
		explicit FGNLogSink(bool bInAttach)
		{
			if (bInAttach)
			{
				if (FOutputDeviceRedirector* const Redirector = FOutputDeviceRedirector::Get())
				{
					Redirector->AddOutputDevice(this);
					bAttached = true;
				}
			}
		}

		~FGNLogSink()
		{
			if (bAttached)
			{
				if (FOutputDeviceRedirector* const Redirector = FOutputDeviceRedirector::Get())
				{
					Redirector->RemoveOutputDevice(this);
				}
			}
		}

		FGNLogSink(const FGNLogSink&) = delete;
		FGNLogSink& operator=(const FGNLogSink&) = delete;

	private:
		TArray<FString> Lines;

		/** Guards Lines. mutable because the readers above are const: taking a
		 *  lock is not a change to the capture, it is a read of it. */
		mutable FCriticalSection LinesCS;

		bool bAttached = false;
	};

	/**
	 * A throwaway UWorld plus one AGrandpaNightGameMode begun play inside it,
	 * plus a log sink — everything a terminal-state test needs, torn down in the
	 * right order.
	 *
	 * The world construction is transcribed from Epic's own headless pattern,
	 * Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93
	 * and :13-30:
	 *
	 *   :83  FWorldContext& WorldContext = GEngine->CreateNewWorldContext(EWorldType::Game);
	 *   :84  UWorld* Result = UWorld::CreateWorld(EWorldType::Game, false, WorldName, GetTransientPackage());
	 *   :86  Result->AddToRoot();
	 *   :87  WorldContext.SetCurrentWorld(Result);
	 *   :89  Result->InitializeActorsForPlay(FURL());
	 *
	 * UWorld::CreateWorld is World.cpp:2817, UWorld::InitializeActorsForPlay is
	 * World.h:3959, UWorld::DestroyWorld is World.h:3381,
	 * World->SpawnActor<T>(const FActorSpawnParameters& = ...) is World.h:3766.
	 *
	 * ORDERING DEVIATION FROM CQTEST, deliberate and matching
	 * GNNThreatCollisionTests.cpp:183-185: CQTest creates the world CONTEXT
	 * first, this creates the WORLD first. UWorld::CreateWorld is called with
	 * bInformEngineOfWorld = false, and with that flag it never touches a
	 * context (World.cpp:2817-2872 contains no CreateNewWorldContext and no
	 * SetCurrentWorld), so the only real constraint is that the context must
	 * exist before SetCurrentWorld. Creating the world first means a failure
	 * there leaves no context for this destructor to clean up.
	 *
	 * InitializeActorsForPlay is NOT optional, and the reason is mechanical:
	 * it sets bActorsInitialized = true, and AActor::PostActorConstruction is
	 * gated on `World->AreActorsInitialized()` (Actor.cpp:4453) before it can
	 * reach the dispatch at :4546. Without it the spawned game mode would have
	 * components and no BeginPlay — and this file's tests are about what
	 * BeginPlay leaves behind, so it has to have run. It also has a second
	 * consequence that is worth knowing rather than discovering: it is what
	 * makes AActor::PostActorConstruction call PreInitializeComponents, and
	 * AGameModeBase::PreInitializeComponents spawns an AGameStateBase and reads
	 * World->GetWorldSettings() (GameModeBase.cpp:116-144). Both are safe here
	 * because UWorld::CreateWorld -> InitializeNewWorld has already spawned the
	 * AWorldSettings (World.cpp:2260) — but the dependency is real, and a
	 * fixture that dropped InitializeActorsForPlay would fail to compile long
	 * before it failed to run.
	 *
	 * Teardown follows CQTest's order, including the AreActorsInitialized()
	 * guard on the RouteEndPlay sweep, and uses DestroyWorld(false) with
	 * bTriggerWorldDestroyCallbacks = false rather than CQTest's true: the
	 * callbacks broadcast to editor-side listeners and a unit test has no
	 * business reaching them.
	 *
	 * THE LOG SINK IS DETACHED BEFORE THE WORLD IS TORN DOWN, because the
	 * world's own teardown logs, and those lines are not this test's business.
	 */
	struct FScopedTerminalWorld
	{
		FScopedTerminalWorld(const TCHAR* InDebugName, FAutomationTestBase& InTest)
			: DebugName(InDebugName)
			, Test(InTest)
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

			// The line that was missing here too, and for the same reason as in the
			// three sibling fixtures. AActor::PostActorConstruction requires BOTH
			// gates: AreActorsInitialized() at Actor.cpp:4453 and, at the actual
			// dispatch (:4546), `World->HasBegunPlay()`. InitializeActorsForPlay sets
			// only bActorsInitialized (World.cpp:6022-6023), so the game mode below
			// would be spawned into a world that had never begun play. The tests in
			// this file drive Tick by hand, so most of them did not notice — but
			// anything that depends on what AGrandpaNightGameMode::BeginPlay leaves
			// behind was reading pre-BeginPlay state, silently. UWorld::SetBegunPlay
			// is public (World.h:1323) and sets exactly the flag read at :1326.
			World->SetBegunPlay(true);

			// Attached only once the world exists, so nothing is logged into a
			// sink whose fixture is half-built.
			//
			// Reset(new ...) and not Emplace: TUniquePtr in this engine version has
			// no variadic constructor. Core/Public/Templates/UniquePtr.h declares
			// the class with `T* Get()` and `void Reset(T* InPtr = nullptr)`, and
			// nothing else that would take a `new` expression.
			Sink.Reset(new FGNLogSink(true));

			// ⛔ CLEARED IMMEDIATELY AFTER ATTACHING, and this is load-bearing.
			// FOutputDeviceRedirector::AddOutputDevice does two extra things
			// beyond registering the device
			// (OutputDeviceRedirector.cpp:743-761): if State->bEnableBacklog is
			// set, it first flushes the buffered backlog and then calls
			// SerializeBacklog on the NEW device — i.e. a fresh sink is handed
			// every LogGNLog line the process has logged since the log started.
			// The flag defaults to `!IS_PROGRAM` (:191) and FEngineLoop disables
			// it in editor and game targets, so in practice this is a no-op —
			// but "in practice" is not a property a test may depend on, and the
			// counts below would silently include the whole editor session the
			// moment anything enabled the backlog. One Reset makes the capture
			// start at fixture setup under every configuration.
			Sink->Reset();

			// A raw pointer, not a TObjectPtr. A TObjectPtr is only an owning
			// handle when it is a UPROPERTY of a UObject; this is a plain stack
			// struct, so a TObjectPtr member here would be a strong-looking
			// reference the collector does not actually trace. The world's actor
			// list owns the game mode, and the fixture outlives every use of the
			// pointer.
		FActorSpawnParameters SpawnParams;
		SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

		// ⛔ A REAL UGameInstance, ATTACHED BEFORE THE GAME MODE IS SPAWNED.
		//
		// This is the fix for three failing tests, and the reason they failed was
		// never the game. UGNAudioDirector is a UGameInstanceSubsystem
		// (GNAudioDirector.h:538), and the game mode resolves it through
		// UGameplayStatics::GetGameInstance(this) (GameMode.cpp:924-952). A
		// synthesized world has no game instance, so every beat logged
		//   'audio director resolve FAILED reason=no-UGameInstance'
		//   'BEAT <name> skipped reason=no-UGNAudioDirector'
		// which is a statement about the TEST WORLD, not about the game. In a real
		// PIE session the same beat plays, and the log line proves the director
		// resolved by a different route entirely:
		//   'audio director up director=GNAudioDirector_0'
		//   'resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])'
		//
		// Two engine APIs make this possible, both verified in the UE 5.9 headers:
		//   UWorld::SetGameInstance   World.h:4382
		//   UGameInstance::Init       GameInstance.h:217
		// Init() is what creates the subsystem collection, so it has to run BEFORE
		// the game mode is spawned or the director's Initialize would not have
		// happened by the time BeginPlay resolves it.
		GameInstance = NewObject<UGameInstance>(GEngine);
		if (GameInstance != nullptr)
		{
			GameInstance->AddToRoot();

			// Init(), NOT InitializeStandalone().
			//
			// InitializeStandalone (GameInstance.cpp) does three things, and two
			// of them are wrong here: it calls CreateNewWorldContext itself, and
			// it UWorld::CreateWorld a dummy world, then SetCurrentWorld on it.
			// This fixture already owns a world and a context, so that would give
			// the game instance a SECOND context pointing at a dummy world, and
			// every later lookup would resolve against the wrong one. It also
			// needs an outer it can cast to UEngine — with the transient package
			// as outer it hard-crashes the editor with
			//   'Cast of Package /Engine/Transient to Engine failed'
			// (Casts.cpp:10), which is what happened on the first attempt.
			//
			// Init() alone is what creates the subsystem collection, which is the
			// entire point of this block: it is what makes the director's
			// Initialize run before the game mode's BeginPlay resolves it. Outer
			// is GEngine so GetEngine() works.
			GameInstance->Init();

			// SetCurrentWorld is what the fixture skipped above, and it is what
			// binds the game instance to THIS world rather than a dummy.
			if (WorldContext != nullptr)
			{
				WorldContext->OwningGameInstance = GameInstance;
			}
			World->SetGameInstance(GameInstance);
		}

		// A POSITIVE RealSecondsPerGameHour FOR EVERY TEST, and it comes from the
		// MEMBER DEFAULT (60.0f, GrandpaNightGameMode.h:416), not from this
		// fixture. The dawn tests assign their own rate explicitly; every other
		// terminal test inherits the default, so the clock advances instead of
		// silently never reaching 6:00. (RV20-F9: this block used to say "the
		// default in the fixture" supplied that value, which described a fallback
		// that no longer exists — see the next block.)
		GameMode = World->SpawnActor<AGrandpaNightGameMode>(SpawnParams);

		// NO clock fallback here, and the absence is deliberate.
		//
		// An earlier version of this fixture assigned a positive
		// RealSecondsPerGameHour when the value was non-positive, on the theory
		// that a stalled clock was what emptied the audit ledger. It was dead
		// code: the member defaults to 60.0f (GrandpaNightGameMode.h:416), so
		// the guard could never fire. The one test that does set 0.0f sets it
		// ON PURPOSE, in the dawn zero-rate block below, to prove the stall guard
		// (GameMode.cpp:1662-1668) reports rather than divides by zero. Patching
		// it here would have deleted the test's whole subject.

		// The audit ledger is emptied HERE, and for the same reason the sink
		// is Reset() above: so that every count below starts from zero in every
		// configuration, including one where a future BeginPlay decides to log
		// something. A count is only evidence if the thing it counts could not
		// have been recorded before the phase started.
		if (GameMode != nullptr)
		{
			GameMode->ClearTerminalAuditLog();
		}

		// ---- A PLAYER PAWN, AND IT IS NOT OPTIONAL ----------------------------------
		//
		// WHY THIS BLOCK EXISTS AT ALL. EvaluateDawnGate (GrandpaNightGameMode.cpp:2074)
		// is the FIRST thing ResolveWin consults (:2176), and its first clause is
		//   const AGNCharacter* const Player = GameMode.GetPlayerCharacter();
		//   if (Player == nullptr) { return EGNDawnGate::NoPlayerPawn; }
		// With no pawn the gate returns NoPlayerPawn, ResolveWin routes to
		// ResolveLose(trigger=dawn_gate_no_player) and RETURNS (:2179-2180) -- so a
		// fixture that spawned only the game mode could not express a win AT ALL.
		// Every test below that meant to win was asserting the dawn gate's own
		// verdict and calling it a win, which is the defect this block removes.
		//
		// ⛔ WHY IT WAS GREEN BEFORE THE GATE EXISTED, restated because this is the
		// shape of the bug and not a missing feature. The win resolved on the CLOCK
		// alone: an empty world satisfies "6 game hours elapsed", so the fixture
		// reported 60-frame wins, `state=Win` written exactly once, and
		// `trigger=dawn_timer` on the win line -- all of it true, and none of it
		// evidence that a player survived anything. AGENTS.md §4 records the same
		// receipt being voided on L_ParkNight for exactly this reason ("The 360 s
		// OnNightSurvived receipt this file carried for two days was a night with no
		// player"). A win with nobody in the world is not a weaker win; it is a
		// different claim.
		//
		// ⛔ ORDER IS LOAD-BEARING AND IT IS NOT SUBTLE. AGrandpaNightGameMode::
		// BeginPlay assigns PlayerCharacter unconditionally from
		// UGameplayStatics::GetPlayerCharacter(this, 0) (GrandpaNightGameMode.cpp:690),
		// which is null in a synthesized world with no local player. Because this
		// fixture calls SetBegunPlay(true) in its constructor BEFORE spawning the game mode,
		// AActor::PostActorConstruction sees World->HasBegunPlay() and runs the game
		// mode's BeginPlay at the SpawnActor on the line above -- so the latch below
		// MUST come after it, or BeginPlay overwrites it with null and the test
		// measures the gate's NoPlayerPawn branch while claiming to measure a win.
		// GNDawnGateTests.cpp:217-231 documents the same trap after hitting it, and
		// GameplayHomeTests.cpp:475-490 hit it first.
		if (GameMode != nullptr)
		{
			FActorSpawnParameters PawnSpawnParams;
			PawnSpawnParams.SpawnCollisionHandlingOverride =
				ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

			// Origin, not a raised Z. The dawn gate's floor clause is
			//   PlayerLocation.Z < FMath::Max(WorldSettings->KillZ, -10000.0f)
			// (:2102-2107), and origin clears it under every KillZ this fixture can
			// produce. A deliberately elevated pawn would make the tests depend on a
			// world-settings default they do not own.
			PlayerPawn = World->SpawnActor<AGNCharacter>(
				FVector::ZeroVector, FRotator::ZeroRotator, PawnSpawnParams);

			if (PlayerPawn != nullptr)
			{
				// Teleport, not a sweep and not None. A CharacterMovementComponent
				// will otherwise fight the spawn's own placement and the pawn can end
				// up somewhere the test did not ask for -- and the pawn's real
				// position is the gate's input, read at GetActorLocation() (:2107).
				PlayerPawn->SetActorLocation(FVector::ZeroVector, /*bSweep=*/false,
					/*OutSweepHitResult=*/nullptr, ETeleportType::TeleportPhysics);

				// Writes the same member BeginPlay writes (GNTestAccessors.h:160-163),
				// so the state under test is the shipping state and not a parallel one.
				FGNGameModeTestAccessor::SetPlayerCharacter(*GameMode, PlayerPawn);
			}
		}
	}

		~FScopedTerminalWorld()
		{
			// The sink goes first, and before DestroyWorld: the world's teardown
			// is chatty and none of it belongs in this test's captured log.
			Sink.Reset();

			// The game instance goes before the world, and for the same ordering
			// reason: Shutdown() tears down the subsystem collection, and the
			// director's procedural waves and pooled audio components are parented
			// to it. Destroying the world first would leave those alive until the
			// next GC, which is exactly the cross-test leak a pool invites.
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

		FScopedTerminalWorld(const FScopedTerminalWorld&) = delete;
		FScopedTerminalWorld& operator=(const FScopedTerminalWorld&) = delete;

		/**
		 * Usable means a world exists AND a game mode was spawned into it. The
		 * game mode is the subject of every test here, so a world without one
		 * verifies nothing at all. No physics-scene check: nothing below reads
		 * collision, and demanding a physics scene would make these tests skip
		 * in configurations where they would in fact have run fine.
		 *
		 * ⛔ AND IT DELIBERATELY DOES NOT TEST PlayerPawn. Read that as a decision,
		 * not an oversight. PlayerPawn is now load-bearing for every win in this
		 * file, so the obvious "fix" for a failing run is to add `&& PlayerPawn !=
		 * nullptr` here -- and that converts a LOUD failure into five SILENT SKIPS.
		 * A skipped test reports no verdict, so the suite goes green while the
		 * dawn gate stops being exercised at all, which is AGENTS.md §3 trap 5
		 * restated as a fixture bug: a run that passes by testing nothing.
		 *
		 * The failure is left to arrive where it is diagnosable. With no pawn the
		 * gate returns NoPlayerPawn, ResolveWin routes to ResolveLose, and the run
		 * reports `expected Win, observed Lose` AND a `trigger=dawn_gate_no_player`
		 * line in the audit ledger this fixture already owns -- which names the
		 * cause. A skip would name nothing.
		 */
		bool IsUsable() const { return World != nullptr && GameMode != nullptr; }

		FString UnusableReason() const
		{
			if (World == nullptr)
			{
				return FString::Printf(
					TEXT("no UWorld could be created for %s (GEngine null, or UWorld::CreateWorld refused)"), DebugName);
			}
			if (GameMode == nullptr)
			{
				return FString::Printf(
					TEXT("AGrandpaNightGameMode could not be spawned into %s, so there is no state machine to test"), DebugName);
			}
			return FString::Printf(TEXT("%s is unusable for a reason this fixture does not know about"), DebugName);
		}

		/**
		 * Skips a contract loudly. Returns true so RunTest can `return true` and
		 * the suite stays green, but it registers a WARNING, which the automation
		 * report shows next to the test name — "passes" and "was never checked"
		 * have to look different in the log.
		 *
		 * The prefix is the same string GNChaseTests.cpp uses, deliberately: a
		 * `grep "CONTRACT NOT EXERCISED"` over the automation log then finds
		 * every unexercised contract in the project in one command.
		 */
		bool SkipWithReason(const FString& Reason) const
		{
			Test.AddWarning(FString::Printf(
				TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s. This needs a headless UWorld; see "
					 "FScopedTerminalWorld in this file."), *Reason));
			return true;
		}

		/** Drives N frames of DeltaSeconds through the real Tick. */
		void TickFrames(int32 Frames, float DeltaSeconds) const
		{
			for (int32 Index = 0; Index < Frames; ++Index)
			{
				FGNGameModeTestAccessor::Tick(*GameMode, DeltaSeconds);
			}
			VerifyObservationChannels();
		}

		// ======================================================================
		// THE TWO OBSERVATION CHANNELS, AND WHICH ONE EACH CLAIM BELOW USES.
		//
		// A test in this file can ask two different questions of a terminal
		// transition, and they are answered by two different mechanisms, for a
		// reason that is not a matter of taste.
		//
		//   "HOW MANY times did this happen?"       ->  the LEDGER.
		//   "What FIELDS did the line carry?"       ->  the LOG SINK.
		//
		// The ledger is AGrandpaNightGameMode's own in-memory record of every
		// LogTerminal and LogTerminalRefused line (GrandpaNightGameMode.h:1162-1173),
		// written by the same function that writes the UE_LOG and with byte-identical
		// text, and read back through CountTerminalAuditContaining. It works under
		// the automation controller.
		//
		// The sink is an FOutputDevice on FOutputDeviceRedirector, and it is
		// UNBUFFERED (FGNLogSink::CanBeUsedOnMultipleThreads), so Serialize is
		// dispatched to it synchronously, on the thread that logged, in emission
		// order — which is the only reason a count read off it means "at the
		// moment I asked". It is kept as a separate channel from the ledger
		// because it is the only thing that proves the SHIPPED LINE FORMAT is
		// unchanged: a count of "night failed" cannot tell whether the line still
		// says "night failed" or has become "night\tfailed", and the PIE harness
		// at _staging/build/verify_loop.py:1505-1506 is a real consumer of that
		// exact byte layout.
		//
		// So the shape claims below are asserted whenever the sink is alive and
		// are SKIPPED LOUDLY when it is not. They are never silently dropped, and
		// they are never counted as passes: RequireLogShape registers a
		// "CONTRACT NOT EXERCISED" warning for every claim it skips. An empty
		// capture now means one thing only — nothing matched, and the warnings
		// below say what to check — because "the engine dispatched to it but not
		// in time" is no longer a state this fixture can be in.
		// ======================================================================

		/**
		 * Transitions recorded in the ledger that contain Needle.
		 *
		 * Case-SENSITIVE, because CountTerminalAuditContaining is
		 * (GrandpaNightGameMode.cpp:3540 passes ESearchCase::CaseSensitive
		 * explicitly). That is the whole reason the assertion carries weight: the
		 * tokens below are exact-case contracts, and a case-insensitive helper
		 * would make every one of them vacuous.
		 *
		 * The prose needles ("night failed", "night survived") are counted here
		 * rather than through the log sink, because the ledger is the always-live
		 * channel. The ledger stores the prose lower-cased, and the needle is
		 * lower-cased, so a case-sensitive match is both correct here and
		 * STRICTER than a case-insensitive sink count would be - it additionally
		 * proves the line was not lower-cased a second time on the way to disk.
		 *
		 * Fails the test ONCE if the channel is dead, and only once, for the
		 * reason spelled out in VerifyAuditIsLive.
		 */
		int32 CountAudit(const TCHAR* Needle) const
		{
			return (GameMode != nullptr) ? GameMode->CountTerminalAuditContaining(Needle) : 0;
		}

		/**
		 * FAILS THE TEST ONCE IF THE LEDGER IS DEAD — the audit-channel twin of
		 * VerifyCaptureIsLive.
		 *
		 * WHY THIS IS AN ERROR WHERE THE SINK IS ONLY A WARNING. The ledger is a
		 * real object, on the object under test, recording what that object did.
		 * There is no configuration in which it is dead, and if it ever reads
		 * empty then either no transition happened (which the accompanying state
		 * assertions will say) or the recording is broken (which is a defect in
		 * production and belongs in the failure list). The sink, by contrast,
		 * answers a narrower question — the shipped LINE FORMAT — and an engine
		 * is free to stop dispatching to a device; calling that an error would mix
		 * a harness property in with a game defect.
		 *
		 * The point of the latch is the same as the sink's: five tests that each
		 * count six things must report ONE "the channel is dead", not thirty
		 * "expected 1, was 0" that all read like game defects and send the next
		 * reader looking for a broken night timer.
		 *
		 * ⛔ bExpectTransitions IS THE EXCEPTION TO "LEDGER EMPTY IS ALWAYS AN
		 * ERROR", AND IT IS HERE BECAUSE ONE BLOCK IN THIS FILE EXISTS TO WRITE
		 * NOTHING. The `dawn_zero_rate_is_stalled` block drives a night with
		 * RealSecondsPerGameHour = 0, where the whole claim is that no transition
		 * is ever recorded. TickFrames calls this on every batch (:1008-1015), so
		 * that block's first tick latched the error and the report blamed
		 * "a defect in the game mode" for the test's own subject — an empty
		 * expectation cannot distinguish a game that correctly wrote nothing from
		 * a dead channel, and the fixture resolved that by assuming the game.
		 *
		 * The block does not simply silence the check, though; it clears
		 * bExpectTransitions and then runs its own POSITIVE CONTROL afterwards
		 * (a real BeginJumpscare, asserted for a real " state=Jumpscare" line),
		 * which is what an empty expectation actually has to be paired with. So
		 * this is a per-claim opt-out with a replacement, not a suppression, and
		 * it is why the count-channel health check is a latch at all: a
		 * report-once-per-world error has no way to tell "nothing should be here"
		 * from "nothing is here".
		 */
		bool VerifyAuditIsLive() const
		{
			if (GameMode == nullptr || bAuditVerified)
			{
				return GameMode != nullptr;
			}

			// This block EXPECTS an empty ledger and proves the channel is live by
			// other means. Do not latch and do not report — latching here would
			// also suppress the report for the positive control that follows.
			if (!bExpectTransitions)
			{
				return GameMode->IsTerminalAuditLive();
			}

			bAuditVerified = true;

			if (!GameMode->IsTerminalAuditLive())
			{
				Test.AddError(TEXT(
					"TERMINAL AUDIT LEDGER IS EMPTY — every 'state=...' count in this block will read 0, and "
					"none of them mean anything about the game. AGrandpaNightGameMode recorded no line at all, "
					"so neither LogTerminal nor LogTerminalRefused ran. This is a defect in the game mode, not "
					"in the observation channel: the ledger is a member of the object under test and is written "
					"directly by the two log helpers, with no redirector or harness in the path. If the state "
					"assertions in this block also failed, the transitions genuinely did not happen; if they "
					"passed, the transitions happened and the recording did not. See CountAudit in this file "
					"and TerminalAuditLog in GrandpaNightGameMode.h:1162-1173."));
			}
			return GameMode->IsTerminalAuditLive();
		}

		/**
		 * Whether the process log is observable at all in this configuration.
		 *
		 * The sink is unbuffered, so Serialize is dispatched synchronously on the
		 * logging thread and this is a straight question about whether any
		 * [GNLog] line reached it. FALSE therefore means the game mode under test
		 * wrote nothing this block, or the device was detached — both of which the
		 * warning at RequireLogShape names. Callers use it to decide whether a
		 * FORMAT claim can be evaluated, never whether a COUNT can.
		 */
		bool LogShapeIsObservable() const
		{
			return Sink != nullptr && Sink->NumCaptured() > 0;
		}

		/**
		 * Gates one FORMAT claim on the process log being observable.
		 *
		 * Returns true when the claim may be asserted, and false when it may not.
		 * In the false case it registers a warning that begins with the project's
		 * shared "CONTRACT NOT EXERCISED (this is not a pass):" prefix, so one
		 * `grep` over the automation report finds every format claim that this
		 * configuration could not check, and so a skipped claim is never
		 * mistaken for a satisfied one.
		 *
		 * Why a warning and not a silent skip: a format that nobody asserts is a
		 * format that breaks silently the first time somebody tidies a log
		 * message, and the PIE harness reads these lines by raw substring. The
		 * claim still has to exist, and it still has to be visible that it did not
		 * run.
		 */
		bool RequireLogShape(const TCHAR* What) const
		{
			if (LogShapeIsObservable())
			{
				return true;
			}

			Test.AddWarning(FString::Printf(
				TEXT("CONTRACT NOT EXERCISED (this is not a pass): the shipped LINE FORMAT claim [%s] could not "
					 "be checked, because FGNLogSink captured nothing this run. The sink is unbuffered, so this "
					 "is not a timing artefact: nothing reached it, neither the category FName \"LogGNLog\" nor the "
					 "shipped marker. Either the game mode under test wrote no [GNLog] line in this block, or the "
					 "device was not attached (FOutputDeviceRedirector::Get() returned null). The COUNTS in this "
					 "block are unaffected — they read the game mode's own audit ledger — but this FORMAT is "
					 "currently unverified, and the harness at _staging/build/verify_loop.py:1505-1506 is a live "
					 "consumer of it."),
				What));
			return false;
		}

		/**
		 * Reports the health of BOTH channels exactly once per world.
		 *
		 * The ledger first, because it is the one every count depends on; then the
		 * sink, because its state only decides whether the format claims run.
		 */
		void VerifyObservationChannels() const
		{
			VerifyAuditIsLive();
			VerifyCaptureIsLive();
		}

		/**
		 * WARNS ONCE IF THE SINK IS EMPTY, and says so as a WARNING rather than an
		 * ERROR. That downgrade is the whole change and it is deliberate.
		 *
		 * WHY, RESTATED BECAUSE IT IS THE SUBTLE PART. The original version of
		 * this function reported an empty capture as a test FAILURE, which was
		 * right for the only channel the file then had and is wrong for a channel
		 * that answers a different question. A FORMAT contract with a live
		 * external consumer (_staging/build/verify_loop.py) is worth asserting,
		 * but an empty capture is also a legitimate report about the game having
		 * logged nothing, and calling that a hard failure would mix a harness
		 * property in with a game defect. The sink is the FORMAT channel only, and
		 * its absence is the reason RequireLogShape skips the format claims loudly
		 * — which is a complete and honest account of what was and was not
		 * checked.
		 *
		 * ⛔ THE ORIGINAL JUSTIFICATION WAS WRONG AND THE DIAGNOSIS BELOW REPLACES
		 * IT. This comment used to say the empty capture was "expected under the
		 * automation controller, which owns log capture: our Serialize is never
		 * called". It IS called. The capture was empty because the device was
		 * BUFFERED, not because nothing dispatched to it — see
		 * FGNLogSink::CanBeUsedOnMultipleThreads for the whole chain, and note
		 * that it was PARTLY full, which is what made the signature read as a
		 * game defect rather than as a dead channel. The distinction matters: a
		 * dead channel is this file's problem, a game that logs nothing is the
		 * game's, and only one of them is fixed by the override.
		 *
		 * The counts do not depend on this channel at all: they read the game
		 * mode's own audit ledger through CountAudit, and a dead ledger IS still an
		 * error, because a dead ledger cannot be a property of the runner.
		 *
		 * The evidence a reader needs is unchanged and still printed: the same
		 * lines reach Saved\Logs. In the first run of this suite the log file for
		 * the run plainly contained
		 *
		 *   [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived
		 *   night_hours=6.000 elapsed_s=60.000 event=OnNightSurvived
		 *
		 * while this capture did not, and the difference was entirely in WHEN the
		 * line was delivered, not in whether it was logged.
		 *
		 * CALLED FROM the tick helpers, which covers every block that advances the
		 * clock. Blocks that reach a terminal state by calling ResolveWin /
		 * NotifyPlayerDied directly call VerifyObservationChannels themselves.
		 * Idempotent per world, so a 3600-frame block does not print it 3600 times.
		 */
		void VerifyCaptureIsLive() const
		{
			if (Sink == nullptr || bCaptureVerified)
			{
				return;
			}
			bCaptureVerified = true;

			if (Sink->NumCaptured() == 0)
			{
			Test.AddWarning(FString::Printf(
				TEXT("LOG CAPTURE IS DEAD — the shipped LINE FORMAT cannot be checked in this run, and every "
					 "format claim below is reported as CONTRACT NOT EXERCISED rather than as a pass. The sink is "
					 "unbuffered, so this is NOT a delivery-order artefact: AddOutputDevice succeeded and no line "
					 "matched, neither the category FName \"LogGNLog\" nor the shipped marker \"%s\". It is not "
					 "automatically a game defect — but the game mode under test also wrote nothing into its own "
					 "audit ledger in this block if VerifyAuditIsLive reported, so the two usually agree. Check "
					 "Saved\\Logs for [GNLog] lines in this window, and check that the redirector was not torn down "
					 "(FOutputDeviceRedirector::Get() returning null, or another test's device having removed the "
					 "process-wide log). The COUNTS are unaffected: they read the game mode's own audit ledger. "
					 "See FGNLogSink::Serialize and CountAudit in this file."),
				*FString(FGNLogSink::GNLogMarker())));
			}
		}

		/**
		 * Ticks until the night ends or MaxFrames is exhausted, and returns the
		 * number of frames it took. Returns MaxFrames if it never ended.
		 *
		 * WHY THIS EXISTS RATHER THAN A HARD-CODED FRAME COUNT. The dawn tests
		 * want to say "60 frames of 1.0 s at 10 s per game hour wins the night".
		 * Asserting a literal 60 assumes the accumulated CurrentGameHour lands
		 * on or past 6.0f by the 60th add, and it does NOT: see below.
		 *
		 * ⛔ THE "MEASURED, FOR THE RECORD" PARAGRAPH THAT USED TO BE HERE WAS
		 * WRONG, AND IT IS WHY FIVE OF THE TWENTY-TWO FAILURES HAPPENED. It
		 * claimed:
		 *
		 *     "sixty float32 additions of 0.1f reach 6.00000008940697, and 3600
		 *      additions of 0.0016666668f reach 6.00000014528632 - both on the
		 *      last frame"
		 *
		 * i.e. that the accumulation lands slightly ABOVE 6.0 and the win fires on
		 * frame 60. It lands BELOW. 1.0f/10.0f is 0.1f, which is
		 * 0.100000001490116119384765625, and sixty float32 additions of it end at
		 * 5.9999968. GrandpaNightGameMode.cpp:1743 tests `CurrentGameHour >= 6.0f`,
		 * so 5.9999968 is FALSE and the night does not end on frame 60. The run
		 * log settled it: the wins in that window are written at
		 * "night_hours=6.000 elapsed_s=60.000" for the runs that crossed on an
		 * exact multiple, and "night_hours=6.100 elapsed_s=61.000" for the 1 fps
		 * run - which is frame 61, not 60.
		 *
		 * The trap is worth naming because it is invisible in the log:
		 * LogTerminal formats the hour with %.3f (GrandpaNightGameMode.cpp:3508),
		 * and 5.9999968 rounds to "6.000". A night that had NOT won printed a log
		 * line that read exactly like a night that had.
		 *
		 * So: measuring the frame count and bounding it is not a nicety here, it
		 * is the only correct form, and the bound is "+/- one frame" because the
		 * win lands on whichever frame first crosses 6.0.
		 */

		int32 TickUntilNightOver(int32 MaxFrames, float DeltaSeconds) const
		{
			for (int32 Frame = 1; Frame <= MaxFrames; ++Frame)
			{
				FGNGameModeTestAccessor::Tick(*GameMode, DeltaSeconds);
				if (GameMode->IsNightOver())
				{
					VerifyObservationChannels();
					return Frame;
				}
			}
			VerifyObservationChannels();
			return MaxFrames;
		}

		const TCHAR* DebugName = nullptr;
		FAutomationTestBase& Test;
		UWorld* World = nullptr;
		FWorldContext* WorldContext = nullptr;
		AGrandpaNightGameMode* GameMode = nullptr;
		UGameInstance* GameInstance = nullptr;
		/**
		 * The pawn the dawn gate reads. Latched onto the game mode in the constructor
		 * AFTER the game mode's own BeginPlay, because that BeginPlay overwrites the
		 * latch with null -- see the block in the constructor for the full argument.
		 *
		 * A raw pointer, not a TObjectPtr, and the reason is the one given for
		 * GameMode directly above: a TObjectPtr is only an owning handle when it is a
		 * UPROPERTY of a UObject, and this is a plain stack struct, so a TObjectPtr
		 * member would be a strong-looking reference the collector does not trace.
		 * The pawn is owned by the world's actor list, which the destructor walks in
		 * RouteEndPlay above, so it outlives every use of this pointer.
		 *
		 * It is public so a test can assert on it directly -- a fixture that hides the
		 * pawn makes "was there a player" unanswerable from the outside.
		 */
		AGNCharacter* PlayerPawn = nullptr;
		TUniquePtr<FGNLogSink> Sink;

		/** mutable because VerifyCaptureIsLive and VerifyAuditIsLive are const:
		 *  they record that they have reported, and a report-once latch does not
		 *  change what the caller may do with the fixture. */
		mutable bool bCaptureVerified = false;

		/** The ledger's own report-once latch, for the same reason. */
		mutable bool bAuditVerified = false;

		/**
		 * Whether this block expects the ledger to have something in it by the
		 * time it ticks. TRUE for every block except the one whose subject is
		 * that nothing is recorded, which clears it and then proves the channel
		 * live itself — see VerifyAuditIsLive.
		 *
		 * A plain bool, not mutable, because nothing in a const method writes it:
		 * the block sets it once, from outside, before it starts ticking.
		 */
		bool bExpectTransitions = true;
	};

	/**
	 * The two tokens the harness greps for, as named constants so the reason
	 * each exists is written once and the tests cannot drift apart from the
	 * comment above them.
	 */
	static const TCHAR* GNWinProseToken = TEXT("night survived");
	static const TCHAR* GNLoseProseToken = TEXT("night failed");
	static const TCHAR* GNWinEventToken = TEXT("OnNightSurvived");
	static const TCHAR* GNLoseEventToken = TEXT("OnNightFailed");

	/**
	 * The state= tokens, which are the ones a human greps for.
	 *
	 * ⚠ THE LEADING SPACE IS LOAD-BEARING, AND IT IS A FIX FOR A REAL
	 * AMBIGUITY IN THE SHIPPED FORMAT. LogTerminal prints `state=`
	 * (GrandpaNightGameMode.cpp:3462-3522) and LogTerminalRefused prints
	 * `current_state=` (:3569) — deliberately, so that a counter reading
	 * "state=Lose" cannot count a refusal. But a RAW substring test does not
	 * respect that separation: "current_state=Lose" CONTAINS "state=Lose", so
	 * every counter in the world that searches for the unanchored token also
	 * counts refusals, and the deliberate naming buys nothing for a substring
	 * search.
	 *
	 * The real line has a single space before `state=` ("[GNLog] night failed
	 * state=Lose trigger=...") and the refusal line has none before its
	 * `state=` (it reads "current_state="). Anchoring on the space therefore
	 * makes this suite's counts mean what the format intends. It is a fix in
	 * the TEST, not in the log: whether the harness at verify_loop.py greps
	 * with or without a leading anchor is outside this file and outside this
	 * change set, and is reported as a finding rather than fixed here.
	 */
	static const TCHAR* GNStateJumpscareToken = TEXT(" state=Jumpscare");
	static const TCHAR* GNStateDeathToken = TEXT(" state=Death");
	static const TCHAR* GNStateWinToken = TEXT(" state=Win");
	static const TCHAR* GNStateLoseToken = TEXT(" state=Lose");
	static const TCHAR* GNRefusedToken = TEXT("night terminal refused");

	/**
	 * The BEAT line, as distinct from the state line. BeginJumpscare writes two
	 * LogGNLog lines: the LogTerminal state line, and a separate one carrying the
	 * reachability evidence (GrandpaNightGameMode.cpp:1856):
	 *     [GNLog] night beat jumpscare duration=%.3fs dist_to_threat=%.1fcm
	 *              attack_distance=%.1fcm threat=%s player=%s teardown=%d
	 * The mangled copy searched for the state token and then asserted
	 * `dist_to_threat=` on the line it found, which is the STATE line and does
	 * not carry those fields — so that assertion could only ever fail. Two
	 * tokens, two lines, two claims.
	 */
	static const TCHAR* GNJumpscareBeatToken = TEXT("night beat jumpscare duration=");
	static const TCHAR* GNJumpscareHandoffToken = TEXT("night beat jumpscare complete");

	/**
	 * The night length the dawn tests measure against: RealSecondsPerGameHour
	 * 6 game hours, at 10 s per game hour = 60 s of wall time. Short enough to
	 * simulate in thousands of ticks, and a round number so a failure message
	 * reads as 60.0 rather than 59.97.
	 */
	static constexpr float GNTestSecondsPerGameHour = 10.0f;
	static constexpr float GNTestNightSeconds = 60.0f;

	/**
	 * AGrandpaNightGameMode's own enum, as an int, for TestEqual.
	 * FAutomationTestBase::TestEqual has no enum overload: AutomationTest.h:2124-2142
	 * lists int32, int64, SIZE_T, float, double, FVector, FTransform, FRotator,
	 * FColor, FLinearColor, a TCHAR pointer, FStringView, FString, FUtf8StringView,
	 * FText and FName, and nothing else. So every enum comparison in this file is
	 * cast explicitly rather than relying on the enum-to-integral conversion
	 * picking an overload. Same reasoning as GNNThreatCollisionTests.cpp:439-458.
	 *  (Written out as "a TCHAR pointer" rather than the literal type: a star
	 * immediately followed by a slash inside a block comment is a comment
	 * terminator, and it would end this comment early and spill the rest of it
	 * into the translation unit as code.) */
	inline int32 StateToInt(EGNTerminalState State) { return static_cast<int32>(State); }

	/** Same, for EGNNightOutcome. One line so the two cannot be transposed at a
	 *  call site — a StateToInt applied to an EGNNightOutcome would compile
	 *  silently, since both are uint8-backed enums, and would then assert the
	 *  wrong thing with no diagnostic. */
	inline int32 OutcomeToInt(EGNNightOutcome Outcome) { return static_cast<int32>(Outcome); }
}

// ===========================================================================
// 1. REACHABILITY + THE LOG FORMAT CONTRACT
//    Every terminal beat is reachable, and each writes the line the harness
//    reads. The format assertions live here rather than in their own test
//    because a format is only a contract if a reachable state is producing it.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTerminalReachabilityTest,
	"NightWithGrandpa.GNTerminal.ReachabilityAndLogFormat",
	GNTerminalStateTestPrivate::GNTerminalTestFlags)

bool FGNTerminalReachabilityTest::RunTest(const FString& Parameters)
{
	using namespace GNTerminalStateTestPrivate;

	// --- the caught path: jumpscare -> death -> lose, in one night ---
	{
		FScopedTerminalWorld World(TEXT("reachability_lose"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		TestEqual(TEXT("a freshly constructed game mode is in the running state"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::None));
		TestEqual(TEXT("and it has no result yet"),
			OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::None));
		TestFalse(TEXT("IsNightOver is false before anything has happened"),
			World.GameMode->IsNightOver());
		TestFalse(TEXT("the scare beat is not running before anything has happened"),
			World.GameMode->IsJumpscarePlaying());

		// ⛔ THIS CALLS THE GAME MODE HALF DIRECTLY, AND THE COMMENT HERE USED TO
		// CLAIM OTHERWISE (RV20-F3). It said "the real entry point a dying player
		// uses ... AGNCharacter::TriggerDeath -> NotifyPlayerDied", while the line
		// below is a direct NotifyPlayerDied() — the shortcut. The wiring that a
		// dying pawn actually uses is AGNCharacter::TriggerDeath (GNCharacter.cpp
		// :2295) reaching `GM->NotifyPlayerDied()` through GetAuthGameMode at
		// :2349, and that seam is UNVERIFIED HERE: this fixture SPAWNS the game
		// mode and does not install it as the world's AuthGameMode, so TriggerDeath
		// would find no game mode to notify. What is under test in this block is
		// the game mode's own transition, stated plainly; the pawn->game-mode
		// wiring is a PIE observation (the file header's S13_THREAT_NAV note).
		World.GameMode->NotifyPlayerDied();

		// Checked here rather than after the first TickFrames, because this block
		// asserts on the capture before it ever ticks — the state= line is written
		// by NotifyPlayerDied itself. See VerifyCaptureIsLive for why an empty
		// capture has to be reported before any count of it is believed.
		World.VerifyObservationChannels();

		TestEqual(TEXT("NotifyPlayerDied starts the scare beat"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Jumpscare));
		TestTrue(TEXT("IsJumpscarePlaying agrees"),
			World.GameMode->IsJumpscarePlaying());
		TestTrue(TEXT("the night has NOT been given a result yet — the beat has a length"),
			World.GameMode->GetJumpscareRemaining() > 0.0f);
		TestEqual(TEXT("state=Jumpscare is written exactly once"),
			World.CountAudit(GNStateJumpscareToken), 1);

		// The hand-off. JumpscareDuration defaults to 0.8 s, so one 0.1 s frame
		// must NOT end the beat and two 0.5 s frames must (0.1 + 0.5 = 0.6 is
		// still under; 0.6 + 0.5 = 1.1 is over).
		World.TickFrames(1, 0.1f);
		TestEqual(TEXT("a 0.1s frame does not end a 0.8s beat"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Jumpscare));

		World.TickFrames(2, 0.5f);

		// NOT Death, and the distinction is the design rather than an accident.
		// The hand-off runs the whole chain inside one Tick: CommitDeath sets
		// Death, then ResolveLose — which CommitDeath itself calls, so there is
		// only ever one path to a result — overwrites it with Lose. Death is
		// therefore the state a Blueprint reads from INSIDE OnDeathCommitted, and
		// the state that persists afterwards is Lose. The log is where Death
		// stays observable, which is why the state=Death line is asserted
		// separately below. See also the note in the file header.
		TestEqual(TEXT("the beat hands off, and a caught death resolves to the loss"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));
		TestEqual(TEXT("state=Death is written exactly once, even though the state does not persist"),
			World.CountAudit(GNStateDeathToken), 1);
		TestTrue(TEXT("the night has a result once the hand-off lands"),
			World.GameMode->IsNightOver());
		TestEqual(TEXT("state=Lose is written exactly once"),
			World.CountAudit(GNStateLoseToken), 1);

		// The RESULT read, which is the one a results screen uses and the one
		// IsNightOver() cannot provide. Asserted on the losing night here and on
		// the winning night below, because a getter that always returned Caught
		// would satisfy the first half alone.
		TestEqual(TEXT("the night's result is Caught"),
			OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::Caught));

		// THE HARNESS CONTRACT. Both halves of both tokens, for the loss, and
		// asserted separately because they are separately breakable: the prose is
		// a lower-cased, space-separated substring and the event name is an
		// exact-case substring, and one can survive the other's death.
		TestEqual(TEXT("the loss line contains the exact-case token 'OnNightFailed' (verify_loop.py:1506 test 1)"),
			World.CountAudit(GNLoseEventToken), 1);
		TestEqual(TEXT("the loss line contains the lower-cased, space-separated token 'night failed' (verify_loop.py:1506 test 2)"),
			World.CountAudit(GNLoseProseToken), 1);
		TestEqual(TEXT("and 'night survived' must NOT appear in a losing night"),
			World.CountAudit(GNWinProseToken), 0);

		// The four things the brief requires every terminal line to name, read off
		// THE LOSS LINE and not off the union of all lines.
		//
		// The trigger is `jumpscare_handoff`, not `threat_attack`, and that is
		// correct and worth pinning: NotifyPlayerDied is called with
		// `threat_attack` and that name lands on the JUMPSCARE line, while the
		// result line carries the name of the transition that actually produced
		// it. So the log records the whole chain — threat_attack on the beat,
		// jumpscare_handoff on the death, jumpscare_handoff again on the result —
		// and "which line says what" is itself the evidence.
		//
		// ⚠ FORMAT CHANNEL, NOT THE COUNT CHANNEL. These six assertions are about
		// which FIELDS a line carries, and the only thing that can answer that is
		// the shipped line text. The ledger can count "state=Lose" occurrences but
		// cannot hand back the line, because the game mode's public surface is
		// CountTerminalAuditContaining / ClearTerminalAuditLog / IsTerminalAuditLive
		// and deliberately nothing more (GrandpaNightGameMode.h:1162-1173 — a test
		// needs to COUNT and to CLEAR, never to rewrite or re-read the ledger).
		// So the format half stays on the sink and is gated on the sink being
		// alive; the count half above is on the ledger and always runs.
		if (World.RequireLogShape(TEXT("the state=Lose line's five required fields")))
		{
			const FString LossLine = World.Sink->FirstContaining(GNStateLoseToken);
			TestTrue(TEXT("a state=Lose line exists to inspect"),
				!LossLine.IsEmpty());
			TestTrue(TEXT("the LOSS line names its own trigger, which is the hand-off that produced it"),
				LossLine.Contains(TEXT("trigger=jumpscare_handoff"), ESearchCase::CaseSensitive));
			TestTrue(TEXT("the LOSS line names the elapsed night time on the game-hour scale"),
				LossLine.Contains(TEXT("night_hours="), ESearchCase::CaseSensitive));
			TestTrue(TEXT("the LOSS line names the elapsed night time on the wall-clock scale"),
				LossLine.Contains(TEXT("elapsed_s="), ESearchCase::CaseSensitive));
			TestTrue(TEXT("the LOSS line names the outcome"),
				LossLine.Contains(TEXT("outcome=Caught"), ESearchCase::CaseSensitive));
			TestTrue(TEXT("the LOSS line names the Blueprint event it fires alongside"),
				LossLine.Contains(GNLoseEventToken, ESearchCase::CaseSensitive));
		}

		// And the beat line separately, so the two are not the same claim twice.
		// NOTE the two distinct tokens: the STATE line carries the trigger, the
		// BEAT line carries the reachability evidence. Asserting either field on
		// the wrong line is the defect the mangled copy had.
		if (World.RequireLogShape(TEXT("the state=Jumpscare line's trigger and Pending outcome")))
		{
			const FString ScareStateLine = World.Sink->FirstContaining(GNStateJumpscareToken);
			TestTrue(TEXT("the JUMPSCARE state line exists to inspect"),
				!ScareStateLine.IsEmpty());
			TestTrue(TEXT("the JUMPSCARE state line names the trigger that entered it"),
				ScareStateLine.Contains(TEXT("trigger=threat_attack"), ESearchCase::CaseSensitive));
			TestTrue(TEXT("and it is explicitly non-terminal, which is why the night has no result yet"),
				ScareStateLine.Contains(TEXT("outcome=Pending"), ESearchCase::CaseSensitive));
		}

		// The beat line is the one claim in this block that is NOT in the ledger at
		// all, and for a structural reason rather than an accident:
		// GrandpaNightGameMode.cpp:1856 writes it with a bare UE_LOG, not through
		// LogTerminal, so the audit ledger never sees it. It is therefore a pure
		// format claim and is gated accordingly — and it is the claim that most
		// distinguishes "he closed to AttackDistance" from "he was placed there",
		// so it is worth the gate rather than worth deleting.
		if (World.RequireLogShape(TEXT("the jumpscare BEAT line's reachability evidence")))
		{
			const FString ScareBeatLine = World.Sink->FirstContaining(GNJumpscareBeatToken);
			TestTrue(TEXT("a jumpscare BEAT line exists to inspect, separate from the state line"),
				!ScareBeatLine.IsEmpty());
			TestTrue(TEXT("the JUMPSCARE beat line reports the distance that made the kill reachable, "
				"which is the evidence separating 'he closed to AttackDistance' from 'he was placed there'"),
				ScareBeatLine.Contains(TEXT("dist_to_threat="), ESearchCase::CaseSensitive)
				&& ScareBeatLine.Contains(TEXT("attack_distance="), ESearchCase::CaseSensitive));
			TestTrue(TEXT("and it says whether the world was already tearing down, which is the headless case"),
				ScareBeatLine.Contains(TEXT("teardown="), ESearchCase::CaseSensitive));
		}
	}

	// --- the survived path: win, in its own fresh night ---
	{
		FScopedTerminalWorld World(TEXT("reachability_win"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		// Set the rate before a single frame, so the night length is known.
		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;

		// Measured, not assumed — see TickUntilNightOver for why the frame count
		// is bounded rather than hard-coded. 60 s of wall time at 10 s per game
		// hour is 6 game hours, so this must land on frame 60 or 61.
		//
		// ⛔ WRITTEN AS TestTrue AND NOT AS TestEqual ON PURPOSE. There is no
		// four-argument integer TestEqual: AutomationTest.h declares
		// `TestEqual(const TCHAR*, const int32, const int32)` at :2124 with no
		// tolerance, and the generic template at :2325 also takes three. Only the
		// float and double overloads (:2127, :2128) have a Tolerance. Passing
		// `Frames, 60, 1` to an integer TestEqual is a compile error, and the
		// mangled copy of this file did exactly that.
		const int32 Frames = World.TickUntilNightOver(600, 1.0f);
		TestTrue(
			*FString::Printf(TEXT("the night is 60 frames of 1.0s at 10s per game hour (60/10 == 6 game hours); "
				"observed %d, and a +/-1 window covers the float32 drift"), Frames),
			FMath::Abs(Frames - 60) <= 1);

		TestEqual(TEXT("surviving the night resolves it as a win"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));
		TestEqual(TEXT("and the night's result is Survived"),
			OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::Survived));
		TestTrue(TEXT("IsNightOver agrees on the win"),
			World.GameMode->IsNightOver());
		TestEqual(TEXT("state=Win is written exactly once"),
			World.CountAudit(GNStateWinToken), 1);

		TestEqual(TEXT("the win line contains the exact-case token 'OnNightSurvived' (verify_loop.py:1505 test 1)"),
			World.CountAudit(GNWinEventToken), 1);
		TestEqual(TEXT("the win line contains the lower-cased, space-separated token 'night survived' (verify_loop.py:1505 test 2)"),
			World.CountAudit(GNWinProseToken), 1);
		TestEqual(TEXT("and 'night failed' must NOT appear in a winning night"),
			World.CountAudit(GNLoseProseToken), 0);

		// And the win line, read off THE WIN LINE for the same reason the loss
		// line is read off itself. FORMAT CHANNEL — see the note on the loss line.
		if (World.RequireLogShape(TEXT("the state=Win line's three required fields")))
		{
			const FString WinLine = World.Sink->FirstContaining(GNStateWinToken);
			TestTrue(TEXT("a state=Win line exists to inspect"),
				!WinLine.IsEmpty());
			TestTrue(TEXT("the WIN line names its trigger"),
				WinLine.Contains(TEXT("trigger=dawn_timer"), ESearchCase::CaseSensitive));
			TestTrue(TEXT("the WIN line names the outcome"),
				WinLine.Contains(TEXT("outcome=Survived"), ESearchCase::CaseSensitive));
			TestTrue(TEXT("the WIN line carries the wall-clock field"),
				WinLine.Contains(TEXT("elapsed_s="), ESearchCase::CaseSensitive));
		}

		// ⛔ THE WALL CLOCK IS TIED TO THE FRAME COUNT, NOT TO THE NOMINAL 60 s.
		// This line used to read
		//
		//     TestEqual(..., GetNightElapsedSeconds(), 60.0f, 0.55f);
		//
		// and it failed deterministically, with "expected 60.000000, but it was
		// 61.000000 and outside tolerance 0.550000" in the run of 2026-09-28
		// (_staging/automation_run_2026-09-28.txt, ReachabilityAndLogFormat).
		// The tolerance was the bug, and it was self-contradicting: the block
		// thirty lines above it derives that the win lands on frame 60 OR 61, and
		// the very next assertion allows a +/-1 frame window on exactly that
		// count — then demanded the wall clock sit inside a 0.55 s window that
		// cannot contain the 1.0 s second it just admitted was possible. The
		// arithmetic is not drift: 1.0f/10.0f is 0.1f, sixty float32 additions of
		// it end at 5.9999968, BELOW the 6.0f the dawn timer compares against, so
		// the win is on frame 61 and the elapsed figure is 61.0 exactly.
		//
		// The contract that is actually worth pinning is not "60", it is "the two
		// clocks agree": at 1.0 s per frame, the seconds the night ran must equal
		// the frames it ran for. That holds for frame 60 and for frame 61, it does
		// not need a magic number, and it FAILS if the accumulator ever runs at a
		// different rate from the frame count — which is the defect the nominal
		// figure was standing in for.
		TestEqual(TEXT("and the wall clock agrees with the frame count — at 1.0 s per frame, the seconds "
			"the night ran must equal the frames it ran for, whether that is 60 or 61"),
			World.GameMode->GetNightElapsedSeconds(), static_cast<float>(Frames), 0.001f);
		// ⛔ THE HOUR IS ASSERTED WITH A TOLERANCE, NOT EQUAL TO 6.0, AND NOT BY
		// READING IT BACK OUT OF THE LOG LINE. Two separate mistakes lived here.
		//
		// (1) `TestEqual(..., GetCurrentGameHour(), 6.0f, 0.01f)` failed with
		//     "6.000000, but it was 6.099997". The win lands on the frame that
		//     first crosses 6.0, which at 1.0 s per frame is frame 61, not 60 —
		//     because sixty float32 additions of 0.1f reach 5.9999968 (see the
		//     win-then-death block for the full derivation). So 6.099997 is not
		//     drift, it is the clock being right and the expectation being a frame
		//     short. 0.6 is the honest bound: the win is at 6.0, and the observed
		//     overshoot is at most one coarse frame.
		//
		// (2) `WinLine.Contains("night_hours=6.0")` asserted the SAME quantity
		//     through the formatted text — which the comment immediately above
		//     (lines 1060-1065) explicitly says not to do, and then did. It failed
		//     for the same reason, and it is the worse of the two: %.3f formatting
		//     means "6.000" is printed for 5.9999968 as well as for 6.0, so the
		//     string is not even a faithful witness of the value. The value is
		//     checked through the getter, with a tolerance, and the LINE is
		//     checked for the fields it must carry — not for a number.
		TestEqual(TEXT("and the night is past dawn — the win frame, not exactly 6.0, because "
			"float32 accumulation of 60 x 0.1f lands at 5.9999968 (GameMode.cpp:1686, :1743)"),
			World.GameMode->GetCurrentGameHour(), 6.0f, 0.6f);
		TestTrue(TEXT("and the normalized progress is saturated"),
			World.GameMode->GetNightProgress() > 0.999f);
	}

	// --- a refused transition is logged, not swallowed ---
	{
		FScopedTerminalWorld World(TEXT("reachability_refusal_logged"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.GameMode->NotifyPlayerDied();
		// The second entry is the real double-caller case, and it must be
		// refused rather than restarting the beat.
		World.GameMode->NotifyPlayerDied();

		// Nothing in this block ticks, so nothing else would ever call this.
		// See VerifyCaptureIsLive for why the counts below are worthless without
		// it: a dead capture makes all four of them read 0 and look like four
		// separate production defects.
		World.VerifyObservationChannels();

		TestEqual(TEXT("a repeated death entry writes one refusal line"),
			World.CountAudit(GNRefusedToken), 1);
		TestEqual(TEXT("and the refusal names the entry point that was refused"),
			World.CountAudit(TEXT("call=NotifyPlayerDied")), 1);
		TestEqual(TEXT("and the refusal names the reason it was refused"),
			World.CountAudit(TEXT("reason=death_path_already_ran")), 1);

		// THE ANTI-COLLISION ASSERTION, and the reason it is here rather than as
		// an afterthought. A refusal line reports the state it refused IN, so if
		// it printed that under the same key as a real transition — "state=" —
		// then every counter reading " state=Jumpscare" would also be counting
		// refusals, and the whole one-transition-per-beat evidence this file
		// exists to establish would be unfalsifiable. The refusal key is
		// therefore `current_state=`, and both are pinned.
		TestEqual(TEXT("a refusal reports its state under 'current_state=', never 'state=' — "
			"or a counter on 'state=Jumpscare' would also be counting refusals"),
			World.CountAudit(TEXT("current_state=Jumpscare")), 1);
		TestEqual(TEXT("and ' state=Jumpscare' itself still counts exactly one, the real transition"),
			World.CountAudit(GNStateJumpscareToken), 1);

		// The rest of the anti-collision set, asserted ON THE REFUSAL LINE rather
		// than across the whole capture: the real Jumpscare line legitimately
		// carries trigger=, outcome= and event=None, so a whole-capture count
		// here would be measuring the wrong thing.
		//
		// FORMAT CHANNEL — the ledger can count refusals but cannot hand back the
		// refusal line, so the per-line field claims stay on the sink and are
		// gated on it being alive. The COUNTS above are on the ledger.
		if (World.RequireLogShape(TEXT("a refusal line's field set: current_state= but never trigger=/outcome=/event=")))
		{
			const FString RefusalLine = World.Sink->FirstContaining(GNRefusedToken);
			TestTrue(TEXT("a refusal line exists to inspect"),
				!RefusalLine.IsEmpty());
			TestFalse(TEXT("a refusal line carries no trigger= field, so a content assertion on a real line cannot be faked by one"),
				RefusalLine.Contains(TEXT("trigger="), ESearchCase::CaseSensitive));
			TestFalse(TEXT("a refusal line carries no outcome= field"),
				RefusalLine.Contains(TEXT("outcome="), ESearchCase::CaseSensitive));
			TestFalse(TEXT("a refusal line carries no event= field"),
				RefusalLine.Contains(TEXT("event="), ESearchCase::CaseSensitive));
			TestTrue(TEXT("but it does carry current_state=, so it says what it refused in"),
				RefusalLine.Contains(TEXT("current_state="), ESearchCase::CaseSensitive));
			TestTrue(TEXT("and it carries night_over=0, so a reader can tell the night is still running"),
				RefusalLine.Contains(TEXT("night_over=0"), ESearchCase::CaseSensitive));
		}

		// The load-bearing half: a refused SECOND entry must not have advanced the
		// night. The beat is still only 0 s in and the result has not been
		// recorded, so the night's outcome is still genuinely undecided — which
		// is what "the terminal state has a duration" means in the log.
		TestEqual(TEXT("and the result is still undecided, because the beat has not handed off yet"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Jumpscare));
		TestEqual(TEXT("so no loss has been recorded yet"),
			World.CountAudit(GNStateLoseToken), 0);
		TestEqual(TEXT("and no 'night failed' prose exists yet — a refusal is not a result, "
			"or a grep counting results would count one"),
			World.CountAudit(GNLoseProseToken), 0);
	}

	return true;
}

// ===========================================================================
// 2. IDEMPOTENCY
//    The state machine CAN be re-entered — TriggerDeath is called from two
//    places in one frame — so three entries must produce one transition and
//    logged refusals for the rest, for every terminal state.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTerminalIdempotencyTest,
	"NightWithGrandpa.GNTerminal.IdempotentUnderReentry",
	GNTerminalStateTestPrivate::GNTerminalTestFlags)

bool FGNTerminalIdempotencyTest::RunTest(const FString& Parameters)
{
	using namespace GNTerminalStateTestPrivate;

	FScopedTerminalWorld World(TEXT("idempotency"), *this);
	if (!World.IsUsable())
	{
		return World.SkipWithReason(World.UnusableReason());
	}

	// --- the beat, entered three ways at once ---
	// NotifyPlayerDied twice is the real double-caller case: TriggerDeath calls
	// it (GNCharacter.cpp:2349) and SetState(Attack) calls it again for the
	// no-pawn fallback (GNThreat.cpp:1650-1676), in the same frame.
	World.GameMode->NotifyPlayerDied();
	World.GameMode->NotifyPlayerDied();
	// Plus a direct call, standing in for a level's chase trigger firing twice.
	World.GameMode->BeginJumpscare(FName(TEXT("test_third_entry")));

	// This whole test drives the machine by direct calls and never ticks, so
	// nothing else would check the capture. See VerifyCaptureIsLive: without it
	// every count below reads 0 and the whole file's evidence evaporates silently.
	World.VerifyCaptureIsLive();

	TestEqual(TEXT("three entries to the beat still produce one Jumpscare transition"),
		World.CountAudit(GNStateJumpscareToken), 1);
	TestEqual(TEXT("the two extra entries were both refused, and both refusals were logged (ledger: 0 -> 2)"),
		World.CountAudit(GNRefusedToken), 2);
	TestEqual(TEXT("the beat did not restart, so the night is still lost not lost-again"),
		StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Jumpscare));
	// THE assertion the unanchored token would have broken: there are two
	// refusal lines in this capture, and BOTH of them contain the substring
	// "state=Jumpscare" as the tail of "current_state=Jumpscare". Without the
	// leading space in the token this would read 3.
	TestEqual(TEXT("and the anchored token counts only the real transition, not the two refusals that share its text"),
		World.CountAudit(TEXT("current_state=Jumpscare")), 2);

	// --- the hand-off, then the result, each entered three times ---
	World.GameMode->CommitDeath(FName(TEXT("test_first_commit")));
	World.GameMode->CommitDeath(FName(TEXT("test_second_commit")));
	World.GameMode->CommitDeath(FName(TEXT("test_third_commit")));

	TestEqual(TEXT("three commits still produce one Death transition"),
		World.CountAudit(GNStateDeathToken), 1);
	// Only the two EXTRA commits are refused. TickJumpscare is not one of them:
	// it commits from inside the beat's own Tick, and by the time it does,
	// TerminalState is still Jumpscare, so it is the legal hand-off rather than
	// a re-entry. That is why the ledger below is 2 (beat) + 2 (commit) = 4 and
	// not 5.
	TestEqual(TEXT("the two extra commits were both refused and logged (ledger: 2 -> 4)"),
		World.CountAudit(GNRefusedToken), 4);

	// ResolveLose is reached by CommitDeath already, so it is latched. Three more
	// calls must change nothing at all.
	World.GameMode->ResolveLose(FName(TEXT("test_lose_1")));
	World.GameMode->ResolveLose(FName(TEXT("test_lose_2")));
	World.GameMode->ResolveLose(FName(TEXT("test_lose_3")));

	TestEqual(TEXT("a result cannot be re-recorded: one Lose transition in total"),
		World.CountAudit(GNStateLoseToken), 1);
	TestEqual(TEXT("and a win cannot be declared over a recorded loss"),
		World.CountAudit(GNStateWinToken), 0);
	TestEqual(TEXT("the terminal state is still the loss"),
		StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));
	TestEqual(TEXT("and the three extra ResolveLose calls were all refused (ledger: 4 -> 7)"),
		World.CountAudit(GNRefusedToken), 7);

	// --- the win resolvers, three times each, on a night that is already lost ---
	// Ledger, so the numbers below are checkable rather than magic:
	//   2  two extra entries to the beat
	//   2  two extra commits
	//   3  three extra ResolveLose calls        -> 7
	//   3  three ResolveWin calls              -> 10
	//   1  a scare after the result            -> 11
	World.GameMode->ResolveWin(FName(TEXT("test_win_1")));
	World.GameMode->ResolveWin(FName(TEXT("test_win_2")));
	World.GameMode->ResolveWin(FName(TEXT("test_win_3")));
	TestEqual(TEXT("three win attempts on a lost night produce no win transition"),
		World.CountAudit(GNStateWinToken), 0);
	TestEqual(TEXT("and all three were logged as refusals (ledger: 7 -> 10)"),
		World.CountAudit(GNRefusedToken), 10);

	// A scare attempted after the result is also refused, so the beat cannot
	// restart the night after it has ended.
	World.GameMode->BeginJumpscare(FName(TEXT("test_scare_after_result")));
	TestEqual(TEXT("a scare after the result is refused and logged, not played (ledger: 10 -> 11)"),
		World.CountAudit(GNRefusedToken), 11);
	TestEqual(TEXT("and it produced no second Jumpscare transition"),
		World.CountAudit(GNStateJumpscareToken), 1);
	TestEqual(TEXT("and the beat did not restart — the night is still lost, not lost-again"),
		World.GameMode->GetJumpscareRemaining(), 0.0f, 0.0001f);

	// The ledger is a total, not a running guess: eleven refusals, one of each
	// real transition, and nothing else. Stated as one assertion so a change
	// that adds or swallows a refusal is visible as a single number.
	TestEqual(TEXT("the whole capture holds exactly one transition of each kind and nothing else"),
		World.CountAudit(GNStateJumpscareToken)
			+ World.CountAudit(GNStateDeathToken)
			+ World.CountAudit(GNStateWinToken)
			+ World.CountAudit(GNStateLoseToken), 3);

	return true;
}

// ===========================================================================
// 3. MUTUAL EXCLUSION, BOTH DIRECTIONS
//    A win and a loss are the night's single result. Whichever lands first
//    owns the night; the other must be refused and logged.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTerminalMutualExclusionTest,
	"NightWithGrandpa.GNTerminal.WinAndLoseAreMutuallyExclusive",
	GNTerminalStateTestPrivate::GNTerminalTestFlags)

bool FGNTerminalMutualExclusionTest::RunTest(const FString& Parameters)
{
	using namespace GNTerminalStateTestPrivate;

	// --- win first, then a death ---
	{
		FScopedTerminalWorld World(TEXT("exclusive_win_then_death"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;

		// ⛔ 120 FRAMES, NOT 60, AND THE REASON IS FLOAT32, NOT A CHANGE OF
		// DESIGN. This used to be TickFrames(60, 1.0f) — sixty seconds of wall
		// time, which is nominally exactly six game hours at 10 s per game hour.
		// It did not win the night, and the reason is that the accumulation does
		// not land on 6.0:
		//
		//   GrandpaNightGameMode.cpp:1686  CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;
		//   GrandpaNightGameMode.cpp:1743  if (CurrentGameHour >= 6.0f) { ResolveWin(...); }
		//
		// 1.0f / 10.0f is 0.1f, which is 0.100000001490116119384765625, not
		// 0.1. Sixty float32 additions of it end at 5.9999968, which is BELOW
		// 6.0f. So the comparison at :1743 is false on frame 60, the night does
		// not end, and — this is the part that made the failure so confusing —
		// the log line printed later says "night_hours=6.000" anyway, because
		// LogTerminal formats with %.3f and 5.9999968 rounds to 6.000
		// (GrandpaNightGameMode.cpp:3508). The log looked like proof of a win
		// that had not happened.
		//
		// The comment further up this file claimed sixty additions of 0.1f reach
		// 6.00000008940697, i.e. ABOVE 6.0. That measurement was wrong, and the
		// run log settled it: the win line in this very block's window reads
		// "night_hours=6.000 elapsed_s=60.000" for the frames that DID cross,
		// while this block's own world never wrote one at all.
		//
		// 120 frames is 12 game hours' worth: it crosses 6.0 on frame 61 and
		// then keeps ticking, which is also what makes the "a death after the
		// win is refused" half of this test meaningful — it runs against a world
		// that has genuinely finished.
		World.TickFrames(120, 1.0f);
		World.VerifyObservationChannels();
		TestEqual(TEXT("the night is won"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));

		// Now the threat catches a corpse that does not exist. Every entry point.
		World.GameMode->NotifyPlayerDied();
		World.GameMode->BeginJumpscare(FName(TEXT("test_scare_after_win")));
		World.GameMode->CommitDeath(FName(TEXT("test_commit_after_win")));
		World.GameMode->ResolveLose(FName(TEXT("test_lose_after_win")));

		TestEqual(TEXT("the win survived a death: still Win"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));
		TestEqual(TEXT("no loss was recorded"),
			World.CountAudit(GNStateLoseToken), 0);
		TestEqual(TEXT("no death was committed"),
			World.CountAudit(GNStateDeathToken), 0);
		TestEqual(TEXT("no scare was started"),
			World.CountAudit(GNStateJumpscareToken), 0);
		TestEqual(TEXT("and all four attempts were logged as refusals"),
			World.CountAudit(GNRefusedToken), 4);
		TestEqual(TEXT("the night's result prose still reads as survived, not failed"),
			World.CountAudit(GNLoseProseToken), 0);
		TestEqual(TEXT("and the result read agrees"),
			OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::Survived));
	}

	// --- loss first, then a dawn ---
	{
		FScopedTerminalWorld World(TEXT("exclusive_death_then_win"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;

		World.GameMode->NotifyPlayerDied();
		World.TickFrames(60, 1.0f);   // the night clock is stopped by the death

		TestEqual(TEXT("the night is lost"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));

		// A direct attempt to resolve a win, which the dawn timer itself can no
		// longer make: the death latched stopped the clock in the 60 frames
		// above, so the win has to be asked for. It must be refused.
		World.GameMode->ResolveWin(FName(TEXT("test_win_after_death")));

		TestEqual(TEXT("the loss survived a win: still Lose"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));
		TestEqual(TEXT("no win was recorded"),
			World.CountAudit(GNStateWinToken), 0);
		TestEqual(TEXT("the night's result prose still reads as failed, not survived"),
			World.CountAudit(GNWinProseToken), 0);
		TestEqual(TEXT("and the refusal says why — a death beat is in progress, or a night with a result"),
			World.CountAudit(TEXT("reason=night_already_has_a_result")), 1);

		// The clock itself: after a death, 600 further frames must not produce a
		// win, because Tick returns on bNotifiedDeath before the clock advances.
		// This is the load-bearing half of mutual exclusion — the other half is
		// the latch, and this is the one that stops the win from being *reached*.
		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;
		World.TickFrames(600, 1.0f);
		TestEqual(TEXT("600 further seconds of ticking after a death produce no win"),
			World.CountAudit(GNStateWinToken), 0);
		TestEqual(TEXT("and the night is still lost"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));

		// And the clock really did STOP rather than spin — and the exact figure is
		// ZERO, not 60 and not 1.0. NotifyPlayerDied latches bNotifiedDeath
		// BEFORE it opens the scare beat (GrandpaNightGameMode.cpp:2834-2851), and
		// Tick's early-out on `bNightOver || bNotifiedDeath` (:1651) sits ABOVE
		// the `CurrentGameHour +=` / `NightElapsedSeconds +=` pair (:1686, :1693).
		// So the night clock never advanced by so much as one frame after the
		// death: the scare beat and the chase update run above the early-out,
		// the clock does not. Asserting zero rather than "small" is the point —
		// a stop that left the clock running would be a different, quieter bug.
		TestEqual(TEXT("and the wall clock never started — the death stops the night clock above its own accumulator"),
			World.GameMode->GetNightElapsedSeconds(), 0.0f, 0.0001f);
		TestEqual(TEXT("and the game hour is still midnight, so the dawn timer was never even approached"),
			World.GameMode->GetCurrentGameHour(), 0.0f, 0.0001f);
	}

	return true;
}

// ===========================================================================
// 4. THE DAWN TIMER
//    Two separate properties, asserted separately because they fail
//    differently:
//
//    a) EXACTLY ONE WIN, however the frames land. One 60 s frame, eight hundred
//       0.1 s frames (200 of them past the win), and one 1000 s frame (a gross
//       overshoot of 100 game hours) must each produce exactly one win, and
//       further frames after it must produce none.
//    b) TIME BASED, NOT FRAME-COUNT BASED. The same wall time split into 60
//       frames of 1.0 s and into 3600 frames of 1/60 s must reach the same game
//       hour. A frame-count clock would make the 3600-frame case overshoot by
//       60x and this assertion is the only thing here that can tell the two
//       designs apart.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDawnTimerTest,
	"NightWithGrandpa.GNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce",
	GNTerminalStateTestPrivate::GNTerminalTestFlags)

bool FGNDawnTimerTest::RunTest(const FString& Parameters)
{
	using namespace GNTerminalStateTestPrivate;

	// --- (a1) one frame that is exactly the whole night ---
	{
		FScopedTerminalWorld World(TEXT("dawn_single_exact_frame"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}
		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;

		World.TickFrames(1, GNTestNightSeconds);

		TestEqual(TEXT("a single frame of exactly the night length wins"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));
		TestEqual(TEXT("and writes exactly one win line"),
			World.CountAudit(GNStateWinToken), 1);
		TestTrue(TEXT("the night is over"),
			World.GameMode->IsNightOver());
	}

	// --- (a2) many small frames, and 200 of them PAST the win ---
	{
		FScopedTerminalWorld World(TEXT("dawn_many_frames"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}
		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;

		// 600 x 0.1 s == 60 s, plus 200 extra frames PAST the win, to prove the
		// latch holds and the night cannot win twice. 800 ticks of 0.1 s is 8
		// game hours, so this run crosses dawn with room to spare even with the
		// float32 drift described in the win-then-death block.
		World.TickFrames(800, 0.1f);

		TestEqual(TEXT("800 frames of 0.1s win the night"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));
		TestEqual(TEXT("and 200 frames past the win add no second win line"),
			World.CountAudit(GNStateWinToken), 1);
		// ±0.25 s, not ±0.05 s. The win lands on whichever 0.1 s frame first
		// pushes the accumulated hour past 6.0, and the accumulation drifts, so
		// that frame is 600 or 601 and the elapsed figure is 60.0 or 60.1. A 0.05
		// window cannot contain both; a 0.25 window can, and still bounds the
		// claim to 200x tighter than anything a frame-count clock could satisfy
		// (that would need 3600).
		TestEqual(TEXT("and the elapsed wall time stopped at the win, not at the end of the run"),
			World.GameMode->GetNightElapsedSeconds(), GNTestNightSeconds, 0.25f);
	}

	// --- (a3) a gross overshoot in one frame ---
	{
		FScopedTerminalWorld World(TEXT("dawn_gross_overshoot"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}
		World.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;

		// 1000 s at 10 s/game-hour is 100 game hours — 16x past dawn. A frame
		// this large is what a loading hitch looks like, and it is the frame a
		// naive `if (Hour >= 6) { FinishNight(); }` would survive and a naive
		// `while` loop would not.
		World.TickFrames(1, 1000.0f);
		World.TickFrames(50, 1000.0f);

		TestEqual(TEXT("a 16x overshoot in a single frame still wins exactly once"),
			World.CountAudit(GNStateWinToken), 1);
		TestEqual(TEXT("and the state is the win"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));

		// The elapsed figure is the wall time AT THE WIN, not the wall time of
		// the whole run. That is the useful semantic: it is the answer to "how
		// long into the night did this happen", and it is why the 50 extra
		// frames above add nothing. Tick returns on bNightOver before the
		// accumulator, so the clock stops on the winning frame.
		TestEqual(TEXT("elapsed wall time reports the moment the win landed, and stops there"),
			World.GameMode->GetNightElapsedSeconds(), 1000.0f, 0.01f);
	}

	// --- (b) frame-rate independence: the same wall time, two frame rates ---
	{
		// 120 frames of 1.0 s (a 1 fps slideshow).
		FScopedTerminalWorld Coarse(TEXT("dawn_frame_rate_1fps"), *this);
		if (!Coarse.IsUsable())
		{
			return Coarse.SkipWithReason(Coarse.UnusableReason());
		}
		Coarse.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;
		Coarse.TickFrames(120, 1.0f);
		const float CoarseHour = Coarse.GameMode->GetCurrentGameHour();
		const float CoarseProgress = Coarse.GameMode->GetNightProgress();
		const float CoarseElapsed = Coarse.GameMode->GetNightElapsedSeconds();

		// 7200 frames of 1/60 s (60 fps) — the same 120 seconds of wall time.
		FScopedTerminalWorld Fine(TEXT("dawn_frame_rate_60fps"), *this);
		if (!Fine.IsUsable())
		{
			return Fine.SkipWithReason(Fine.UnusableReason());
		}
		Fine.GameMode->RealSecondsPerGameHour = GNTestSecondsPerGameHour;
		Fine.TickFrames(120 * 60, 1.0f / 60.0f);
		const float FineHour = Fine.GameMode->GetCurrentGameHour();
		const float FineProgress = Fine.GameMode->GetNightProgress();
		const float FineElapsed = Fine.GameMode->GetNightElapsedSeconds();

		// 120, NOT 60, IN BOTH CASES. Sixty is the nominal night length and it is
		// NOT enough: see the long comment in the win-then-death block above.
		// Sixty float32 additions of 0.1f end at 5.9999968, below the 6.0f the
		// dawn test compares against (GrandpaNightGameMode.cpp:1743), so a 60-frame
		// run simply does not win. The previous version of this block asserted
		// "the 1 fps night is won" after 60 frames and read 0.

		TestEqual(TEXT("the 1 fps night is won"),
			StateToInt(Coarse.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));
		TestEqual(TEXT("the 60 fps night is won"),
			StateToInt(Fine.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Win));

		// ⛔ THE FRAME-RATE-INDEPENDENCE CLAIM IS ABOUT THE SATURATION AND THE
		// WALL CLOCK, NOT ABOUT Two FLOATs LANDING ON THE SAME VALUE. A
		// frame-count clock would put the 60 fps case at 7200 game hours and the
		// 1 fps case at 120, and the previous version of this block tried to
		// catch that by asserting `CoarseHour == FineHour` to 0.01. It cannot
		// work, and for a structural reason rather than a tolerance one: once a
		// night is won, Tick returns on bNightOver BEFORE the accumulators
		// (GrandpaNightGameMode.cpp:1651, above :1686 and :1693), so each world
		// stops on whatever frame first crossed 6.0. The 1 fps run can only land
		// that on a whole second; the 60 fps run lands within 1/60 s of the same
		// instant. The two clocks are therefore correct and the two FINAL VALUES
		// are legitimately about a second apart.
		//
		// So the claim is stated as three things that a frame-count clock cannot
		// satisfy, and each is exact:
		//   * both saturate — progress is exactly 1.0, so neither ran on to 120 or
		//     7200 game hours;
		//   * both are past dawn — the hour is at least 6.0, not 120 and not 7200;
		//   * both stopped at the win, at the same WALL time to within one coarse
		//     frame, which is the most a 1 fps run can resolve and is the real
		//     bound on this claim.
		TestEqual(TEXT("the 1 fps run saturates at exactly 1.0 progress, so its clock did not run to 120 game hours"),
			CoarseProgress, 1.0f, 0.0001f);
		TestEqual(TEXT("the 60 fps run saturates at exactly 1.0 progress, so its clock did not run to 7200 game hours"),
			FineProgress, 1.0f, 0.0001f);
		TestTrue(TEXT("both clocks are past dawn and neither ran on: a frame-count clock would report 120 and 7200"),
			CoarseHour >= 6.0f && CoarseHour < 8.0f && FineHour >= 6.0f && FineHour < 8.0f);
		TestTrue(
			*FString::Printf(TEXT("both stop at the same WALL time — 1 fps at %.3f s, 60 fps at %.3f s, "
								  "which is within the one whole second a 1 fps run can resolve"),
				CoarseElapsed, FineElapsed),
			FMath::Abs(CoarseElapsed - FineElapsed) <= 1.05f);
	}

	// --- the guard against a non-positive rate ---
	// DeltaSeconds / 0 is an infinity, and inf >= 6.0f is true on the first
	// frame: a night that ends instantly and calls itself a win. One
	// EditAnywhere float is all it takes, so the divide is guarded.
	{
		FScopedTerminalWorld World(TEXT("dawn_zero_rate_is_stalled"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.GameMode->RealSecondsPerGameHour = 0.0f;

		// ⛔ DECLARED BEFORE THE FIRST TICK, and it is the only line in this file
		// that does this. Every other block in it exists to show transitions, so
		// a ledger that reads empty after a tick is a real finding and
		// VerifyAuditIsLive reports it as an error. This block exists to show the
		// ABSENCE of a transition, so an empty ledger is its expected result and
		// reporting it as "a defect in the game mode" blamed production for the
		// test's own subject. The positive control at the end of this block is
		// what replaces the check, and it is the check that actually means
		// something here.
		World.bExpectTransitions = false;

		World.TickFrames(120, 1.0f);

		TestEqual(TEXT("a zero rate stalls the night instead of winning it on frame one"),
			StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::None));
		TestEqual(TEXT("and no win line was written"),
			World.CountAudit(GNStateWinToken), 0);
		TestFalse(TEXT("and the night is not over"),
			World.GameMode->IsNightOver());
		TestTrue(TEXT("and the game hour has not moved off midnight"),
			World.GameMode->GetCurrentGameHour() == 0.0f);
		// The stall has to be reported, once, or a broken night is a silent one.
		// bLoggedBadClockRate exists for exactly this (GrandpaNightGameMode.h:1192).
		//
		// ⚠ PURE FORMAT CLAIM, AND THE GATE IS LOAD-BEARING HERE RATHER THAN
		// COSMETIC. This line is a bare UE_LOG at GrandpaNightGameMode.cpp:1667, not
		// a LogTerminal line, so the audit ledger does not hold it and it can only
		// be read off the sink.
		if (World.RequireLogShape(TEXT("the stalled clock's own warning, exactly once")))
		{
			TestEqual(TEXT("and the stalled clock says so in the log, once"),
				World.Sink->CountContainingExact(TEXT("night clock stalled")), 1);
		}

		// ⛔ THE POSITIVE CONTROL, AND IT IS WHAT MAKES THE TWO COUNTS ABOVE
		// EVIDENCE. This is the one phase in the file that expects NOTHING to be
		// written, and an empty expectation cannot distinguish "the game correctly
		// wrote nothing" from "the observation channel is dead" — both read as an
		// empty ledger and an empty sink. So the phase first drives one real
		// transition, which proves both channels are live at this point in the
		// phase, and only then are the zero counts worth anything.
		//
		// BeginJumpscare is the right probe: from TerminalState == None and
		// bNightOver == false it is the legal entry (GrandpaNightGameMode.cpp:1811,
		// :1821 are the two guards that would refuse it), it writes a real
		// " state=Jumpscare" line into the ledger, and it happens AFTER every
		// stalled frame, so it cannot have influenced the clock assertions above.
		World.GameMode->BeginJumpscare(FName(TEXT("test_positive_control")));
		TestTrue(TEXT("POSITIVE CONTROL: the ledger is live, so the 'no win line' count above is a real "
			"absence and not a dead channel"),
			World.GameMode->IsTerminalAuditLive());
		TestEqual(TEXT("and the ledger really did take the control transition"),
			World.CountAudit(GNStateJumpscareToken), 1);
		TestEqual(TEXT("and even with the channel proven live, the stall still wrote no win"),
			World.CountAudit(GNStateWinToken), 0);
	}

	return true;
}

// ===========================================================================
// 5. THE JUMPSCAR HAND-OFF LANDS IN DEATH
//    Separated from test 1 because it is the one property with a DURATION in
//    it, and a duration is the thing that silently collapses to zero: a beat
//    that hands off in the same frame it starts looks identical to a correct one
//    if you only check the end state.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNJumpscareHandoffTest,
	"NightWithGrandpa.GNTerminal.JumpscareHasADurationAndHandsOffToDeath",
	GNTerminalStateTestPrivate::GNTerminalTestFlags)

bool FGNJumpscareHandoffTest::RunTest(const FString& Parameters)
{
	using namespace GNTerminalStateTestPrivate;

	FScopedTerminalWorld World(TEXT("jumpscare_handoff"), *this);
	if (!World.IsUsable())
	{
		return World.SkipWithReason(World.UnusableReason());
	}

	// A non-default duration, so the test cannot pass by matching the default.
	World.GameMode->JumpscareDuration = 2.0f;

	World.GameMode->NotifyPlayerDied();

	// The beat exists. Asserted immediately, before any Tick: a hand-off that
	// happened inside NotifyPlayerDied would have missed this.
	TestEqual(TEXT("the scare beat is the state right after the death is reported"),
		StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Jumpscare));
	TestTrue(TEXT("IsJumpscarePlaying agrees"),
		World.GameMode->IsJumpscarePlaying());
	TestEqual(TEXT("the full configured duration is still on the clock"),
		World.GameMode->GetJumpscareRemaining(), 2.0f, 0.001f);
	TestEqual(TEXT("GetJumpscareElapsed has not moved yet"),
		World.GameMode->GetJumpscareElapsed(), 0.0f, 0.001f);

	// Half the beat: still playing, and specifically NOT yet dead. The
	// GetTerminalState value is the discriminator — Death and Lose are the two
	// states it must not be in yet.
	World.TickFrames(1, 1.0f);
	TestEqual(TEXT("halfway through the beat it is still the scare"),
		StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Jumpscare));
	TestFalse(TEXT("the night still has no result, so the clock is stopped and cannot win during the scare"),
		World.GameMode->IsNightOver());
	TestEqual(TEXT("no death has been committed yet"),
		World.CountAudit(GNStateDeathToken), 0);
	TestEqual(TEXT("no loss has been recorded yet"),
		World.CountAudit(GNStateLoseToken), 0);

	// The remaining half. 1.0 + 1.0 = 2.0, which meets the duration.
	World.TickFrames(1, 1.0f);

	// Lose, NOT Death. This is the single assertion the reconstruction had to
	// change, and the reason is the shipped code, not a preference: CommitDeath
	// sets TerminalState = Death, fires OnDeathCommitted, and then calls
	// ResolveLose, which sets TerminalState = Lose (GrandpaNightGameMode.cpp
	// :1885-1936). By the time this Tick returns, the chain has finished and the
	// state a caller can see is Lose. Death is what a death screen reads from
	// INSIDE its own hook, and it stays readable afterwards in the log line —
	// which is asserted two lines down, and which is why the enum's own comment
	// says so (GrandpaNightGameMode.h:56-63).
	//
	// The mangled copy asserted Death here and Lose a few lines later. Those
	// cannot both be true, and Lose is the one the code actually leaves behind.
	TestEqual(TEXT("the hand-off resolves the night as a loss, because CommitDeath calls ResolveLose itself"),
		StateToInt(World.GameMode->GetTerminalState()), StateToInt(EGNTerminalState::Lose));
	TestFalse(TEXT("and Death is NOT left readable as the state — it never persists past the same call chain"),
		World.GameMode->GetTerminalState() == EGNTerminalState::Death);
	TestEqual(TEXT("Death was written exactly once"),
		World.CountAudit(GNStateDeathToken), 1);
	TestFalse(TEXT("the beat is no longer playing"),
		World.GameMode->IsJumpscarePlaying());
	TestTrue(TEXT("the night has a result"),
		World.GameMode->IsNightOver());
	TestEqual(TEXT("and the result read agrees"),
		OutcomeToInt(World.GameMode->GetNightOutcome()), OutcomeToInt(EGNNightOutcome::Caught));
	TestEqual(TEXT("GetJumpscareRemaining is zero once the beat is over, not stale"),
		World.GameMode->GetJumpscareRemaining(), 0.0f, 0.0001f);

	// The Death line's own trigger, which is the hand-off and not
	// `threat_attack` — the death beat is committed BY the scare finishing.
	// FORMAT CHANNEL: the ledger counts the " state=Death" line but cannot hand
	// it back, so the per-line field claims are gated on the sink. The COUNT of
	// that line is on the ledger, two assertions up.
	if (World.RequireLogShape(TEXT("the state=Death line's trigger, and its lack of result prose")))
	{
		const FString DeathLine = World.Sink->FirstContaining(GNStateDeathToken);
		TestTrue(TEXT("a state=Death line exists to inspect"),
			!DeathLine.IsEmpty());
		TestTrue(TEXT("and it names the hand-off that produced it"),
			DeathLine.Contains(TEXT("trigger=jumpscare_handoff"), ESearchCase::CaseSensitive));
		// And it deliberately does NOT carry the result prose: that belongs to the
		// loss line alone, or a grep counting results counts one death twice
		// (GrandpaNightGameMode.cpp:3462-3522).
		TestFalse(TEXT("and the death line carries no result prose, or a result counter would count one death twice"),
			DeathLine.Contains(GNLoseProseToken, ESearchCase::CaseSensitive));

		// The hand-off line names the destination, so "the beat ended" and "the beat
		// ended IN death" are distinguishable in the log. This one is written with a
		// bare UE_LOG at GrandpaNightGameMode.cpp:1791 and is therefore never in the
		// audit ledger at all — a pure format claim, and the reason the gate exists.
		TestTrue(TEXT("the beat's completion line names the state it handed off to"),
			World.Sink->FirstContaining(GNJumpscareHandoffToken).Contains(
				TEXT("handed_off_to=Death"), ESearchCase::CaseSensitive));
	}

	// And a beat longer than the world will ever tick still hands off: the
	// hand-off is driven by the beat's own elapsed time, not by a frame count,
	// so a paused world freezes the beat rather than skipping it.
	World.TickFrames(100, 1000.0f);
	TestEqual(TEXT("and further ticking cannot hand off twice"),
		World.CountAudit(GNStateDeathToken), 1);
	TestEqual(TEXT("nor produce a second result line"),
		World.CountAudit(GNStateLoseToken), 1);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
