// Night with Grandpa — UGNAudioDirector world-cleanup test.
//
// DEFECT D2, from _staging/roadmap/ensure_triage_2026-12-08.md §3 and the fix
// design in _staging/roadmap/w20_d2_prep.md:
//
//   Every pooled UAudioComponent is created with the WORLD as its outer
//   (GNAudioDirector.cpp:3219, RegisterComponentWithWorld at :3229; the
//   MetaSound path at :2253/:2259) and registered into that world without an
//   owning actor. Before HandleWorldCleanup the voices were swept only in
//   Deinitialize, and a LEVEL TRAVEL never runs Deinitialize: UEngine::LoadMap
//   tears the world down
//   (UnrealEngine.cpp:15674) without calling UGameInstance::Shutdown, the only
//   caller of SubsystemCollection.Deinitialize (GameInstance.cpp:167). The
//   components therefore survive into the engine's own
//   ValidateComponentsRegistration (World.cpp:6496) and trip its ensure
//   (World.cpp:6277) on every L_ParkNight teardown. Measured in the shipped
//   build: _staging/w92_runB.log:2314 lists ten such components.
//
// WHAT THIS TEST PROVES. The pool is built through the real entry points of
// both voice kinds on the world-outered path: PlayOneShot (the one-shot ring)
// and PlayCarouselCue (the single CarouselVoice, GNAudioDirector.h:1748, which
// is NOT in OneShots). After FWorldDelegates::OnWorldCleanup broadcasts for
// the world a pool was built in, no pooled component outered to that world is
// still REGISTERED — the half of the engine validator's predicate
// (IsRegistered() && IsRenderStateCreated(), World.cpp:6256) that this defect
// actually leaves set, and the half DestroyComponent clears synchronously — and
// the director still serves a voice afterwards (the pool rebuilds lazily,
// GNAudioDirector.cpp:3217-3230). In a rendering process the render-state half
// is asserted as well, because that is the only population where the engine
// creates it.
//
// WHY THE PREMISE SPLITS THE PREDICATE. UActorComponent::ExecuteRegisterEvents
// creates render state only under FApp::CanEverRender() (ActorComponent.cpp:
// 2522), and that is false in a -nullrhi process by definition (App.h's
// CanEverRender() ends in `!(USE_NULL_RHI || IsNullRHIRequested())`, and
// IsNullRHIRequested() parses -nullrhi from the command line). In that
// population bRenderStateCreated is false for every component that exists, so
// asserting it there is a statement about the harness, and a decisive count
// filtered on it is structurally zero and cannot fail — the defect would
// survive its own test. Registration is observable in BOTH populations, and it
// is sufficient: ExecuteUnregisterEvents destroys whatever render state was
// created BEFORE it clears bRegistered (ActorComponent.cpp:2539-2546), so
// "not registered" implies "no render state" wherever render state can exist.
//
// WHY THE TEST DUPLICATES THE PREDICATE AT ALL. ValidateComponentsRegistration's
// body is compiled `#if !WITH_EDITOR` (World.cpp:6248), and the project's suite
// runs against UnrealEditor.exe, so the engine's Error/ensure can never fire
// in-suite. A log-scrape would be green in every build the suite runs in; this
// test duplicates the predicate on purpose. Do not "simplify" it away.
//
// THE CENSUS TRAP. Components are censused by GetOuter(), not by GetWorld():
// UnregisterComponent sets WorldPrivate to nullptr (ActorComponent.cpp:2155),
// so a `GetWorld() == World` filter cannot see either the survivors or the
// fresh component. The saved pointers are TWeakObjectPtr because
// DestroyComponent marks its target as garbage (ActorComponent.cpp:2207).
//
// SABOTAGE RECIPE (required, and it must be run by the lane):
//   Comment out the subscription in UGNAudioDirector::Initialize
//   (GNAudioDirector.cpp, the `WorldCleanupHandle = FWorldDelegates::
//   OnWorldCleanup.AddUObject(...)` line), rebuild, run this test alone.
//   Expected RED, with its own message:
//     "decisive: after the OnWorldCleanup broadcast, N pooled UAudioComponent(s)
//      outered to the cleaned world are still REGISTERED — HandleWorldCleanup
//      must destroy every voice in the cleaned world before
//      ValidateComponentsRegistration runs later in the same cleanup
//      (World.cpp:6496)"
//   Restore the line, rebuild, expect green. A test that cannot fail on the
//   unfixed tree is not a test.
//
// FLAGS: EditorContext | ClientContext | ProductFilter — the sibling audio
// tests' trio (GNAudioDirectorTests.cpp:146-149), deliberately WITHOUT
// NonNullRHI. The -nullrhi population is the suite of record, and the
// registration half is fully observable there (see above). A revision at
// 2026-12-09 03:59 added NonNullRHI to skip this test where the old two-part
// premise failed; that trades a broken assertion for missing coverage, which
// this file no longer needs. The RHI population keeps the full predicate and
// was measured green with it before this fixture change
// (_staging/testrun_w20w3_d2base_rhi.log.copy:3723, Result={Success}).

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Misc/App.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"
#include "UObject/UObjectIterator.h"

