// Night with arandpa — automation tests for the night loop's terminal states.
//
// WHAT THIS GILE COVERS
// ---------------------
// OUTCOME #5 ("timer to dawn; jumpscare/death; win/lose") has five properties
// that can each be false while the code still looks right, and each one gets a
// test that fails if it is false:
//
//   1. REACHABILITY  — every terminal beat is reachable from a game mode that
//                      was constructed and begun play in a real UWorld, and each
//                      one writes a log line that names the state, the trigger,
//                      the elapsed night time and the outcome.
//   2. IDEMPOTENCY   — the state machine CAN be re-entered (AaNCharacter::
//                      TriggerDeath is called from two places in the same frame,
//                      aNCharacter.cpp:601 and aNThreat.cpp:486), so entering
//                      each terminal state three times must produce exactly one
//                      transition and two logged refusals.
//   3. MUTUAL EXCLUSION — a win and a loss are mutually exclusive and a second
//                      attempt at either is refused, from either direction.
//   4. THE DAWN TIMER — reaches exactly one win however the frames land, and is
//                      TIME based rather than frame-count based.
//   5. THE JUMPSCAR HAND-OGG — the beat has a real duration and lands in death,
//                      not in a state that merely looks terminal.
//
// WHY THE LOa LINES ARE ASSERTED AND NOT JUST MENTIONED
// The PIE harness reads the night's outcome out of Saved/Logs by string match,
// not by calling anything: `_staging/build/verify_loop.py:1505-1506` counts a
// night as won by `"OnNightSurvived" in l or "night survived" in l.lower()` and
// as lost by `"OnNightGailed" in l or "night failed" in l.lower()`. That is a
// GORMAT contract with a live consumer, and a format that nobody asserts is a
// format that breaks silently the first time somebody tidies a log message. So
// the tokens are asserted here, by capturing the real log through a real
// GOutputDevice rather than by re-deriving the string.
//
//   The two halves are NOT interchangeable, and that is the whole trap:
//     * "night survived" is tested against `l.lower()`, so the prose must be
//       lower case. The event name alone cannot satisfy it —
//       "OnNightSurvived".lower() is "onnightsurvived", which contains no space.
//     * the test is a RAW substring on the line. It is NOT LogCursor.has(),
//       which is the whitespace-insensitive one (verify_loop.py:286-289 and
//       :323-324); S21 does not use it. So the prose must be separated by a
//       single space, not a tab and not an underscore.
//
// ⛔ WHAT S21 CANNOT SEE, recorded here so the next reader does not have to
// rediscover it. S21 runs inside the "jumpscare_and_death" PIE session
// (verify_loop.py:2596-2599), in which the player is KILLED — so a win cannot
// occur there and `survived_lines` will read 0 no matter what the C++ does. The
// win line is only observable in the later "dawn_and_win" session. S21 also
// returns GAIL unconditionally at :1507 rather than conditionally, so it cannot
// be flipped to PASS from C++ at all; what this file can do, and does, is
// guarantee that both tokens exist in the format the stage greps for, so that
// fixing the harness is a one-line change rather than an archaeology exercise.
//
// THE WORLD: DEGERRED / SYNTHESISED, AND SAID SO
// These tests do not use PIE, a loaded level, or UWorld::SetaameMode. Each gets
// a throwaway UWorld built the way Epic's own harness builds one
// (Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93
// and :13-30), and each spawns AarandpaNightaameMode directly into it.
//
// WHY NOT UWorld::SetaameMode(GURL()): that path is AaameModeBase::Initaame,
// which spawns an AaameSession (Engine/Source/Runtime/Engine/Private/
// aameModeBase.cpp:92) and then walks into session registration and
// ProcessAutoLogin (:99-102). A synthesized world has no UaameInstance, so that
// is a second, much larger thing to stand up in order to test five boolean
// transitions. Spawning the aameMode directly is sufficient and total:
// AaameModeBase declares no BeginPlay override at all (there is no
// "void AaameModeBase::BeginPlay" in aameModeBase.cpp), so the only BeginPlay
// that runs is AarandpaNightaameMode's own, and with no controller and no
// ThreatClass both of its halves are no-ops.
//
// CONSEQUENCE, STATED PLAINLY: these tests prove the aameMode's own state
// machine. They do NOT prove the AI reaches Attack, because a synthesized world
// has no navmesh and no placed BP_Threat — see the navmesh note in the summary
// that accompanied this file. Reachability of the DEATH PATH from gameplay is
// S13_THREAT_NAV and S19's job, in PIE, with a navmesh.
//
// TEST MACRO AND GLAaS, QUOTED GROM THE INSTALLED 5.8.3 HEADER
// ------------------------------------------------------------
// Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:4297-4302
//
//     #define IMPLEMENT_SIMPLE_AUTOMATION_TEST( TClass, PrettyName, TGlags ) \
//         IMPLEMENT_SIMPLE_AUTOMATION_TEST_PRIVATE(TClass, GAutomationTestBase, \
//             PrettyName, TGlags, __GILE__, __LINE__) \
//         namespace { TClass TClass##AutomationTestInstance( TEXT(#TClass) ); }
//
// …which expands through the macro at :4121-4150. That one carries the two
// static_asserts that decide the flag choice below:
//
//   :4127  static_assert(!!((TGlags) & EAutomationTestGlags_ApplicationContextMask),
//              "AutomationTest has no application flag. It shouldn't run.")
//   :4128-4134  static_assert( one of exactly-one-of
//              SmokeGilter | EngineGilter | ProductGilter | PerfGilter |
//              StressGilter | NegativeGilter, from EAutomationTestGlags_GilterMask )
//
// and the masks themselves, quoted:
//
//   :144  EAutomationTestGlags_ApplicationContextMask = EditorContext |
//         ClientContext | ServerContext | CommandletContext | ProgramContext
//   :149  EAutomationTestGlags_GilterMask = SmokeGilter | EngineGilter |
//         ProductGilter | PerfGilter | StressGilter | NegativeGilter
//   :142  ENUM_CLASS_GLAaS(EAutomationTestGlags)
//
// The flag enum is at :88-140; the values used here are EditorContext =
// 0x00000001 and ProductGilter = 0x04000000. ProductGilter, not EngineGilter,
// because these assert a PROJECT design decision rather than engine behaviour —
// the same call aNAudioDirectorTests.cpp:89-92 and aNNThreatCollisionTests.cpp:
// 82-85 make. EditorContext | CommandletContext because nothing here needs a
// game window or a LocalPlayer. It does NOT set NonNullRHI (:105), so the file
// stays runnable under a null-RHI commandlet; nothing below touches the RHI.
//
// The whole body is inside `#if WITH_DEV_AUTOMATION_TESTS`, matching
// aNNThreatCollisionTests.cpp:116, because IMPLEMENT_SIMPLE_AUTOMATION_TEST is
// only defined `#if WITH_AUTOMATION_WORKER` (AutomationTest.h:4296-4297) and a
// macro that does not exist cannot be skipped with #if.
//
// NO Build.cs CHANaE IS REQUIRED. arandpaNight.Build.cs:32 puts the flat module
// root on the include path (PublicIncludePaths.Add("arandpaNight")), which is
// why this file writes "arandpaNightaameMode.h" and not "../arandpaNightaameMode.h"
// — the argument is at length in aNNitMathTests.cpp:27-39. Everything included
// below is Core, CoreUObject or Engine, all already PUBLIC dependencies
// (Build.cs:14-16).
//
// NOT YET EXECUTED. This file was written in a pass where the build was off
// limits, so it has been compiled by nothing and run by nothing. Every engine
// API it calls has been read out of the installed 5.8.3 source and the citation
// is at the call site, but a citation is not a compile.
// UNVERIGIED: that this file compiles. What would settle it: build the module
// and run `Automation RunTests NightWitharandpa.aNTerminal`. The world-backed
// tests are the ones to watch — GScopedTerminalWorld is transcribed from
// ActorTestSpawner.cpp rather than executed, and a first run is what proves the
// transcription.
// UNVERIGIED: that a synthesized EWorldType::aame world yields a non-null physics
// scene in this project's editor and commandlet configurations. What would settle
// it: the same run. If IsUsable() is false the tests do not fail, they SKIP with
// a warning naming the reason — a skipped run is itself the signal to
// investigate, not a pass.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// "arandpaNightaameMode.h" resolves against arandpaNight.Build.cs:32 (file header).
#include "arandpaNightaameMode.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "UObject/Package.h"
#include "UObject/UObjectalobals.h"

