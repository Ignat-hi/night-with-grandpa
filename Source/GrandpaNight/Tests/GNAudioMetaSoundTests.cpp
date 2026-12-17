// Automation tests are excluded from non-development builds. Without this guard
// this file is compiled into a SHIPPING binary, where it both breaks the build
// and ships test code to players. The reason is written out at length in
// GNAudioDirectorTests.cpp:1-13: an unguarded test file called
// LogGNLog.GetCategoryName(), which FNoLoggingCategory does not have, and the
// first Shipping attempt died on it.
#if WITH_DEV_AUTOMATION_TESTS

// Night with Grandpa - the MetaSound C++ seam (design_metasound.md §3.0/§4.1).
//
// WHAT THIS FILE PINS, AND WHY EACH ASSERTION CAN FAIL
// The seam is deliberately shaped so that everything except "the graph makes a
// sound" is observable headless. These five tests are the design's §4.1 rows
// 1-4 (row 3 in both directions: the fallback AND the live seam) plus the
// one-shot pool claim, named exactly:
//
//   1. GrandpaNight.MetaSound.AssetsResolve
//      Every asset the seam can name is a real MetaSoundSource on disk.
//      SABOTAGE: rename or remove one .uasset under Content/Audio/MetaSound
//      (or change one character of one path) -> that row fails.
//
//   2. GrandpaNight.MetaSound.FootstepParameterMapping
//      The pure seam: crouch (S,T,0.0), walk (S,T,0.5), sprint (S,T,1.0), and
//      a puddle step reports WetConcrete whatever surface the caller passed.
//      SABOTAGE: swap the crouch/sprint intensities, or make
//      MakeFootstepMetaSoundParams pass Context.Surface straight through ->
//      the puddle assertion fails.
//
//   3. GrandpaNight.MetaSound.FootstepFallsBackWhenAssetMissing
//      A missing footstep family still plays the loose WAV, moves
//      GetPlayerFootstepCount(), and logs ONE miss line.
//      SABOTAGE: delete PlaySurfaceStep's fall-through (return false on a null
//      asset) -> no component and no counter movement; skip the miss log in
//      ResolveMetaSoundAsset -> the line count is 0. The one-play-one-line
//      cap is exact for THIS step, not a proof of the log-once latch: the
//      latch's own two-plays-one-line claim is pinned by the w19 test
//      GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce
//      (GNAudioDirectorTests.cpp:4258, two forced-missing plays, expects 1).
//
//   4. GrandpaNight.MetaSound.OneShotPoolReuse
//      Two MetaSound one-shots reuse one ring slot: the world's component
//      count does not grow across the second play.
//      SABOTAGE: let the MetaSound path allocate a component per play instead
//      of using the ring -> the count rises and the equality fails.
//
//   5. GrandpaNight.MetaSound.FootstepPlaysThroughTheSeam
//      The POSITIVE footstep path: with the authored graph live, one step
//      creates a MetaSoundSource component (not a procedural WAV), moves the
//      counter, and the probe line reads usable=1. Test 3's mirror image —
//      together they pin that the gate chooses the right branch in both
//      states, instead of only that the fallback works.
//      SABOTAGE: null the GetUsableMetaSound branch in PlaySurfaceStep ->
//      both class assertions fail (0 MetaSoundSource, 1 SoundWaveProcedural).
//
// WHAT IS NOT TESTED HERE, DELIBERATELY: that the graph AUDIBLY does anything
// with InSurface/InThreatState/InIntensity. That needs graph authoring plus a
// PIE listen (design §5.2 gate), and a headless test that claimed it would be
// asserting a field, not a sound.
//
// ENGINE / PROJECT FACTS THIS FILE IS BUILT AGAINST
//  * The fixture is transcribed from GNFootstepTestPrivate::FGNFootstepTestWorld
//    (GNAudioFootstepTests.cpp:107-223): InitializeStandalone, then
//    InitializeActorsForPlay, without which every spawned actor skips
//    PostInitializeComponents and ResolveLocalPlayerController returns null.
//  * A controller must be designated local EXPLICITLY
//    (SetAsLocalPlayerController, the call AGameModeBase::Login makes) or the
//    whole player-audio path returns before its first branch.
//  * /Game/ assets load in this test process: the same LoadObject call is
//    already proven at GNClothAssetTests.cpp:815 and :144.
//  * Log capture is a scoped FOutputDevice on FOutputDeviceRedirector, copied
//    from GNAudioDirectorTests.cpp:1170-1318 because that helper lives in
//    another file's private namespace and this lane may not promote it.

