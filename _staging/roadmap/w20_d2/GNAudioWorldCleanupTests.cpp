// Night with Grandpa — UGNAudioDirector world-cleanup test.
//
// DEFECT D2, from _staging/roadmap/ensure_triage_2026-12-08.md §3 and the fix
// design in _staging/roadmap/w20_d2_prep.md:
//
//   Every pooled UAudioComponent is created with the WORLD as its outer
//   (GNAudioDirector.cpp:2213) and registered into that world without an owning
//   actor (:2223). The ring is swept only in Deinitialize, and a LEVEL TRAVEL
//   never runs Deinitialize: UEngine::LoadMap tears the world down
//   (UnrealEngine.cpp:15674) without calling UGameInstance::Shutdown, the only
//   caller of SubsystemCollection.Deinitialize (GameInstance.cpp:167). The
//   components therefore survive into the engine's own
//   ValidateComponentsRegistration (World.cpp:6496) and trip its ensure
//   (World.cpp:6277) on every L_ParkNight teardown. Measured in the shipped
//   build: _staging/w92_runB.log:2314 lists ten such components.
//
// WHAT THIS TEST PROVES. After FWorldDelegates::OnWorldCleanup broadcasts for
// the world a pool was built in, no pooled component outered to that world is
// still registered with render state created — the exact two-part predicate the
// engine's validator checks (World.cpp:6256) — and the director still serves a
// voice afterwards (the pool rebuilds lazily, GNAudioDirector.cpp:2211-2224).
//
// WHY THE TEST ASSERTS THE PREDICATE ITSELF. ValidateComponentsRegistration's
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
//     "after a world-cleanup broadcast, N pooled UAudioComponent(s) outered to
//      the cleaned world are still registered with render state created — the
//      engine's own predicate (World.cpp:6256) must be false for all of them
//      before ValidateComponentsRegistration runs (World.cpp:6496)"
//   Restore the line, rebuild, expect green. A test that cannot fail on the
//   unfixed tree is not a test.
//
// FLAGS: EditorContext | ClientContext | ProductFilter — the same trio the
// sibling audio tests use (GNAudioDirectorTests.cpp:146-149). No RequiresUser,
// no NonNullRHI: nothing here renders and nothing needs a human.

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"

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

			// ResolveWorld() forwards to exactly this (GNAudioDirector.cpp:3060-3070),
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
	// IsPlaying() is false and AcquireOneShotVoice (GNAudioDirector.cpp:2039)
	// reuses one slot. The premise below therefore demands AT LEAST ONE
	// component, not exactly three — the defect is about a component existing in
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

	TArray<TWeakObjectPtr<UAudioComponent>> Pooled;
	CollectComponentsOuteredTo(TestWorld.World, Pooled);
	if (!TestTrue(
		FString::Printf(TEXT("premise: the pool created UAudioComponent(s) outered to the fixture world (found %d)"), Pooled.Num()),
		Pooled.Num() >= 1))
	{
		return false;
	}

	// Premise 2 is what makes the decisive assertion non-vacuous: if the
	// components were not registered with render state created, "zero
	// survivors" would be true before the fix as well. This is the engine's own
	// two-part predicate (World.cpp:6256), read back through the public
	// accessors.
	for (const TWeakObjectPtr<UAudioComponent>& Weak : Pooled)
	{
		UAudioComponent* Component = Weak.Get();
		if (!TestNotNull(TEXT("premise: every collected component is alive"), Component))
		{
			return false;
		}
		if (!TestTrue(
			TEXT("premise: every pooled component starts registered with render state created — the exact predicate ValidateComponentsRegistration checks (World.cpp:6256)"),
			Component->IsRegistered() && Component->IsRenderStateCreated()))
		{
			return false;
		}
	}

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
	int32 StillRegistered = 0;
	for (const TWeakObjectPtr<UAudioComponent>& Weak : Pooled)
	{
		UAudioComponent* Component = Weak.Get();
		if (Component && Component->IsRegistered() && Component->IsRenderStateCreated())
		{
			++StillRegistered;
		}
	}
	TestEqual(
		FString::Printf(
			TEXT("after a world-cleanup broadcast, %d pooled UAudioComponent(s) outered to the cleaned world are still registered with render state created — the engine's own predicate (World.cpp:6256) must be false for all of them before ValidateComponentsRegistration runs (World.cpp:6496)"),
			StillRegistered),
		StillRegistered, 0);

	// --- 4. The director still serves a voice afterwards ------------------
	//
	// The fix destroys the ring rather than disabling it; the next play must
	// rebuild a component lazily (StartClipOnVoice, GNAudioDirector.cpp:2211-2224).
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