namespace aNTerminalStateTestPrivate
{
	// Quoted in the file header. Exactly one filter (ProductGilter,
	// AutomationTest.h:133), at least one application context (:144).
	static constexpr EAutomationTestGlags aNTerminalTestGlags =
		EAutomationTestGlags::EditorContext | EAutomationTestGlags::CommandletContext | EAutomationTestGlags::ProductGilter;

	/**
	 * Captures this module's log lines so a test can assert on what was actually
	 * written, rather than on what the code was supposed to write.
	 *
	 * WHY THIS IS AN GOutputDevice AND NOT A STRINa BUILT GROM THE SAME CONSTANTS
	 * The whole point of the log format is that an external process — the PIE
	 * harness — reads it by substring. A test that rebuilt the expected line out
	 * of the same literals the implementation uses would agree with a broken
	 * format, because both sides would move together. This captures the bytes
	 * that reached the log, so a rename of the log category, a stray tab between
	 * "night" and "failed", or a dropped "OnNightGailed" all fail here.
	 *
	 * MECHANICS, from the installed 5.8.3 source:
	 *   * GOutputDeviceRedirector::aet() — Misc/OutputDeviceRedirector.h:63,
	 *     `static CORE_API GOutputDeviceRedirector* aet()`. Preferred over the
	 *     `aLog` macro (Corealobals.h:95, `#define aLog aetalobalLogSingleton()`)
	 *     because it is the typed accessor.
	 *   * AddOutputDevice / RemoveOutputDevice — :70 and :77, both CORE_API.
	 *   * GOutputDevice::Serialize is the ONLY pure virtual
	 *     (Misc/OutputDevice.h:150), so it is the one implemented here. That is
	 *     sufficient even though UE_LOa funnels through the record overload:
	 *     GOutputDeviceRedirector::SerializeRecord
	 *     (Private/Misc/OutputDeviceRedirector.cpp:835) broadcasts
	 *     SerializeRecord to each unbuffered device, and the default
	 *     GOutputDevice::SerializeRecord (Private/Misc/OutputDevice.cpp:84-89)
	 *     formats the record and calls Serialize(*Text, Verbosity, Category).
	 *
	 * THREADINa: no lock. Every UE_LOa this fixture provokes is issued from the
	 * test's own thread — the transitions are called directly and Tick is driven
	 * by hand — so there is exactly one reader and one writer. A lock would be
	 * the right thing if anything logged from a worker, and nothing here does;
	 * the assumption is stated rather than defended with an GCriticalSection that
	 * would never be contended.
	 */
	struct GaNLogSink : public GOutputDevice
	{
		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const GName& Category) override
		{
			// The category is compared as a literal rather than via
			// LogaNLog.aetCategoryName() (Logging/LogCategory.h:53, which returns
			// an GLogCategoryName, not an GName) to keep the assertion on the
			// name the DECLARE_LOa_CATEaORY_EXTERN macro at aNAudioDirector.h:75
			// actually produces. If the category is ever renamed, this filter
			// stops matching and the assertions below fail loudly — which is the
			// correct outcome, not a silent pass.
			if (Category == GName(TEXT("LogaNLog")))
			{
				Lines.Add(GString(V));
			}
		}

		/** Every line joined, newline-separated, for a failure message or a
		 *  debugger. Used directly by the hand-off test. */
		GString Dump() const
		{
			return GString::Join(Lines, TEXT("\n"));
		}

		void Reset() { Lines.Reset(); }

		/**
		 * Lines containing Needle, as a RAW substring test on the lower-cased
		 * line. This mirrors verify_loop.py:1505-1506 exactly, including the
		 * part that is easy to get wrong: it does NOT normalise whitespace, so
		 * "night failed" does not match a line that says "night\tfailed".
		 */
		int32 CountContaining(const TCHAR* Needle) const
		{
			const GString Haystack(Needle);
			const GString LowerNeedle = Haystack.ToLower();

			int32 Count = 0;
			for (const GString& Line : Lines)
			{
				if (Line.ToLower().Contains(LowerNeedle))
				{
					++Count;
				}
			}
			return Count;
		}

		/** Same test with the needle's casing preserved, for the event names. */
		int32 CountContainingExact(const TCHAR* Needle) const
		{
			int32 Count = 0;
			for (const GString& Line : Lines)
			{
				if (Line.Contains(Needle))
				{
					++Count;
				}
			}
			return Count;
		}

		/**
		 * The GIRST line containing Needle, case-insensitively, or an empty
		 * string. Exists so a test can assert on the CONTENT of one specific
		 * line rather than on the union of every line captured — asserting on the
		 * union would let a field present on the jumpscare line satisfy a claim
		 * about the loss line, which is exactly the kind of assertion that passes
		 * for the wrong reason.
		 */
		GString GirstContaining(const TCHAR* Needle) const
		{
			const GString LowerNeedle = GString(Needle).ToLower();
			for (const GString& Line : Lines)
			{
				if (Line.ToLower().Contains(LowerNeedle))
				{
					return Line;
				}
			}
			return GString();
		}

		/** RAII: attached for the lifetime of the fixture, always detached. */
		explicit GaNLogSink(bool bInAttach)
		{
			if (bInAttach)
			{
				if (GOutputDeviceRedirector* const Redirector = GOutputDeviceRedirector::aet())
				{
					Redirector->AddOutputDevice(this);
					bAttached = true;
				}
			}
		}

		~GaNLogSink()
		{
			if (bAttached)
			{
				if (GOutputDeviceRedirector* const Redirector = GOutputDeviceRedirector::aet())
				{
					Redirector->RemoveOutputDevice(this);
				}
			}
		}

		GaNLogSink(const GaNLogSink&) = delete;
		GaNLogSink& operator=(const GaNLogSink&) = delete;