#include "Misc/AutomationTest.h"

#include "Character/GNCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformProcess.h"
#include "HAL/PlatformTime.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/ScopeLock.h"
#include "Sound/SoundBase.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectIterator.h"

namespace GNMetaSoundTestPrivate
{
	/**
	 * EditorContext | ClientContext so the suite runs both from the editor's
	 * Session Frontend and from a cooked -game client; ProductFilter alone as
	 * the single filter (AutomationTest.h:4128-4134 static_asserts exactly one).
	 * Transcribed from GNAudioDirectorTests.cpp:150-153.
	 */
	inline constexpr EAutomationTestFlags GMetaSoundTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	/**
	 * A standalone game instance with the director live on it.
	 *
	 * Transcribed from GNFootstepTestPrivate::FGNFootstepTestWorld
	 * (GNAudioFootstepTests.cpp:107-223). Two details are not optional, and both
	 * are documented there rather than re-derived here: the explicit
	 * `= default` (the deleted copy ctor would otherwise suppress the implicit
	 * default ctor), and the teardown ORDER (Shutdown while the world is whole,
	 * then DestroyWorldContext, then DestroyWorld).
	 */
	struct FGNMetaSoundTestWorld
	{
		FGNMetaSoundTestWorld() = default;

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

			GameInstance->InitializeStandalone(TEXT("GNMetaSoundTestWorld"));
			World = GameInstance->GetWorld();
			if (!Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World))
			{
				Destroy();
				return false;
			}

			// The step GNAudioFootstepTests.cpp:141-186 exists for: without it a
			// controller is never added to PlayerControllerList and every
			// player-audio path returns at its null-controller guard.
			World->InitializeActorsForPlay(FURL());
			if (!Test.TestTrue(TEXT("the fixture world reports its actors initialized"),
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

		~FGNMetaSoundTestWorld()
		{
			Destroy();
		}

	private:
		FGNMetaSoundTestWorld(const FGNMetaSoundTestWorld&) = delete;
		FGNMetaSoundTestWorld& operator=(const FGNMetaSoundTestWorld&) = delete;
	};

	/** Every UAudioComponent registered in one specific world (filtered so an
	 *  editor world or an earlier fixture's world cannot be counted). */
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
	 * positive duration. Transcribed from GNAudioFootstepTests.cpp:248-275 - the
	 * duration test is not decoration: a component that exists but carries no
	 * wave is a DIFFERENT failure from silence, and a bare count accepts it.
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

	/** How many of those components hold a sound of the named engine class. */
	int32 CountComponentsHoldingClass(UWorld* World, const TCHAR* ClassName)
	{
		int32 Count = 0;
		for (UAudioComponent* Component : CollectComponentsInWorld(World))
		{
			const USoundBase* const Sound = Component->Sound.Get();
			if (Sound && Sound->GetClass()->GetName() == ClassName)
			{
				++Count;
			}
		}
		return Count;
	}

	/**
	 * How many components are in Now but not in Before AND hold the named class.
	 *
	 * The NEW filter is load-bearing for the fallback assertion: the ambience
	 * beds are USoundWaveProcedural too, so a total count of procedural
	 * components in the world is 4-5 before any step and says nothing about
	 * which path the step took.
	 */
	int32 CountNewComponentsHoldingClass(const TArray<UAudioComponent*>& Before,
		const TArray<UAudioComponent*>& Now, const TCHAR* ClassName)
	{
		int32 Count = 0;
		for (UAudioComponent* Candidate : Now)
		{
			if (Before.Contains(Candidate))
			{
				continue;
			}
			const USoundBase* const Sound = Candidate->Sound.Get();
			if (Sound && Sound->GetClass()->GetName() == ClassName)
			{
				++Count;
			}
		}
		return Count;
	}

	/**
	 * FOutputDevice::Serialize is pure virtual in its 3-argument form
	 * (OutputDevice.h:150); FOutputDeviceRedirector::Get() is the 5.9 singleton
	 * (OutputDeviceRedirector.h:62). Copied from GNAudioDirectorTests.cpp:1170-1318,
	 * including the Mutex: the redirector delivers on its own thread and an
	 * unsynchronised TArray read is a data race that reads like a missing line.
	 */
	class FGNLogCapture final : public FOutputDevice
	{
	public:
		mutable FCriticalSection Mutex;
		TArray<FString> Lines;

		int32 Num() const
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			return Lines.Num();
		}

		FString LineAt(int32 Index) const
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			return Lines.IsValidIndex(Index) ? Lines[Index] : FString();
		}