namespace GNAudioWorldCleanupTestPrivate
{
	inline constexpr EAutomationTestFlags GWorldCleanupTestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	// =====================================================================
	// A live, headless game world for this one test
	// =====================================================================
	//
	// DUPLICATED ON PURPOSE from GNAudioDirectorTests.cpp:899-973, where it is
	// file-local. A second test file cannot reuse it without editing that file,
	// which is outside this lane's ownership. The mechanism is the point:
	//
	// UGameInstance::InitializeStandalone creates a world context, a dummy
	// UWorld and calls Init(), and Init() runs SubsystemCollection.Initialize
	// (GameInstance.cpp:129) — that is the whole reason GetSubsystem<
	// UGNAudioDirector>() is reachable with no editor and no PIE session.
	//
	// Teardown order is load-bearing and copied with the rest: Shutdown() first,
	// while the world is still whole (it runs SubsystemCollection.Deinitialize,
	// GameInstance.cpp:167, which destroys the pooled components and removes the
	// OnWorldCleanup subscription), then DestroyWorldContext, then DestroyWorld.
	struct FGNTestWorld
	{
		FGNTestWorld() = default;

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

			GameInstance->InitializeStandalone(TEXT("GNAudioWorldCleanupTestWorld"));
			World = GameInstance->GetWorld();

			// ResolveWorld() forwards to exactly this (GNAudioDirector.cpp:4066-4076),
			// so a null here means every Play* entry point will return false for
			// a reason that has nothing to do with the director.
			if (!Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World))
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

		~FGNTestWorld()
		{
			Destroy();
		}

	private:
		FGNTestWorld(const FGNTestWorld&) = delete;
		FGNTestWorld& operator=(const FGNTestWorld&) = delete;
	};

	/**
	 * Every UAudioComponent outered to one specific world, sounding or not.
	 *
	 * OUTER, deliberately — not GetWorld(). UnregisterComponent nulls
	 * WorldPrivate (ActorComponent.cpp:2155), so a GetWorld() filter silently
	 * stops finding a component the moment it is unregistered, which is exactly
	 * the state this test has to observe. The outer never changes.
	 */
	void CollectComponentsOuteredTo(UWorld* World, TArray<TWeakObjectPtr<UAudioComponent>>& Out)
	{
		for (TObjectIterator<UAudioComponent> It; It; ++It)
		{
			UAudioComponent* Component = *It;
			if (Component && Component->GetOuter() == World)
			{
				Out.Add(Component);
			}
		}
	}

	/** Registered components outered to one world; the post-cleanup census. */
	int32 CountRegisteredOuteredTo(UWorld* World)
	{
		int32 Count = 0;
		for (TObjectIterator<UAudioComponent> It; It; ++It)
		{
			UAudioComponent* Component = *It;
			if (Component && Component->GetOuter() == World && Component->IsRegistered())
			{
				++Count;
			}
		}
		return Count;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioPoolDoesNotSurviveWorldCleanupTest,
	"GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup",
	GNAudioWorldCleanupTestPrivate::GWorldCleanupTestFlags)