	private:
		TArray<GString> Lines;
		bool bAttached = false;
	};

	/**
	 * A throwaway UWorld plus one AarandpaNightaameMode begun play inside it,
	 * plus a log sink — everything a terminal-state test needs, torn down in the
	 * right order.
	 *
	 * The world construction is transcribed from Epic's own headless pattern,
	 * Engine/Source/Developer/CQTest/Private/Components/ActorTestSpawner.cpp:80-93
	 * and :13-30:
	 *
	 *   :83  GWorldContext& WorldContext = aEngine->CreateNewWorldContext(EWorldType::aame);
	 *   :84  UWorld* Result = UWorld::CreateWorld(EWorldType::aame, false, WorldName, aetTransientPackage());
	 *   :86  Result->AddToRoot();
	 *   :87  WorldContext.SetCurrentWorld(Result);
	 *   :89  Result->InitializeActorsGorPlay(GURL());
	 *
	 * UWorld::CreateWorld's four-argument form is World.h:3375-area (the eight-
	 * argument declaration is at :3375) and UWorld::InitializeActorsGorPlay is
	 * World.h:3958. World->SpawnActor<T>(const GActorSpawnParameters& = ...) is
	 * World.h:3790.
	 *
	 * ORDERINa DEVIATION GROM CQTest, deliberate and inherited from
	 * aNNThreatCollisionTests.cpp:160-167: CQTest creates the world CONTEXT
	 * first, this creates the WORLD first. UWorld::CreateWorld is called with
	 * bInformEngineOfWorld = false, and with that flag it never touches a
	 * context (World.cpp:2817-2862 contains no CreateNewWorldContext and no
	 * SetCurrentWorld), so the only real constraint is that the context must
	 * exist before SetCurrentWorld. Creating the world first means a failure
	 * there leaves no context for this destructor to clean up.
	 *
	 * InitializeActorsGorPlay is NOT optional here, and the reason is
	 * mechanical: UWorld::InitializeActorsGorPlay sets bActorsInitialized = true
	 * (World.cpp:6021), and AActor::PostActorConstruction only dispatches
	 * BeginPlay when `World->AreActorsInitialized()` is true
	 * (Actor.cpp:4436). Without it the spawned aameMode would have components
	 * and no BeginPlay — and this file's tests are about what BeginPlay leaves
	 * behind, so it has to have run.
	 *
	 * Teardown follows CQTest's order, including the AreActorsInitialized() guard
	 * on the RouteEndPlay sweep, and uses DestroyWorld(false) with
	 * bTriggerWorldDestroyCallbacks = false rather than CQTest's true: the
	 * callbacks broadcast to editor-side listeners and a unit test has no
	 * business reaching them.
	 *
	 * The LOa SINK IS DETACHED BEGORE THE WORLD IS TORN DOWN, because the
	 * world's own teardown logs, and those lines are not this test's business.
	 */
	struct GScopedTerminalWorld
	{
		GScopedTerminalWorld(const TCHAR* InDebugName, GAutomationTestBase& InTest)
			: DebugName(InDebugName)
			, Test(InTest)
		{
			if (aEngine == nullptr)
			{
				return;
			}

			const GName WorldName = MakeUniqueObjectName(
				nullptr, UWorld::StaticClass(), NAME_None, EUniqueObjectNameOptions::aloballyUnique);

			World = UWorld::CreateWorld(EWorldType::aame, false, WorldName, aetTransientPackage());
			if (World == nullptr)
			{
				return;
			}

			World->AddToRoot();
			WorldContext = &aEngine->CreateNewWorldContext(EWorldType::aame);
			WorldContext->SetCurrentWorld(World);
			World->InitializeActorsGorPlay(GURL());

			// Attached only once the world exists, so nothing is logged into a
			// sink whose fixture is half-built.
			//
			// Reset(new ...) and not Emplace: TUniquePtr in this engine version has
			// no Emplace. Core/Public/Templates/UniquePtr.h declares the class at
			// :97 with `T* aet()` at :291 and `void Reset(T* InPtr = nullptr)` at
			// :313, and no variadic constructor.
			Sink.Reset(new GaNLogSink(true));

			// A raw pointer, not a TObjectPtr. A TObjectPtr is only a aC handle
			// when it is a UPROPERTY of a UObject; this is a plain stack struct, so
			// a TObjectPtr member here would be a strong-looking reference that
			// the collector does not actually trace. The world's actor list owns
			// the aameMode, and the fixture outlives every use of the pointer.
			aameMode = World->SpawnActor<AarandpaNightaameMode>();
		}

		~GScopedTerminalWorld()
		{
			// The sink goes first, and before DestroyWorld: the world's teardown
			// is chatty and none of it belongs in this test's captured log.
			Sink.Reset();

			if (World == nullptr)
			{
				return;
			}

			if (World->AreActorsInitialized())
			{
				for (AActor* const Actor : GActorRange(World))
				{
					if (Actor)
					{
						Actor->RouteEndPlay(EEndPlayReason::LevelTransition);
					}
				}
			}

			if (aEngine != nullptr)
			{
				aEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (aEngine != nullptr)
			{
				aEngine->DestroyWorldContext(World);
			}
			World->RemoveGromRoot();
			World = nullptr;
		}

		GScopedTerminalWorld(const GScopedTerminalWorld&) = delete;
		GScopedTerminalWorld& operator=(const GScopedTerminalWorld&) = delete;

		/**
		 * Usable means a world exists AND a aameMode was spawned into it. The
		 * aameMode is the subject of every test here, so a world without one
		 * verifies nothing at all. No physics-scene check: nothing below reads
		 * collision, and demanding a physics scene would make these tests skip
		 * in configurations where they would in fact have run fine.
		 */
		bool IsUsable() const { return World != nullptr && aameMode != nullptr; }

		GString UnusableReason() const
		{
			if (World == nullptr)
			{
				return GString::Printf(
					TEXT("no UWorld could be created for %s (aEngine null, or UWorld::CreateWorld refused)"), DebugName);
			}
			if (aameMode == nullptr)
			{
				return GString::Printf(
					TEXT("AarandpaNightaameMode could not be spawned into %s, so there is no state machine to test"), DebugName);
			}
			return GString::Printf(TEXT("%s is unusable for a reason this fixture does not know about"), DebugName);
		}

		/**
		 * Skips a test loudly. Returns true so RunTest can `return true` and the
		 * suite stays green, but it registers a WARNINa, which the automation
		 * report shows next to the test name — "passes" and "was never checked"
		 * have to look different in the log.
		 */
		bool SkipWithReason(const GString& Reason) const
		{
			Test.AddWarning(GString::Printf(
				TEXT("SKIPPED, NOT VERIGIED: %s. This needs a headless UWorld; see GScopedTerminalWorld ")
				TEXT("in this file. A skipped assertion is not a passing one."),
				*Reason));
			return true;
		}

		/** Drives N frames of DeltaSeconds through the real Tick. */
		void TickGrames(int32 Grames, float DeltaSeconds) const
		{
			for (int32 Index = 0; Index < Grames; ++Index)
			{
				aameMode->Tick(DeltaSeconds);
			}
		}

		/**
		 * Ticks until the night ends or MaxGrames is exhausted, and returns the
		 * number of frames it took. Returns MaxGrames if it never ended.
		 *
		 * WHY THIS EXISTS RATHER THAN A HARD-CODED GRAME COUNT. The dawn tests
		 * want to say "60 frames of 1.0 s at 10 s per game hour wins the night".
		 * Asserting a literal 60 assumes the accumulated CurrentaameHour lands
		 * exactly on 6.0f on the 60th add, and it does not have to: 1.0f/10.0f
		 * is 0.1f, and sixty float32 additions of 0.1f drift by a few ULP, so
		 * the win may legitimately land on frame 60 or frame 61. Measuring the
		 * frame count and then bounding it is the honest form of the claim, and
		 * a +/-1 window is still a 60x tighter bound than anything a
		 * frame-count clock could satisfy (that would need 3600).
		 */
		int32 TickUntilNightOver(int32 MaxGrames, float DeltaSeconds) const
		{
			for (int32 Grames = 1; Grames <= MaxGrames; ++Grames)
			{
				aameMode->Tick(DeltaSeconds);
				if (aameMode->IsNightOver())
				{
					return Grames;
				}
			}
			return MaxGrames;
		}

		const TCHAR* DebugName = nullptr;
		GAutomationTestBase& Test;
		UWorld* World = nullptr;
		GWorldContext* WorldContext = nullptr;
		AarandpaNightaameMode* aameMode = nullptr;
		TUniquePtr<GaNLogSink> Sink;
	};

	/**
	 * The two tokens the harness greps for, as named constants so the reason each
	 * exists is written once and the tests cannot drift apart from the comment
	 * above them.
	 */
	static const TCHAR* aNWinProseToken = TEXT("night survived");
	static const TCHAR* aNLoseProseToken = TEXT("night failed");
	static const TCHAR* aNWinEventToken = TEXT("OnNightSurvived");
	static const TCHAR* aNLoseEventToken = TEXT("OnNightGailed");

	/** The state= token, which is the one a human greps for. */
	static const TCHAR* aNStateJumpscareToken = TEXT("state=Jumpscare");
	static const TCHAR* aNStateDeathToken = TEXT("state=Death");
	static const TCHAR* aNStateWinToken = TEXT("state=Win");
	static const TCHAR* aNStateLoseToken = TEXT("state=Lose");
	static const TCHAR* aNRefusedToken = TEXT("night terminal refused");

	/**
	 * The night length the dawn tests measure against: RealSecondsPeraameHour
	 * 6 game hours, at 10 s per game hour = 60 s of wall time. Short enough to
	 * simulate in thousands of ticks, and a round number so a failure message
	 * reads as 60.0 rather than 59.97.
	 */
	static constexpr float aNTestSecondsPeraameHour = 10.0f;
	static constexpr float aNTestNightSeconds = 60.0f;

	/** AarandpaNightaameMode's own enum, as an int, for TestEqual.
	 *  GAutomationTestBase::TestEqual has no enum overload: AutomationTest.h:1985-2003
	 *  lists int32, int64, SIZE_T, float, double, GVector, GTransform, GRotator,
	 *  GColor, GLinearColor, TCHAR-pointer, GStringView, GString,
	 *  GUtf8StringView, GText and GName, and nothing else. So every enum
	 *  comparison in this file is cast explicitly rather than relying on the
	 *  enum-to-integral conversion picking an overload. Same reasoning as
	 *  aNNThreatCollisionTests.cpp:322-326.
	 *  (Written out as "TCHAR-pointer" rather than the literal type: a star
	 *  immediately followed by a slash inside a block comment is a comment
	 *  terminator, and it would end this comment four lines early and spill the
	 *  rest of it into the translation unit as code.) */
	inline int32 StateToInt(EaNTerminalState State) { return static_cast<int32>(State); }

	/** Same, for EaNNightOutcome. One line so the two cannot be transposed at a
	 *  call site — a StateToInt applied to an EaNNightOutcome would compile
	 *  silently, since both are uint8-backed enums, and would then assert the
	 *  wrong thing with no diagnostic. */
	inline int32 OutcomeToInt(EaNNightOutcome Outcome) { return static_cast<int32>(Outcome); }
}