		void Reset()
		{
			UE::TScopeLock<FCriticalSection> Lock(Mutex);
			Lines.Reset();
		}

		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type /*Verbosity*/, const FName& Category) override
		{
			if (Category == LogGNLog.GetCategoryName())
			{
				UE::TScopeLock<FCriticalSection> Lock(Mutex);
				Lines.Emplace(V);
			}
		}
	};

	/** Scoped Add/Remove on the redirector. */
	struct FGNScopedLogCapture
	{
		FGNLogCapture Capture;

		FGNScopedLogCapture()
		{
			FOutputDeviceRedirector::Get()->AddOutputDevice(&Capture);
		}

		~FGNScopedLogCapture()
		{
			FOutputDeviceRedirector::Get()->RemoveOutputDevice(&Capture);
		}

		/** The most recent captured line containing Needle, or an empty string. */
		FString LastLineContaining(const FString& Needle) const
		{
			UE::TScopeLock<FCriticalSection> Lock(Capture.Mutex);
			for (int32 Index = Capture.Lines.Num() - 1; Index >= 0; --Index)
			{
				if (Capture.Lines[Index].Contains(Needle))
				{
					return Capture.Lines[Index];
				}
			}
			return FString();
		}

		/** Bounded wait for a line — the redirector is an ASYNCHRONOUS sink, so
		 *  a line emitted synchronously is not yet in Lines when the call
		 *  returns. Reading once would report "no line" for a line that exists. */
		FString WaitForLineContaining(const FString& Needle, double TimeoutSeconds = 5.0) const
		{
			const double Deadline = FPlatformTime::Seconds() + TimeoutSeconds;
			for (;;)
			{
				const FString Found = LastLineContaining(Needle);
				if (!Found.IsEmpty())
				{
					return Found;
				}
				if (FPlatformTime::Seconds() >= Deadline)
				{
					return FString();
				}
				FPlatformProcess::Sleep(0.005f);
			}
		}

		/** Wait until the captured count has not moved for QuietSeconds. Used
		 *  for the negative/one-shot assertions, where reading once races the
		 *  in-flight lines. */
		int32 WaitForStableCount(double QuietSeconds = 0.25, double TimeoutSeconds = 3.0) const
		{
			const double Deadline = FPlatformTime::Seconds() + TimeoutSeconds;
			int32 LastCount = Capture.Num();
			double QuietSince = FPlatformTime::Seconds();
			for (;;)
			{
				FPlatformProcess::Sleep(0.005f);
				const int32 Now = Capture.Num();
				const double NowSeconds = FPlatformTime::Seconds();
				if (Now != LastCount)
				{
					LastCount = Now;
					QuietSince = NowSeconds;
				}
				else if (NowSeconds - QuietSince >= QuietSeconds)
				{
					return Now;
				}
				if (NowSeconds >= Deadline)
				{
					return LastCount;
				}
			}
		}
	};

	/** Count captured lines containing BOTH needles. */
	int32 CountLinesWith(const FGNScopedLogCapture& Capture, const TCHAR* A, const TCHAR* B)
	{
		int32 Count = 0;
		for (int32 Index = 0; Index < Capture.Capture.Num(); ++Index)
		{
			const FString Line = Capture.Capture.LineAt(Index);
			if (Line.Contains(A) && Line.Contains(B))
			{
				++Count;
			}
		}
		return Count;
	}
}

// ===========================================================================
// 1. Every asset the seam can name is real
// ===========================================================================