bool FGNAudioPoolDoesNotSurviveWorldCleanupTest::RunTest(const FString& Parameters)
{
	using namespace GNAudioWorldCleanupTestPrivate;

	FGNTestWorld TestWorld;
	if (!TestWorld.Create(*this))
	{
		return false;
	}

	UGNAudioDirector* Director = TestWorld.GetDirector();
	if (!TestNotNull(TEXT("UGNAudioDirector"), Director))
	{
		return false;
	}

	// --- 1. Build the pool through the real entry points -----------------
	//
	// Three plays on three distinct generated-lane ids (the registry ids the
	// sibling inventory test lists at GNAudioDirectorTests.cpp:576-615). On a
	// live audio device this fills three ring slots; with a null device
	// IsPlaying() is false and AcquireOneShotVoice (GNAudioDirector.cpp:3045)
	// reuses one slot. PlayCarouselCue below creates one more component on
	// CarouselVoice. The premise below therefore demands AT LEAST ONE
	// component, not one per play — the defect is about a component existing in
	// a world, not about how many slots the mixer happened to keep busy.
	const TCHAR* const ClipIds[] =
	{
		TEXT("Metal_Creak_01"),
		TEXT("Door_Swing"),
		TEXT("Bucket_Drop"),
	};
	for (const TCHAR* ClipId : ClipIds)
	{
		if (!TestTrue(
			FString::Printf(TEXT("premise: PlayOneShot('%s') starts a pooled voice (false here means an unreadable WAV, not a broken pool)"), ClipId),
			Director->PlayOneShot(FName(ClipId))))
		{
			return false;
		}
	}

	// A carousel cue lives on its own FGNDirectorVoice (CarouselVoice,
	// GNAudioDirector.h:1748), created lazily by StartClipOnVoice on the same
	// world-outered path (:3219). It is NOT in OneShots, and HandleWorldCleanup
	// must sweep it too (sabotage: delete the DestroyIfInWorld(CarouselVoice)
	// line -> this test's decisive count becomes 1).
	if (!TestTrue(
		TEXT("premise: PlayCarouselCue('Carousel_SpinUp') starts the carousel voice"),
		Director->PlayCarouselCue(FName(TEXT("Carousel_SpinUp")), FVector(1200.0, -800.0, 150.0))))
	{
		return false;
	}

	TArray<TWeakObjectPtr<UAudioComponent>> Pooled;
	CollectComponentsOuteredTo(TestWorld.World, Pooled);
	if (!TestTrue(
		FString::Printf(TEXT("premise: the pool created UAudioComponent(s) outered to the fixture world (found %d)"), Pooled.Num()),
		Pooled.Num() >= 1))
	{
		return false;
	}

	// Premise 2 is what makes the decisive assertion non-vacuous: a component
	// that is not registered cannot prove that cleanup unregisters anything.
	// The registration half of the engine's predicate (World.cpp:6256) is
	// demanded of every population; the render-state half only of a process that
	// can render, because ActorComponent.cpp:2522 never creates it under
	// -nullrhi (see the header note). The count is reported either way, so both
	// suite logs carry it.
	int32 WithRenderState = 0;
	for (const TWeakObjectPtr<UAudioComponent>& Weak : Pooled)
	{
		UAudioComponent* Component = Weak.Get();
		if (!TestNotNull(TEXT("premise: every collected component is alive"), Component))
		{
			return false;
		}
		if (Component->IsRenderStateCreated())
		{
			++WithRenderState;
		}
		if (!TestTrue(
			TEXT("premise: every pooled component starts REGISTERED — the registration half of ValidateComponentsRegistration's predicate (World.cpp:6256), which must hold in every suite population"),
			Component->IsRegistered()))
		{
			return false;
		}
		if (FApp::CanEverRender() && !TestTrue(
			TEXT("premise (rendering process): every pooled component also has render state created — the engine's full predicate (World.cpp:6256)"),
			Component->IsRenderStateCreated()))
		{
			return false;
		}
	}
	AddInfo(FString::Printf(
		TEXT("canvas: FApp::CanEverRender()=%d, %d of %d pooled component(s) have render state — it is created only when CanEverRender() is true (ActorComponent.cpp:2522)"),
		FApp::CanEverRender() ? 1 : 0, WithRenderState, Pooled.Num()));

	// --- 2. The engine's own cleanup broadcast, simulated -----------------
	//
	// This is the delegate UWorld::CleanupWorldInternal fires first
	// (World.cpp:6326), before ValidateComponentsRegistration runs at the end of
	// the same cleanup (World.cpp:6496). Broadcasting it here exercises the
	// production subscription itself — a direct call to the handler would stay
	// green if the subscription line were deleted, which is the sabotage this
	// test must catch.
	FWorldDelegates::OnWorldCleanup.Broadcast(TestWorld.World, /*bSessionEnded*/ false, /*bCleanupResources*/ true);

	// --- 3. THE DECISIVE ASSERTION ---------------------------------------
	//
	// Counted on REGISTRATION in every population. Under -nullrhi
	// bRenderStateCreated is false for every component that exists
	// (ActorComponent.cpp:2522), so a count filtered on it would be
	// structurally zero and this assertion could not fail — the defect would
	// survive its own test. Registration is exactly what the defect leaves
	// behind, and what the fix clears synchronously here: DestroyComponent ->
	// UnregisterComponent (:2180-2183) -> ExecuteUnregisterEvents (:2537) ->
	// OnUnregister (:1625).
	int32 StillRegistered = 0;
	int32 StillRenderState = 0;
	for (const TWeakObjectPtr<UAudioComponent>& Weak : Pooled)
	{
		UAudioComponent* Component = Weak.Get();
		if (Component && Component->IsRegistered())
		{
			++StillRegistered;
		}
		if (Component && Component->IsRenderStateCreated())
		{
			++StillRenderState;
		}
	}
	TestEqual(
		FString::Printf(
			TEXT("decisive: after the OnWorldCleanup broadcast, %d pooled UAudioComponent(s) outered to the cleaned world are still REGISTERED — HandleWorldCleanup must destroy every voice in the cleaned world before ValidateComponentsRegistration runs later in the same cleanup (World.cpp:6496)"),
			StillRegistered),
		StillRegistered, 0);
	if (FApp::CanEverRender())
	{
		TestEqual(
			FString::Printf(
				TEXT("decisive (rendering process): %d pooled UAudioComponent(s) still have render state created after the OnWorldCleanup broadcast — the engine's full predicate (World.cpp:6256)"),
				StillRenderState),
			StillRenderState, 0);
	}

	// --- 4. The director still serves a voice afterwards ------------------
	//
	// The fix destroys the ring rather than disabling it; the next play must
	// rebuild a component lazily (StartClipOnVoice, GNAudioDirector.cpp:3217-3230).
	// Counted as a delta so a bed the engine happens to start between statements
	// cannot make the check pass or fail on its own.
	const int32 RegisteredAfterCleanup = CountRegisteredOuteredTo(TestWorld.World);
	TestTrue(
		TEXT("the director serves a voice after the cleanup broadcast (the pool is rebuilt lazily)"),
		Director->PlayOneShot(TEXT("Metal_Creak_01")));
	TestTrue(
		TEXT("a fresh registered UAudioComponent exists in the world after the rebuild"),
		CountRegisteredOuteredTo(TestWorld.World) > RegisteredAfterCleanup);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