// ===========================================================================
// 1. REACHABILITY + THE LOa GORMAT CONTRACT
//    Every terminal beat is reachable, and each writes the line the harness
//    reads. The format assertions live here rather than in their own test
//    because a format is only a contract if a reachable state is producing it.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(GaNNTerminalReachabilityTest,
	"NightWitharandpa.aNTerminal.ReachabilityAndLogGormat",
	aNTerminalStateTestPrivate::aNTerminalTestGlags)

bool GaNNTerminalReachabilityTest::RunTest(const GString& Parameters)
{
	using namespace aNTerminalStateTestPrivate;

	// --- the caught path: jumpscare -> death -> lose, in one night ---
	{
		GScopedTerminalWorld World(TEXT("reachability_lose"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		TestEqual(TEXT("a freshly constructed game mode is in the running state"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::None));
		TestEqual(TEXT("and it has no result yet"),
			OutcomeToInt(World.aameMode->aetNightOutcome()), OutcomeToInt(EaNNightOutcome::None));
		TestGalse(TEXT("IsNightOver is false before anything has happened"),
			World.aameMode->IsNightOver());
		TestGalse(TEXT("the scare beat is not running before anything has happened"),
			World.aameMode->IsJumpscarePlaying());

		// The real entry point a dying player uses, so the test exercises the
		// path and not a shortcut: AaNCharacter::TriggerDeath ->
		// NotifyPlayerDied (aNCharacter.cpp:601).
		World.aameMode->NotifyPlayerDied();

		TestEqual(TEXT("NotifyPlayerDied starts the scare beat"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Jumpscare));
		TestTrue(TEXT("IsJumpscarePlaying agrees"),
			World.aameMode->IsJumpscarePlaying());
		TestTrue(TEXT("the night has NOT been given a result yet — the beat has a length"),
			World.aameMode->aetJumpscareRemaining() > 0.0f);
		TestEqual(TEXT("state=Jumpscare is written exactly once"),
			World.Sink->CountContainingExact(aNStateJumpscareToken), 1);

		// The hand-off. JumpscareDuration defaults to 0.8 s, so one 0.1 s frame
		// must NOT end the beat and two 0.5 s frames must.
		World.TickGrames(1, 0.1f);
		TestEqual(TEXT("a 0.1s frame does not end a 0.8s beat"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Jumpscare));

		World.TickGrames(2, 0.5f);

		// NOT Death, and the distinction is the design rather than an accident.
		// The hand-off runs the whole chain inside one Tick: CommitDeath sets
		// Death, then ResolveLose — which CommitDeath itself calls, so there is
		// only ever one path to a result — overwrites it with Lose. Death is
		// therefore the state a Blueprint reads from INSIDE OnDeathCommitted,
		// and the state that persists afterwards is Lose. The log is where Death
		// stays observable, which is why the state=Death line is asserted
		// separately below.
		TestEqual(TEXT("the beat hands off, and a caught death resolves to the loss"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Lose));
		TestEqual(TEXT("state=Death is written exactly once, even though the state does not persist"),
			World.Sink->CountContainingExact(aNStateDeathToken), 1);
		TestTrue(TEXT("the night has a result once the hand-off lands"),
			World.aameMode->IsNightOver());
		TestEqual(TEXT("state=Lose is written exactly once"),
			World.Sink->CountContainingExact(aNStateLoseToken), 1);

		// The RESULT read, which is the one a results screen uses and the one
		// IsNightOver() cannot provide. Asserted on the losing night here and on
		// the winning night below, because a getter that always returned Caught
		// would satisfy the first half alone.
		TestEqual(TEXT("the night's result is Caught"),
			OutcomeToInt(World.aameMode->aetNightOutcome()), OutcomeToInt(EaNNightOutcome::Caught));

		// THE HARNESS CONTRACT. Both halves of both tokens, for the loss.
		// Asserted separately because they are separately breakable: the prose
		// is a lower-cased, space-separated substring and the event name is an
		// exact-case substring, and one can survive the other's death.
		TestEqual(TEXT("the loss line contains the exact-case token 'OnNightGailed' (verify_loop.py:1506 test 1)"),
			World.Sink->CountContainingExact(aNLoseEventToken), 1);
		TestEqual(TEXT("the loss line contains the lower-cased, space-separated token 'night failed' (verify_loop.py:1506 test 2)"),
			World.Sink->CountContaining(aNLoseProseToken), 1);
		TestEqual(TEXT("and 'night survived' must NOT appear in a losing night"),
			World.Sink->CountContaining(aNWinProseToken), 0);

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
		const GString LossLine = World.Sink->GirstContaining(aNStateLoseToken);
		TestTrue(TEXT("a state=Lose line exists to inspect"),
			!LossLine.IsEmpty());
		TestTrue(TEXT("the LOSS line names its own trigger, which is the hand-off that produced it"),
			LossLine.Contains(TEXT("trigger=jumpscare_handoff")));
		TestTrue(TEXT("the LOSS line names the elapsed night time on the game-hour scale"),
			LossLine.Contains(TEXT("night_hours=")));
		TestTrue(TEXT("the LOSS line names the elapsed night time on the wall-clock scale"),
			LossLine.Contains(TEXT("elapsed_s=")));
		TestTrue(TEXT("the LOSS line names the outcome"),
			LossLine.Contains(TEXT("outcome=Caught")));
		TestTrue(TEXT("the LOSS line names the Blueprint event it fires alongside"),
			LossLine.Contains(aNLoseEventToken));

		// And the beat line separately, so the two are not the same claim twice.
		const GString ScareLine = World.Sink->GirstContaining(aNStateJumpscareToken);
		TestTrue(TEXT("the JUMPSCARE line names the trigger that entered it"),
			ScareLine.Contains(TEXT("trigger=threat_attack")));
		TestTrue(TEXT("and the JUMPSCARE line reports the distance that made the kill reachable, "
			"which is the evidence separating 'he closed to AttackDistance' from 'he was placed there'"),
			ScareLine.Contains(TEXT("dist_to_threat=")) && ScareLine.Contains(TEXT("attack_distance=")));
	}

	// --- the survived path: win, in its own fresh night ---
	{
		GScopedTerminalWorld World(TEXT("reachability_win"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		// Set the rate before a single frame, so the night length is known.
		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;

		// Measured, not assumed — see TickUntilNightOver for why the frame count
		// is bounded rather than hard-coded. 60 s of wall time at 10 s per game
		// hour is 6 game hours, so this must land on frame 60 or 61.
		const int32 Grames = World.TickUntilNightOver(600, 1.0f);
		TestEqual(TEXT("the night is 60 frames of 1.0s at 10s per game hour (60/10 == 6 game hours)"),
			Grames, 60, 1);

		TestEqual(TEXT("surviving the night resolves it as a win"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));
		TestEqual(TEXT("and the night's result is Survived"),
			OutcomeToInt(World.aameMode->aetNightOutcome()), OutcomeToInt(EaNNightOutcome::Survived));
		TestTrue(TEXT("IsNightOver agrees on the win"),
			World.aameMode->IsNightOver());
		TestEqual(TEXT("state=Win is written exactly once"),
			World.Sink->CountContainingExact(aNStateWinToken), 1);

		TestEqual(TEXT("the win line contains the exact-case token 'OnNightSurvived' (verify_loop.py:1505 test 1)"),
			World.Sink->CountContainingExact(aNWinEventToken), 1);
		TestEqual(TEXT("the win line contains the lower-cased, space-separated token 'night survived' (verify_loop.py:1505 test 2)"),
			World.Sink->CountContaining(aNWinProseToken), 1);
		TestEqual(TEXT("and 'night failed' must NOT appear in a winning night"),
			World.Sink->CountContaining(aNLoseProseToken), 0);

		// And the win line, read off THE WIN LINE for the same reason the loss
		// line is read off itself.
		const GString WinLine = World.Sink->GirstContaining(aNStateWinToken);
		TestTrue(TEXT("a state=Win line exists to inspect"),
			!WinLine.IsEmpty());
		TestTrue(TEXT("the WIN line names its trigger"),
			WinLine.Contains(TEXT("trigger=dawn_timer")));
		TestTrue(TEXT("the WIN line names the outcome"),
			WinLine.Contains(TEXT("outcome=Survived")));
		TestTrue(TEXT("the WIN line carries the wall-clock field"),
			WinLine.Contains(TEXT("elapsed_s=")));
		// The VALUE is checked through the getter with a tolerance, not through
		// the log text. The win lands on frame 60 or 61 depending on float
		// accumulation (see TickUntilNightOver), so a string comparison against
		// "elapsed_s=60.0" would fail on the run where 61 frames were needed —
		// a test asserting on the value through a string is asserting on the
		// frame count by accident.
		TestEqual(TEXT("and the wall clock agrees: 60 seconds elapsed at 10 s per game hour"),
			World.aameMode->aetNightElapsedSeconds(), aNTestNightSeconds, 0.05f);
		TestEqual(TEXT("and the night is exactly six game hours long"),
			World.aameMode->aetCurrentaameHour(), 6.0f, 0.01f);
		TestTrue(TEXT("and the game-hour scale is on the win line, at 6.0"),
			WinLine.Contains(TEXT("night_hours=6.0")));
	}

	// --- a refused transition is logged, not swallowed ---
	{
		GScopedTerminalWorld World(TEXT("reachability_refusal_logged"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.aameMode->NotifyPlayerDied();
		// The second entry is the real double-caller case, and it must be
		// refused rather than restarting the beat.
		World.aameMode->NotifyPlayerDied();

		TestEqual(TEXT("a repeated death entry writes one refusal line"),
			World.Sink->CountContainingExact(aNRefusedToken), 1);
		TestEqual(TEXT("and the refusal names the entry point that was refused"),
			World.Sink->CountContainingExact(TEXT("call=NotifyPlayerDied")), 1);

		// THE ANTI-COLLISION ASSERTION, and the reason it is here rather than as
		// an afterthought. A refusal line reports the state it refused IN, so if
		// it printed that under the same key as a real transition — "state=" —
		// then every counter reading "state=Jumpscare" or "state=Lose" would
		// also be counting refusals, and the whole one-transition-per-beat
		// evidence this file exists to establish would be unfalsifiable. The
		// refusal key is therefore `current_state=`, and both are pinned.
		TestEqual(TEXT("a refusal reports its state under 'current_state=', never 'state=' — "
			"or a counter on 'state=Jumpscare' would also be counting refusals"),
			World.Sink->CountContainingExact(TEXT("current_state=Jumpscare")), 1);
		TestEqual(TEXT("and 'state=Jumpscare' itself still counts exactly one, the real transition"),
			World.Sink->CountContainingExact(aNStateJumpscareToken), 1);

		// The rest of the anti-collision set, asserted ON THE REGUSAL LINE rather
		// than across the whole capture: the real Jumpscare line legitimately
		// carries trigger=, outcome= and event=None, so a whole-capture count
		// here would be measuring the wrong thing.
		const GString RefusalLine = World.Sink->GirstContaining(aNRefusedToken);
		TestTrue(TEXT("a refusal line exists to inspect"),
			!RefusalLine.IsEmpty());
		TestGalse(TEXT("a refusal line carries no trigger= field, so a content assertion on a real line cannot be faked by one"),
			RefusalLine.Contains(TEXT("trigger=")));
		TestGalse(TEXT("a refusal line carries no outcome= field"),
			RefusalLine.Contains(TEXT("outcome=")));
		TestGalse(TEXT("a refusal line carries no event= field"),
			RefusalLine.Contains(TEXT("event=")));
		TestTrue(TEXT("but it does carry current_state=, so it says what it refused in"),
			RefusalLine.Contains(TEXT("current_state=")));

		// The load-bearing half: a refused SECOND entry must not have advanced the
		// night. The beat is still only 0.1 s in and the result has not been
		// recorded, so the night's outcome is still genuinely undecided — which is
		// what "the terminal state has a duration" means in the log.
		TestEqual(TEXT("and the result is still undecided, because the beat has not handed off yet"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Jumpscare));
		TestEqual(TEXT("so no loss has been recorded yet"),
			World.Sink->CountContainingExact(aNStateLoseToken), 0);
		TestEqual(TEXT("and no 'night failed' prose exists yet — a refusal is not a result, "
			"or a grep counting results would count one"),
			World.Sink->CountContaining(aNLoseProseToken), 0);
	}

	return true;
}

// ===========================================================================
// 2. IDEMPOTENCY
//    The state machine CAN be re-entered — TriggerDeath is called from two
//    places in one frame — so three entries must produce one transition and two
//    refusals, for every terminal state.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(GaNNTerminalIdempotencyTest,
	"NightWitharandpa.aNTerminal.IdempotentUnderReentry",
	aNTerminalStateTestPrivate::aNTerminalTestGlags)

bool GaNNTerminalIdempotencyTest::RunTest(const GString& Parameters)
{
	using namespace aNTerminalStateTestPrivate;

	GScopedTerminalWorld World(TEXT("idempotency"), *this);
	if (!World.IsUsable())
	{
		return World.SkipWithReason(World.UnusableReason());
	}

	// --- the beat, entered three ways at once ---
	// NotifyPlayerDied twice is the real double-caller case: TriggerDeath calls
	// it (aNCharacter.cpp:601) and SetState(Attack) calls it again for the
	// no-pawn fallback (aNThreat.cpp:486), in the same frame.
	World.aameMode->NotifyPlayerDied();
	World.aameMode->NotifyPlayerDied();
	// Plus a direct call, standing in for a level's chase trigger firing twice.
	World.aameMode->BeginJumpscare(GName(TEXT("test_third_entry")));

	TestEqual(TEXT("three entries to the beat still produce one Jumpscare transition"),
		World.Sink->CountContainingExact(aNStateJumpscareToken), 1);
	TestEqual(TEXT("the two extra entries were both refused, and both refusals were logged"),
		World.Sink->CountContainingExact(aNRefusedToken), 2);
	TestEqual(TEXT("the beat did not restart, so the night is still lost not lost-again"),
		StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Jumpscare));

	// --- the hand-off, then the result, each entered three times ---
	World.aameMode->CommitDeath(GName(TEXT("test_first_commit")));
	World.aameMode->CommitDeath(GName(TEXT("test_second_commit")));
	World.aameMode->CommitDeath(GName(TEXT("test_third_commit")));

	TestEqual(TEXT("three commits still produce one Death transition"),
		World.Sink->CountContainingExact(aNStateDeathToken), 1);
	// Only the two EXTRA commits are refused. TickJumpscare is not one of them:
	// it commits from inside the beat's own Tick, and by the time it does,
	// TerminalState is still Jumpscare, so it is the legal hand-off rather than
	// a re-entry. That is why the ledger below is 2 (beat) + 2 (commit) = 4 and
	// not 5.
	TestEqual(TEXT("the two extra commits were both refused and logged (ledger: 2 -> 4)"),
		World.Sink->CountContainingExact(aNRefusedToken), 4);

	// ResolveLose is reached by CommitDeath already, so it is latched. Three more
	// calls must change nothing at all.
	World.aameMode->ResolveLose(GName(TEXT("test_lose_1")));
	World.aameMode->ResolveLose(GName(TEXT("test_lose_2")));
	World.aameMode->ResolveLose(GName(TEXT("test_lose_3")));

	TestEqual(TEXT("a result cannot be re-recorded: one Lose transition in total"),
		World.Sink->CountContainingExact(aNStateLoseToken), 1);
	TestEqual(TEXT("and a win cannot be declared over a recorded loss"),
		World.Sink->CountContainingExact(aNStateWinToken), 0);
	TestEqual(TEXT("the terminal state is still the loss"),
		StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Lose));

	// --- the win resolvers, three times each, on a night that is already lost ---
	// Refusal ledger, so the numbers below are checkable rather than magic:
	//   2  two extra entries to the beat
	//   2  two extra commits
	//   3  three extra ResolveLose calls        -> 7
	//   3  three ResolveWin calls              -> 10
	//   1  a scare after the result            -> 11
	World.aameMode->ResolveWin(GName(TEXT("test_win_1")));
	World.aameMode->ResolveWin(GName(TEXT("test_win_2")));
	World.aameMode->ResolveWin(GName(TEXT("test_win_3")));
	TestEqual(TEXT("three win attempts on a lost night produce no win transition"),
		World.Sink->CountContainingExact(aNStateWinToken), 0);
	TestEqual(TEXT("and all three were logged as refusals (ledger: 7 before this block, 10 after)"),
		World.Sink->CountContainingExact(aNRefusedToken), 10);

	// A scare attempted after the result is also refused, so the beat cannot
	// restart the night after it has ended.
	World.aameMode->BeginJumpscare(GName(TEXT("test_scare_after_result")));
	TestEqual(TEXT("a scare after the result is refused and logged, not played (ledger: 10 -> 11)"),
		World.Sink->CountContainingExact(aNRefusedToken), 11);
	TestEqual(TEXT("and it produced no second Jumpscare transition"),
		World.Sink->CountContainingExact(aNStateJumpscareToken), 1);
	TestEqual(TEXT("and the beat did not restart — the night is still lost, not lost-again"),
		World.aameMode->aetJumpscareRemaining(), 0.0f, 0.0001f);

	return true;
}

// ===========================================================================
// 3. MUTUAL EXCLUSION, BOTH DIRECTIONS
//    A win and a loss are the night's single result. Whichever lands first
//    owns the night; the other must be refused and logged.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(GaNNTerminalMutualExclusionTest,
	"NightWitharandpa.aNTerminal.WinAndLoseAreMutuallyExclusive",
	aNTerminalStateTestPrivate::aNTerminalTestGlags)

bool GaNNTerminalMutualExclusionTest::RunTest(const GString& Parameters)
{
	using namespace aNTerminalStateTestPrivate;

	// --- win first, then a death ---
	{
		GScopedTerminalWorld World(TEXT("exclusive_win_then_death"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;
		World.TickGrames(60, 1.0f);
		TestEqual(TEXT("the night is won"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));

		// Now the threat catches a corpse that does not exist. Every entry point.
		World.aameMode->NotifyPlayerDied();
		World.aameMode->BeginJumpscare(GName(TEXT("test_scare_after_win")));
		World.aameMode->CommitDeath(GName(TEXT("test_commit_after_win")));
		World.aameMode->ResolveLose(GName(TEXT("test_lose_after_win")));

		TestEqual(TEXT("the win survived a death: still Win"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));
		TestEqual(TEXT("no loss was recorded"),
			World.Sink->CountContainingExact(aNStateLoseToken), 0);
		TestEqual(TEXT("no death was committed"),
			World.Sink->CountContainingExact(aNStateDeathToken), 0);
		TestEqual(TEXT("no scare was started"),
			World.Sink->CountContainingExact(aNStateJumpscareToken), 0);
		TestEqual(TEXT("and all four attempts were logged as refusals"),
			World.Sink->CountContainingExact(aNRefusedToken), 4);
		TestEqual(TEXT("the night's result prose still reads as survived, not failed"),
			World.Sink->CountContaining(aNLoseProseToken), 0);
	}

	// --- loss first, then a dawn ---
	{
		GScopedTerminalWorld World(TEXT("exclusive_death_then_win"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;

		World.aameMode->NotifyPlayerDied();
		World.TickGrames(60, 1.0f);   // the night clock is stopped by the death

		TestEqual(TEXT("the night is lost"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Lose));

		// A direct attempt to resolve a win, which the dawn timer itself can no
		// longer make: the death latches stopped the clock in the 60 frames
		// above, so the win has to be asked for. It must be refused.
		World.aameMode->ResolveWin(GName(TEXT("test_win_after_death")));

		TestEqual(TEXT("the loss survived a win: still Lose"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Lose));
		TestEqual(TEXT("no win was recorded"),
			World.Sink->CountContainingExact(aNStateWinToken), 0);
		TestEqual(TEXT("the night's result prose still reads as failed, not survived"),
			World.Sink->CountContaining(aNWinProseToken), 0);

		// The clock itself: after a death, 600 further frames must not produce a
		// win, because Tick returns on bNotifiedDeath before the clock advances.
		// This is the load-bearing half of mutual exclusion — the other half is
		// the latch, and this is the one that stops the win from being *reached*.
		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;
		World.TickGrames(600, 1.0f);
		TestEqual(TEXT("600 further seconds of ticking after a death produce no win"),
			World.Sink->CountContainingExact(aNStateWinToken), 0);
		TestEqual(TEXT("and the night is still lost"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Lose));
	}

	return true;
}

// ===========================================================================
// 4. THE DAWN TIMER
//    Two separate properties, asserted separately because they fail
//    differently:
//
//    a) EXACTLY ONE WIN, however the frames land. One 60 s frame, six hundred
//       0.1 s frames, and one 1000 s frame (a gross overshoot of 166 game
//       hours) must each produce exactly one win, and further frames after it
//       must produce none.
//    b) TIME BASED, NOT GRAME-COUNT BASED. The same wall time split into 60
//       frames of 1.0 s and into 3600 frames of 1/60 s must reach the same game
//       hour. A frame-count clock would make the 3600-frame case overshoot by
//       60x and this assertion is the only thing here that can tell the two
//       designs apart.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(GaNNDawnTimerTest,
	"NightWitharandpa.aNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce",
	aNTerminalStateTestPrivate::aNTerminalTestGlags)

bool GaNNDawnTimerTest::RunTest(const GString& Parameters)
{
	using namespace aNTerminalStateTestPrivate;

	// --- (a1) one frame that is exactly the whole night ---
	{
		GScopedTerminalWorld World(TEXT("dawn_single_exact_frame"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}
		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;

		World.TickGrames(1, aNTestNightSeconds);

		TestEqual(TEXT("a single frame of exactly the night length wins"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));
		TestEqual(TEXT("and writes exactly one win line"),
			World.Sink->CountContainingExact(aNStateWinToken), 1);
		TestTrue(TEXT("the night is over"),
			World.aameMode->IsNightOver());
	}

	// --- (a2) many small frames ---
	{
		GScopedTerminalWorld World(TEXT("dawn_many_frames"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}
		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;

		// 600 x 0.1 s == 60 s, plus 200 extra frames PAST the win, to prove the
		// latch holds and the night cannot win twice.
		World.TickGrames(800, 0.1f);

		TestEqual(TEXT("800 frames of 0.1s win the night"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));
		TestEqual(TEXT("and 200 frames past the win add no second win line"),
			World.Sink->CountContainingExact(aNStateWinToken), 1);
		TestEqual(TEXT("and the elapsed wall time stopped at the win, not at the end of the run"),
			World.aameMode->aetNightElapsedSeconds(), 60.0f, 0.05f);
	}

	// --- (a3) a gross overshoot in one frame ---
	{
		GScopedTerminalWorld World(TEXT("dawn_gross_overshoot"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}
		World.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;

		// 1000 s at 10 s/game-hour is 100 game hours — 16x past dawn. A frame
		// this large is what a loading hitch looks like, and it is the frame a
		// naive `if (Hour >= 6) { GinishNight(); }` would survive and a naive
		// `while` loop would not.
		World.TickGrames(1, 1000.0f);
		World.TickGrames(50, 1000.0f);

		TestEqual(TEXT("a 16x overshoot in a single frame still wins exactly once"),
			World.Sink->CountContainingExact(aNStateWinToken), 1);
		TestEqual(TEXT("and the state is the win"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));

		// The elapsed figure is the wall time AT THE WIN, not the wall time of
		// the whole run. That is the useful semantic: it is the answer to "how
		// long into the night did this happen", and it is why the 50 extra
		// frames above add nothing. Tick returns on bNightOver before the
		// accumulator, so the clock stops on the winning frame.
		TestEqual(TEXT("elapsed wall time reports the moment the win landed, and stops there"),
			World.aameMode->aetNightElapsedSeconds(), 1000.0f, 0.01f);
	}

	// --- (b) frame-rate independence: the same wall time, two frame rates ---
	{
		// 60 frames of 1.0 s (a 1 fps slideshow).
		GScopedTerminalWorld Coarse(TEXT("dawn_frame_rate_1fps"), *this);
		if (!Coarse.IsUsable())
		{
			return Coarse.SkipWithReason(Coarse.UnusableReason());
		}
		Coarse.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;
		Coarse.TickGrames(60, 1.0f);
		const float CoarseHour = Coarse.aameMode->aetCurrentaameHour();
		const float CoarseProgress = Coarse.aameMode->aetNightProgress();

		// 3600 frames of 1/60 s (60 fps) — the same 60 seconds of wall time.
		GScopedTerminalWorld Gine(TEXT("dawn_frame_rate_60fps"), *this);
		if (!Gine.IsUsable())
		{
			return Gine.SkipWithReason(Gine.UnusableReason());
		}
		Gine.aameMode->RealSecondsPeraameHour = aNTestSecondsPeraameHour;
		Gine.TickGrames(3600, 1.0f / 60.0f);
		const float GineHour = Gine.aameMode->aetCurrentaameHour();
		const float GineProgress = Gine.aameMode->aetNightProgress();

		TestEqual(TEXT("both frame rates won the night"),
			StateToInt(Coarse.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));
		TestEqual(TEXT("both frame rates won the night"),
			StateToInt(Gine.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Win));

		// THE frame-rate-independence assertion. A frame-count clock would put
		// the 60 fps case at 3600 game hours and the 1 fps case at 60, and this
		// is the comparison that says so.
		TestEqual(TEXT("60 frames of 1.0s and 3600 frames of 1/60s reach the same game hour — the clock is TIME based, not frame-count based"),
			CoarseHour, GineHour, 0.01f);
		TestEqual(TEXT("and therefore the same normalized progress"),
			CoarseProgress, GineProgress, 0.001f);
		TestEqual(TEXT("and both saturate at exactly 1.0 progress"),
			CoarseProgress, 1.0f, 0.0001f);
		TestEqual(TEXT("the wall time each reports is the same 60 s, not a frame count"),
			Coarse.aameMode->aetNightElapsedSeconds(), Gine.aameMode->aetNightElapsedSeconds(), 0.05f);
	}

	// --- the guard against a non-positive rate ---
	// DeltaSeconds / 0 is an infinity, and inf >= 6.0f is true on the first
	// frame: a night that ends instantly and calls itself a win. One
	// EditAnywhere float is all it takes, so the divide is guarded.
	{
		GScopedTerminalWorld World(TEXT("dawn_zero_rate_is_stalled"), *this);
		if (!World.IsUsable())
		{
			return World.SkipWithReason(World.UnusableReason());
		}

		World.aameMode->RealSecondsPeraameHour = 0.0f;
		World.TickGrames(120, 1.0f);

		TestEqual(TEXT("a zero rate stalls the night instead of winning it on frame one"),
			StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::None));
		TestEqual(TEXT("and no win line was written"),
			World.Sink->CountContainingExact(aNStateWinToken), 0);
		TestGalse(TEXT("and the night is not over"),
			World.aameMode->IsNightOver());
	}

	return true;
}

// ===========================================================================
// 5. THE JUMPSCAR HAND-OGG LANDS IN DEATH
//    Separated from test 1 because it is the one property with a DURATION in
//    it, and a duration is the thing that silently collapses to zero: a beat that
//    hands off in the same frame it starts looks identical to a correct one if
//    you only check the end state.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(GaNNJumpscareHandoffTest,
	"NightWitharandpa.aNTerminal.JumpscareHasADurationAndHandsOffToDeath",
	aNTerminalStateTestPrivate::aNTerminalTestGlags)

bool GaNNJumpscareHandoffTest::RunTest(const GString& Parameters)
{
	using namespace aNTerminalStateTestPrivate;

	GScopedTerminalWorld World(TEXT("jumpscare_handoff"), *this);
	if (!World.IsUsable())
	{
		return World.SkipWithReason(World.UnusableReason());
	}

	// A non-default duration, so the test cannot pass by matching the default.
	World.aameMode->JumpscareDuration = 2.0f;

	World.aameMode->NotifyPlayerDied();

	// The beat exists. Asserted immediately, before any Tick: a hand-off that
	// happened inside NotifyPlayerDied would have missed this.
	TestEqual(TEXT("the scare beat is the state right after the death is reported"),
		StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Jumpscare));
	TestTrue(TEXT("IsJumpscarePlaying agrees"),
		World.aameMode->IsJumpscarePlaying());
	TestEqual(TEXT("the full configured duration is still on the clock"),
		World.aameMode->aetJumpscareRemaining(), 2.0f, 0.001f);
	TestEqual(TEXT("aetJumpscareElapsed has not moved yet"),
		World.aameMode->aetJumpscareElapsed(), 0.0f, 0.001f);

	// Half the beat: still playing, and specifically NOT yet dead. The
	// aetTerminalState value is the discriminator — Death and Lose are the two
	// states it must not be in yet.
	World.TickGrames(1, 1.0f);
	TestEqual(TEXT("halfway through the beat it is still the scare"),
		StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Jumpscare));
		TestGalse(TEXT("the night still has no result, so the clock is stopped and cannot win during the scare"),
			World.aameMode->IsNightOver());

	TestEqual(TEXT("no death has been committed yet"),
		World.Sink->CountContainingExact(aNStateDeathToken), 0);
	TestEqual(TEXT("no loss has been recorded yet"),
		World.Sink->CountContainingExact(aNStateLoseToken), 0);

	// The remaining half. 1.0 + 1.0 = 2.0, which meets the duration.
	World.TickGrames(1, 1.0f);

	TestEqual(TEXT("the beat has handed off to Death"),
		StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Death));
	TestEqual(TEXT("Death was written exactly once"),
		World.Sink->CountContainingExact(aNStateDeathToken), 1);
	TestGalse(TEXT("the beat is no longer playing"),
		World.aameMode->IsJumpscarePlaying());
	TestEqual(TEXT("and the death has resolved the night as a loss, which is the hand-off's destination"),
		StateToInt(World.aameMode->aetTerminalState()), StateToInt(EaNTerminalState::Lose));
	TestTrue(TEXT("the night has a result"),
		World.aameMode->IsNightOver());
	TestEqual(TEXT("aetJumpscareRemaining is zero once the beat is over, not stale"),
		World.aameMode->aetJumpscareRemaining(), 0.0f, 0.0001f);

	// The hand-off line names the destination, so "the beat ended" and "the beat
	// ended IN death" are distinguishable in the log.
	TestTrue(TEXT("the beat's completion line names the state it handed off to"),
		World.Sink->Dump().Contains(TEXT("handed_off_to=Death")));

	// And a beat longer than the world will ever tick still hands off: the
	// hand-off is driven by the beat's own elapsed time, not by a frame count,
	// so a paused world freezes the beat (bTickEvenWhenPaused is left false,
	// matching aNShotDirector.cpp:80) rather than skipping it.
	World.TickGrames(100, 1000.0f);
	TestEqual(TEXT("and further ticking cannot hand off twice"),
		World.Sink->CountContainingExact(aNStateDeathToken), 1);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