/**
 * The design's §4.1 test 1. The seam resolves assets by string path
 * (ResolveMetaSoundAsset), so a renamed, moved or deleted asset is otherwise
 * only discoverable as a silent fallback to the loose WAV in some other test's
 * log. This pins the paths themselves.
 *
 * EditorContext only, matching the /Game/ load precedent (GNClothAssetTests.cpp
 * uses EditorContext | ProductFilter at :403 and :784): a cooked client that
 * does not cook /Game/Audio/MetaSound (Config/DefaultGame.ini:190 at this
 * HEAD) cannot load these, and that is a cook decision, not a seam defect.
 *
 * The row set is SIX: the two family assets a w21 call site resolves by family
 * name (Footstep, whose contract gate is probed per step, and Ambience, the
 * bed family) plus the four per-stinger assets the route table names. The two
 * two legacy family assets are deliberately NOT pinned here: the editor lane
 * retired them (owner correction 2026-12-10), and a test that demanded a
 * deleted asset would fail for the right reason on the wrong file.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMetaSoundAssetsResolveTest,
	"GrandpaNight.MetaSound.AssetsResolve",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMetaSoundAssetsResolveTest::RunTest(const FString& Parameters)
{
	// SABOTAGE: rename or remove one .uasset under Content/Audio/MetaSound ->
	// that row's TestNotNull fails. Change one character of one path -> same.
	const TCHAR* const Rows[] =
	{
		TEXT("MS_GN_Footstep"),
		TEXT("MS_GN_Ambience"),
		TEXT("MS_GN_Stinger_Approach"),
		TEXT("MS_GN_Stinger_Whisper"),
		TEXT("MS_GN_Stinger_Jumpscare"),
		TEXT("MS_GN_Stinger_Death"),
	};

	for (const TCHAR* AssetName : Rows)
	{
		const FString Path = FString::Printf(TEXT("/Game/Audio/MetaSound/%s.%s"),
			AssetName, AssetName);
		USoundBase* const Asset = LoadObject<USoundBase>(nullptr, *Path);
		if (!TestNotNull(FString::Printf(TEXT("%s loads from %s"), AssetName, *Path), Asset))
		{
			continue;
		}

		const FString ClassName = Asset->GetClass()->GetName();
		TestEqual(FString::Printf(TEXT("%s is a MetaSoundSource (got '%s') - the seam's class gate "
			"refuses anything else"), AssetName, *ClassName),
			ClassName, FString(TEXT("MetaSoundSource")));

		// Recorded, not asserted: GetDuration on a MetaSoundSource reports its
		// graph's duration and is worth having in the log when a graph later
		// changes length, but a zero here would not by itself be a seam defect.
		AddInfo(FString::Printf(TEXT("%s duration=%.3f s"), AssetName, Asset->GetDuration()));
	}

	return true;
}

// ===========================================================================
// 2. The pure footstep parameter mapping
// ===========================================================================

/**
 * The design's §4.1 test 2. Pure: no world, no asset, no audio device. The
 * three gait rows and the puddle substitution are the whole contract the
 * footstep graph will read, so this is where they are pinned.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMetaSoundFootstepParameterMappingTest,
	"GrandpaNight.MetaSound.FootstepParameterMapping",
	GNMetaSoundTestPrivate::GMetaSoundTestFlags)

bool FGNMetaSoundFootstepParameterMappingTest::RunTest(const FString& Parameters)
{
	// SABOTAGE: swap the crouch and sprint rows in FootstepMetaSoundIntensity,
	// or make MakeFootstepMetaSoundParams use Context.Surface unconditionally
	// -> the puddle assertion fails. Both are one-line edits in the product.

	const EGNSurface Surface = EGNSurface::Gravel;
	const EGNThreatAudioState Threat = EGNThreatAudioState::Charge;

	// --- the three gaits ----------------------------------------------------
	FGNStepContext Crouched;
	Crouched.bCrouched = true;
	const FGNMetaSoundParams CrouchParams =
		UGNAudioDirector::MakeFootstepMetaSoundParams(Crouched, Surface, Threat);
	TestEqual(TEXT("crouch: InSurface is the surface passed in"),
		CrouchParams.Surface, static_cast<int32>(Surface));
	TestEqual(TEXT("crouch: InThreatState mirrors the director state"),
		CrouchParams.ThreatState, static_cast<int32>(Threat));
	TestEqual(TEXT("crouch: InIntensity 0.0"), CrouchParams.Intensity, 0.0f);

	FGNStepContext Walking;
	const FGNMetaSoundParams WalkParams =
		UGNAudioDirector::MakeFootstepMetaSoundParams(Walking, Surface, Threat);
	TestEqual(TEXT("walk: InIntensity 0.5"), WalkParams.Intensity, 0.5f);

	FGNStepContext Sprinting;
	Sprinting.bSprinting = true;
	const FGNMetaSoundParams SprintParams =
		UGNAudioDirector::MakeFootstepMetaSoundParams(Sprinting, Surface, Threat);
	TestEqual(TEXT("sprint: InIntensity 1.0"), SprintParams.Intensity, 1.0f);

	// --- the puddle substitution -------------------------------------------
	//
	// The caller may pass the RAW context surface (Gravel here); a puddle step
	// must still tell the graph WetConcrete, because no StandingWater surface is
	// wired (no EGNSurface enumerator or GClipTable row) and PlaySurfaceStep's
	// wet transform plays the concrete pool. PlaySurfaceStep passes its
	// already-substituted surface, so this is idempotent at the real call site.
	FGNStepContext Puddle;
	Puddle.bInPuddle = true;
	Puddle.PuddleStrength = 1.0f;
	const FGNMetaSoundParams PuddleParams =
		UGNAudioDirector::MakeFootstepMetaSoundParams(Puddle, Surface, Threat);
	TestEqual(TEXT("puddle: InSurface is WetConcrete even though the caller passed Gravel"),
		PuddleParams.Surface, static_cast<int32>(EGNSurface::WetConcrete));

	// A puddle at zero strength is dry: the flag alone must not substitute.
	FGNStepContext DryPuddle;
	DryPuddle.bInPuddle = true;
	DryPuddle.PuddleStrength = 0.0f;
	const FGNMetaSoundParams DryParams =
		UGNAudioDirector::MakeFootstepMetaSoundParams(DryPuddle, Surface, Threat);
	TestEqual(TEXT("puddle strength 0.0: the caller's surface survives"),
		DryParams.Surface, static_cast<int32>(Surface));

	return true;
}

// ===========================================================================
// 3. A missing footstep asset still plays, and logs once
// ===========================================================================

/**
 * The design's §4.1 test 3, driven through the SHIPPING path: a real local
 * controller possessing a real AGNCharacter, moved one footstep interval, with
 * Tick doing the driving. The forced-missing seam stands in for "the asset is
 * absent or the cook excluded the directory" — the authored graph itself
 * declares the contract (probe line `declared_by_graph=3 ... usable=1`), so
 * the refusal this test measures is created by the seam, not inherited from
 * the asset. Its mirror is test 5, which measures the same step with the gate
 * open; together they pin both branches of the choice.
 *
 * The counter alone would prove nothing (it is the director's own number); the
 * component diff is the pre-existing observable, and the loose path is
 * identified by the sound's class (SoundWaveProcedural, not MetaSoundSource).
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMetaSoundFootstepFallsBackWhenAssetMissingTest,
	"GrandpaNight.MetaSound.FootstepFallsBackWhenAssetMissing",
	GNMetaSoundTestPrivate::GMetaSoundTestFlags)

bool FGNMetaSoundFootstepFallsBackWhenAssetMissingTest::RunTest(const FString& Parameters)
{
	using namespace GNMetaSoundTestPrivate;

	// SABOTAGE: in PlaySurfaceStep, replace the null-asset fall-through with
	// `return false` -> no component appears and the counter does not move.
	// Skip the miss log in ResolveMetaSoundAsset -> the line count is 0. This
	// step plays ONCE, so the line cap here is "one play, one line", not the
	// latch; the latch (two plays, one line) is pinned by the w19 test
	// GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce
	// (GNAudioDirectorTests.cpp:4258).

	FGNScopedLogCapture ScopedCapture;

	FGNMetaSoundTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* const Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- the fixture: a local controller possessing an AGNCharacter ---------
	APlayerController* const PC = TestWorld.World->SpawnActor<APlayerController>();
	if (!TestNotNull(TEXT("SpawnActor<APlayerController>"), PC))
	{
		return false;
	}
	PC->SetAsLocalPlayerController();
	if (!TestTrue(TEXT("the controller is local - ResolveLocalPlayerController gates the whole player-audio path on it"),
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
	if (!TestTrue(TEXT("the local controller possesses the character"),
		PC->GetPawn() == Character))
	{
		return false;
	}

	const float IntervalCm = Character->GetFootstepIntervalDistance();
	if (!TestTrue(FString::Printf(TEXT("the pawn reports a positive footstep interval (got %.2f cm)"),
			IntervalCm), IntervalCm > 0.0f))
	{
		return false;
	}

	// The seconds gate, set explicitly as GNAudioFootstepTests.cpp:428-429 does:
	// the emitter is rate-limited as well as cadence-limited, and a test that
	// left the shipped value in place would be asserting around a gate it did
	// not control. Restored before return.
	const float SavedGate = Director->MinFootstepIntervalSeconds;
	Director->MinFootstepIntervalSeconds = 0.20f;

	// The refusal seam, set BEFORE the first resolve so the very first step
	// below is the call that emits the one miss line.
	Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Footstep, true);

	// Warm up: the first tick brings the beds up and primes the cadence, and a
	// baseline taken before that would count the beds as footsteps.
	Director->Tick(0.016f);
	Director->Tick(0.016f);

	const int32 StepsAtStart = Director->GetPlayerFootstepCount();
	const TArray<UAudioComponent*> ComponentsBefore = CollectComponentsInWorld(TestWorld.World);

	// Move one interval, then let Tick emit. The teleport satisfies the
	// distance predicate exactly as walking does (GNAudioFootstepTests.cpp:277-303).
	USceneComponent* const Root = Character->GetRootComponent();
	if (!TestNotNull(TEXT("the character's root component exists to be moved"), Root))
	{
		return false;
	}
	Root->SetWorldLocation(FVector(IntervalCm * 1.5f, 0.0f, 0.0f),
		/*bSweep*/ false, nullptr, ETeleportType::TeleportPhysics);

	// Reset immediately before the step, so the miss line counted below can
	// only have come from it.
	ScopedCapture.Capture.Reset();
	Director->Tick(0.016f);

	// THE PRIMARY ASSERTION: a component that was not there before, holding a
	// clip. A null asset must never silence a step.
	const TArray<UAudioComponent*> ComponentsAfter = CollectComponentsInWorld(TestWorld.World);
	TestEqual(TEXT("with the footstep family missing, the step still puts exactly one NEW "
		"UAudioComponent holding a clip into the world"),
		CountNewPlayingComponents(ComponentsBefore, ComponentsAfter), 1);

	TestEqual(TEXT("and the director's own step counter moved by exactly one"),
		Director->GetPlayerFootstepCount(), StepsAtStart + 1);

	// The loose path is identifiable by class: a NEW procedural wave, not a
	// graph. "NEW" is what makes this meaningful — the ambience beds are
	// procedural and were already in the world before the step.
	TestEqual(TEXT("the fallback played the loose-WAV path (one NEW SoundWaveProcedural component)"),
		CountNewComponentsHoldingClass(ComponentsBefore, ComponentsAfter,
			TEXT("SoundWaveProcedural")), 1);

	// Exactly one miss line, for the one asset, not one per attempt.
	ScopedCapture.WaitForStableCount();
	TestEqual(TEXT("the missing footstep family is logged ONCE, not once per step"),
		CountLinesWith(ScopedCapture, TEXT("metasound missing"), TEXT("family=Footstep")), 1);

	Director->ForceMetaSoundMissingForTesting(EGNMetaSoundFamily::Footstep, false);
	Director->MinFootstepIntervalSeconds = SavedGate;
	return true;
}

// ===========================================================================
// 4. Two MetaSound one-shots reuse one ring slot
// ===========================================================================

/**
 * The design's §4.1 test 4, through the shipping route: PlayOneShot with a
 * registered stinger id, which is what SetThreatState calls. The ring's whole
 * reason for existing is that a play never allocates a 13th source; this pins
 * the MetaSound branch to that property (the same one the WAV one-shot path
 * already has).
 *
 * The wait between the two plays is not cosmetic: the ring only hands back a
 * slot whose component has stopped, so a second immediate play of a still-
 * audible one-shot legitimately takes the NEXT slot. Reuse is a claim about
 * "after the first finishes", and the test has to create that condition.
 */
// EditorContext only, for the same reason as test 1: this test REQUIRES the
// MetaSoundSource asset to load, and Config/DefaultGame.ini:190 excludes
// /Game/Audio/MetaSound from the cook, so a cooked ClientContext build has no
// MS_GN_Stinger_Approach at all and every play here would take the loose-WAV
// path. That is a cook decision, not a seam defect, and the correct population
// for this claim is the editor one.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMetaSoundOneShotPoolReuseTest,
	"GrandpaNight.MetaSound.OneShotPoolReuse",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMetaSoundOneShotPoolReuseTest::RunTest(const FString& Parameters)
{
	using namespace GNMetaSoundTestPrivate;

	// SABOTAGE: make the MetaSound branch construct its own UAudioComponent per
	// play (NewObject instead of AcquireOneShotVoice) -> the count after the
	// second play is 2 and the equality fails.

	FGNMetaSoundTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* const Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	const FName StingerId(TEXT("Stinger_Approach"));

	// The route exists on the registry (PlayOneShot refuses unknown ids before
	// it ever reaches the seam), and on disk it has a dedicated asset.
	TestTrue(TEXT("Stinger_Approach is a registered clip, so this drives the shipping funnel"),
		Director->IsClipRegistered(StingerId));

	const bool bFirst = Director->PlayOneShot(StingerId, /*VolumeDb*/ 0.0f, /*Pitch*/ 1.0f);
	TestTrue(TEXT("the first stinger play succeeds through the MetaSound route"), bFirst);

	const int32 MetaComponentsAfterFirst =
		CountComponentsHoldingClass(TestWorld.World, TEXT("MetaSoundSource"));
	TestEqual(TEXT("the first play created exactly one MetaSoundSource component"),
		MetaComponentsAfterFirst, 1);
	const int32 AllComponentsAfterFirst = CollectComponentsInWorld(TestWorld.World).Num();

	// The suite's null audio device does not advance a sound's clock, so a
	// MetaSound one-shot never reports finished on its own here — measured: the
	// first run of this test timed out the wait below and FAILED on
	// _staging/testrun_w21gate_nullrhi.log.copy. The ring frees a slot when its
	// component STOPS (AcquireOneShotVoice), so the test creates the finished
	// state explicitly — the same component state a natural end produces — and
	// the bounded poll below then has nothing left to wait for.
	for (UAudioComponent* Component : CollectComponentsInWorld(TestWorld.World))
	{
		if (Component->Sound && Component->Sound->GetClass()->GetName() == TEXT("MetaSoundSource"))
		{
			Component->Stop();
		}
	}

	// Let the first graph end. The ring only hands back a slot whose component
	// has STOPPED (AcquireOneShotVoice), so a second play while the first is
	// still audible legitimately takes the NEXT slot - reuse is a claim about
	// "after the first finishes", and the test has to create that condition.
	// Bounded poll rather than ConditionalSleep: that helper has no timeout of
	// its own, and a graph that never stopped must not hang the suite.
	bool bFirstStopped = false;
	const double Deadline = FPlatformTime::Seconds() + 10.0;
	for (;;)
	{
		bFirstStopped = true;
		for (UAudioComponent* Component : CollectComponentsInWorld(TestWorld.World))
		{
			if (Component->IsPlaying())
			{
				bFirstStopped = false;
				break;
			}
		}
		if (bFirstStopped || FPlatformTime::Seconds() >= Deadline)
		{
			break;
		}
		FPlatformProcess::Sleep(0.01f);
	}
	if (!TestTrue(TEXT("the first MetaSound one-shot finished within 10 s, so its ring slot is "
		"genuinely free and the reuse below is a meaningful claim"), bFirstStopped))
	{
		return true;
	}

	const bool bSecond = Director->PlayOneShot(StingerId, /*VolumeDb*/ 0.0f, /*Pitch*/ 1.0f);
	TestTrue(TEXT("the second stinger play succeeds through the MetaSound route"), bSecond);

	TestEqual(TEXT("the second MetaSound one-shot reused the ring slot - the component count did NOT grow"),
		CollectComponentsInWorld(TestWorld.World).Num(), AllComponentsAfterFirst);
	TestEqual(TEXT("and no second MetaSoundSource component exists in the world"),
		CountComponentsHoldingClass(TestWorld.World, TEXT("MetaSoundSource")), 1);

	return true;
}

// ===========================================================================
// 5. The live footstep seam: the authored graph is what a step plays
// ===========================================================================

/**
 * The design's §4.1 test 3 in the OTHER direction. Test 3 pins that a refused
 * family falls back to the loose WAV; this pins that a usable family is the
 * path a step actually takes — the regression a fallback-only suite would
 * report green while every footstep silently left the authored graph.
 *
 * Driven through the shipping path exactly as test 3 is (real local player,
 * real Tick, one interval of movement, NO ForceMetaSoundMissingForTesting).
 * The class assertions are test 3's instrument read in the opposite
 * direction: a NEW MetaSoundSource component is the graph, a NEW
 * SoundWaveProcedural component is the loose path, and the NEW filter keeps
 * the ambience beds out of both counts.
 *
 * EditorContext only: this test REQUIRES MS_GN_Footstep to load, and the cook
 * still excludes /Game/Audio/MetaSound (Config/DefaultGame.ini:190 at this
 * HEAD, owed to W12).
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMetaSoundFootstepPlaysThroughTheSeamTest,
	"GrandpaNight.MetaSound.FootstepPlaysThroughTheSeam",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMetaSoundFootstepPlaysThroughTheSeamTest::RunTest(const FString& Parameters)
{
	using namespace GNMetaSoundTestPrivate;

	// SABOTAGE: null the GetUsableMetaSound branch in PlaySurfaceStep (delete
	// the `if` so control always reaches the loose-WAV path below it) -> the
	// step creates a SoundWaveProcedural component instead of a MetaSoundSource
	// one and BOTH class assertions fail. The probe-line assertion fails
	// independently if the graph loses a declared input, because then the gate
	// reads usable=0 and the correct behaviour is to refuse the family.

	FGNScopedLogCapture ScopedCapture;

	FGNMetaSoundTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}
	UGNAudioDirector* const Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- the fixture: a local controller possessing an AGNCharacter ---------
	APlayerController* const PC = TestWorld.World->SpawnActor<APlayerController>();
	if (!TestNotNull(TEXT("SpawnActor<APlayerController>"), PC))
	{
		return false;
	}
	PC->SetAsLocalPlayerController();
	if (!TestTrue(TEXT("the controller is local - ResolveLocalPlayerController gates the whole player-audio path on it"),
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
	if (!TestTrue(TEXT("the local controller possesses the character"),
		PC->GetPawn() == Character))
	{
		return false;
	}

	const float IntervalCm = Character->GetFootstepIntervalDistance();
	if (!TestTrue(FString::Printf(TEXT("the pawn reports a positive footstep interval (got %.2f cm)"),
			IntervalCm), IntervalCm > 0.0f))
	{
		return false;
	}

	const float SavedGate = Director->MinFootstepIntervalSeconds;
	Director->MinFootstepIntervalSeconds = 0.20f;

	// The POSITIVE path: nothing is forced. The family's usability is whatever
	// the authored asset declares - that is exactly the claim under test.

	// Warm up: the first tick brings the beds up and primes the cadence, and a
	// baseline taken before that would count the beds as footsteps.
	Director->Tick(0.016f);
	Director->Tick(0.016f);

	const int32 StepsAtStart = Director->GetPlayerFootstepCount();
	const TArray<UAudioComponent*> ComponentsBefore = CollectComponentsInWorld(TestWorld.World);

	USceneComponent* const Root = Character->GetRootComponent();
	if (!TestNotNull(TEXT("the character's root component exists to be moved"), Root))
	{
		return false;
	}
	Root->SetWorldLocation(FVector(IntervalCm * 1.5f, 0.0f, 0.0f),
		/*bSweep*/ false, nullptr, ETeleportType::TeleportPhysics);

	// Reset immediately before the step: every line read below can only have
	// come from this tick.
	ScopedCapture.Capture.Reset();
	Director->Tick(0.016f);

	const TArray<UAudioComponent*> ComponentsAfter = CollectComponentsInWorld(TestWorld.World);

	// THE PRIMARY ASSERTION: the step created a graph component. Duration is
	// deliberately NOT part of this count (unlike test 3's playing count): a
	// MetaSoundSource does not report the generated wave's duration the way a
	// procedural wave does, and the branch identity is the claim here.
	TestEqual(TEXT("with the authored graph live, the step plays the MetaSound branch "
		"(exactly one NEW MetaSoundSource component)"),
		CountNewComponentsHoldingClass(ComponentsBefore, ComponentsAfter,
			TEXT("MetaSoundSource")), 1);

	// And it did NOT slip to the loose path.
	TestEqual(TEXT("the loose-WAV path did not run (zero NEW SoundWaveProcedural components)"),
		CountNewComponentsHoldingClass(ComponentsBefore, ComponentsAfter,
			TEXT("SoundWaveProcedural")), 0);

	TestEqual(TEXT("the director's own step counter moved by exactly one"),
		Director->GetPlayerFootstepCount(), StepsAtStart + 1);

	// The graph probe line is the gate's own statement about the asset, and the
	// branch taken above must be the one that line authorises. One step, one
	// epoch, one probe line.
	ScopedCapture.WaitForStableCount();
	TestEqual(TEXT("the family probe read the authored contract as usable (exactly one usable=1 line)"),
		CountLinesWith(ScopedCapture, TEXT("metasound family=Footstep"), TEXT("usable=1")), 1);

	Director->MinFootstepIntervalSeconds = SavedGate;
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
