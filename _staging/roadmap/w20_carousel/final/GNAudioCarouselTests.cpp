// Night with Grandpa — carousel audio automation tests (w20).
//
// WHAT THIS FILE IS
// Four tests for the three carousel cues w20 registers — Carousel_SpinUp,
// Carousel_Running, Carousel_Stop — and for the two halves of the contract that
// make them audible in the park:
//   1. the ROSTER says they exist, and says which one loops;
//   2. the PLAY MAP names them on the right beats;
//   3. the PLAY PATH places the source AT THE CAROUSEL (GDD.md:170 «точечный
//      3D»), not at the listener, with the falloff the director publishes.
//
// Every assertion is written so it FAILS if the feature it describes is
// deleted. Each test carries its named sabotage recipe in the comment above it
// — the exact one-line revert that must turn that test red, and which was NOT
// executed by this lane (no build in an apply-ready patch lane; the merged
// build lane runs them).
//
// WHY NO RequiresUser AND NO NonNullRHI
// Nothing here renders and nothing here needs a human: the tests that need a
// world BUILD one with UGameInstance::InitializeStandalone, exactly as
// GNAudioDirectorTests.cpp documents at its own FGNTestWorld. UAudioComponent::Play is fire-and-forget, and every assertion below reads back a field — a
// registry flag, a table cell, a component transform, an attenuation struct —
// never a sample of output.
//
// WHY A PRIVATE COPY OF FGNTestWorld AND CollectComponentsInWorld
// They live in GNAudioTestPrivate inside GNAudioDirectorTests.cpp, which is a
// separate translation unit; a second test file cannot name them. Copying the
// two small helpers keeps this file self-contained rather than exporting test
// scaffolding from a test file. The duplication is deliberate and local.
//
// THE POSITIVE DIRECTION OF IsCarouselCuePlaying IS NOT ASSERTED HERE.
// It reads UAudioComponent::IsPlaying(), which reports a live instance; in an
// unattended run with no audio device that can be false even though the
// director did everything right, and a test that depends on the machine's audio
// device would be flaky for a reason unrelated to the product. The NEGATIVE
// direction after StopCarouselCue IS asserted, because it is device-independent
// (the call clears the clip id, so the read cannot be true).

#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNAudioDirector.h"
#include "GNAudioPlayMap.h"
#include "GNGameTypes.h"
#include "Sound/SoundAttenuation.h"
#include "UObject/UObjectIterator.h"

namespace GNCarouselTestPrivate
{
	// EditorContext | ClientContext so the suite runs both from the editor's
	// Session Frontend and from a cooked -game client; ProductFilter alone as
	// the single filter, which is what AutomationTest.h's static_assert wants.
	// No feature flags — see GNAudioDirectorTests.cpp's header for the full
	// derivation of this set.
	inline constexpr EAutomationTestFlags GFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::ClientContext
		| EAutomationTestFlags::ProductFilter;

	inline const TCHAR* const GSpinUpId = TEXT("Carousel_SpinUp");
	inline const TCHAR* const GRunningId = TEXT("Carousel_Running");
	inline const TCHAR* const GStopId = TEXT("Carousel_Stop");

	/**
	 * The standalone world the director's subsystem lives on. Same construction
	 * and the same load-bearing teardown order as GNAudioDirectorTests.cpp's
	 * FGNTestWorld: Shutdown() while the world is whole (it deinitializes the
	 * subsystem, which is what destroys the pooled components), then
	 * DestroyWorldContext (removes the GEngine WorldList entry), then
	 * DestroyWorld.
	 */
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

			GameInstance->InitializeStandalone(TEXT("GNAudioCarouselTestWorld"));
			World = GameInstance->GetWorld();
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

	/** Every UAudioComponent registered in one world, and no component from the
	 *  editor world or an earlier test's world. */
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
}

// =========================================================================
// 1. The roster: three ids, one of them looped
// =========================================================================
//
// SABOTAGE RECIPES (named, not executed by this lane):
//   S1  In GClipTable, change the Carousel_Running row's bLooped from true to
//       false. RosterRegistersTheThreeCues must go red on exactly its
//       "Carousel_Running is the one looped carousel cue" line.
//   S2  Delete the Carousel_Stop row from GClipTable. The same test must go red
//       on "the registry knows 'Carousel_Stop'" (and the 52-clip inventory test
//       in GNAudioDirectorTests.cpp must go red too, from the other side —
//       a row removed without its mirror entry).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioCarouselRosterTest,
	"GrandpaNight.Audio.Carousel.RosterRegistersTheThreeCues",
	GNCarouselTestPrivate::GFlags)

bool FGNAudioCarouselRosterTest::RunTest(const FString& Parameters)
{
	using namespace GNCarouselTestPrivate;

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

	const TCHAR* const Ids[] = { GSpinUpId, GRunningId, GStopId };
	for (const TCHAR* Id : Ids)
	{
		TestTrue(FString::Printf(
			TEXT("the registry knows '%s' — GClipTable carries it, so the importer's read_clip_table()"),
			Id),
			Director->IsClipRegistered(FName(Id)));
	}

	// Negative control: a read that answers true for everything would make the
	// three assertions above vacuous.
	TestFalse(TEXT("control: an id that is not in GClipTable reads as unregistered, so IsClipRegistered is not constant-true"),
		Director->IsClipRegistered(FName(TEXT("Carousel_NotACue"))));

	// The loop flags are the whole reason Carousel_Running cannot share the
	// one-shot path: the night loop is re-queued by Tick, and the other two
	// must END on their own.
	TestFalse(TEXT("Carousel_SpinUp is a one-shot — it must end, so the loop pump must not re-queue it"),
		Director->IsClipLooped(FName(GSpinUpId)));
	TestTrue(TEXT("Carousel_Running is the one looped carousel cue — PumpVoiceLoop keys off exactly this flag"),
		Director->IsClipLooped(FName(GRunningId)));
	TestFalse(TEXT("Carousel_Stop is a one-shot — a looped stop cue would never stop"),
		Director->IsClipLooped(FName(GStopId)));

	return true;
}

// =========================================================================
// 2. The one-shot lookup no longer refuses them
// =========================================================================
//
// This is the assertion the patch's whole premise rests on: before w20 the
// three ids did not exist, and the point of registering them is that the
// EXISTING dry bus accepts them without a code path of its own. PlayOneShot
// refuses unknown ids and non-Generated lanes BEFORE it touches a voice, so a
// forgot-to-register row would be caught here even if the roster test were
// deleted.
//
// SABOTAGE RECIPES:
//   S1  Change a carousel row's lane from EGNClipLane::Generated to
//       EGNClipLane::Music. This test must go red on
//       "PlayOneShot accepts 'Carousel_SpinUp'".
//   S2  Delete a carousel row. This test must go red on the same line for the
//       deleted id, with the unknown-id refusal logged.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioCarouselOneShotLookupTest,
	"GrandpaNight.Audio.Carousel.OneShotLookupAcceptsThem",
	GNCarouselTestPrivate::GFlags)

bool FGNAudioCarouselOneShotLookupTest::RunTest(const FString& Parameters)
{
	using namespace GNCarouselTestPrivate;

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

	const TCHAR* const Ids[] = { GSpinUpId, GRunningId, GStopId };
	for (const TCHAR* Id : Ids)
	{
		TestTrue(FString::Printf(TEXT("PlayOneShot accepts '%s' — a Generated-lane row reaches the dry bus"), Id),
			Director->PlayOneShot(FName(Id)));
	}

	// The two refusals the same entry point must keep. If either went green the
	// loop above would prove nothing about lane checking.
	TestFalse(TEXT("control: PlayOneShot still refuses an unknown id"),
		Director->PlayOneShot(FName(TEXT("Carousel_99"))));
	TestFalse(TEXT("control: PlayOneShot still refuses a voice id — the voice lane belongs to UGNVoiceSubsystem"),
		Director->PlayOneShot(FName(TEXT("../Voice/ignat_01_en"))));

	return true;
}

// =========================================================================
// 3. The play map names the cues on the right beats
// =========================================================================
//
// The table is the single place a design beat is enumerated; the row that used
// to carry SfxClip=NAME_None is the one this patch fills. GetBeatSfxClip is the
// read seam (mirrors GetBeatVoiceId), so the mapping is testable without a
// world and without playing anything.
//
// Every returned id is ALSO checked against the director's registry: the play
// map must not name a clip the mixer cannot play. That cross-check is the one
// that catches a row edited in this file but never added to GClipTable.
//
// SABOTAGE RECIPES:
//   S1  Set the CarouselTurnsByItself row's SfxClip back to NAME_None. This
//       test must go red on that beat's line.
//   S2  Swap Carousel_SpinUp and Carousel_Stop between the CutsceneIntro and
//       CutsceneFinale rows. This test must go red on both cutscene lines.
//   S3  Point a carousel row at "Carousel_DoesNotExist". This test must go red
//       on the "... is a registered id" cross-check even though the id
//       comparison above it stays green.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioCarouselPlayMapTest,
	"GrandpaNight.Audio.Carousel.PlayMapResolvesTheThreeBeats",
	GNCarouselTestPrivate::GFlags)

bool FGNAudioCarouselPlayMapTest::RunTest(const FString& Parameters)
{
	using namespace GNCarouselTestPrivate;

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

	struct FBeatExpectation
	{
		EGNBeatCue Beat;
		const TCHAR* BeatName;
		const TCHAR* Id;
	};

	// CS_INTRO's «карусель крутится сама» (GDD.md:225) spins it up; the
	// opening scare (GDD.md:69, :225) is the night loop; CS_FINALE (GDD.md:227)
	// stops it. The cutscene rows have no shipping caller today — they are the
	// Sequencer-less fallback path — but the table must still name the cue.
	const FBeatExpectation Expectations[] =
	{
		{ EGNBeatCue::CarouselTurnsByItself, TEXT("CarouselTurnsByItself"), GRunningId },
		{ EGNBeatCue::CutsceneIntro,         TEXT("CutsceneIntro"),         GSpinUpId },
		{ EGNBeatCue::CutsceneFinale,        TEXT("CutsceneFinale"),        GStopId },
	};

	for (const FBeatExpectation& Expectation : Expectations)
	{
		const FName Resolved = UGNAudioPlayMap::GetBeatSfxClip(Expectation.Beat);
		TestEqual(FString::Printf(TEXT("beat %s resolves SfxClip to '%s' (got '%s')"),
				Expectation.BeatName, Expectation.Id, *Resolved.ToString()),
			Resolved, FName(Expectation.Id));
		TestTrue(FString::Printf(TEXT("beat %s names a REGISTERED id ('%s') — the play map must not point at a clip the mixer cannot load"),
				Expectation.BeatName, *Resolved.ToString()),
			Director->IsClipRegistered(Resolved));
	}

	// Negative controls: a seam that returned a carousel id for every beat
	// would make the loop above pass while describing nothing.
	TestEqual(TEXT("control: ParkOpening names no SFX clip"),
		UGNAudioPlayMap::GetBeatSfxClip(EGNBeatCue::ParkOpening), FName(NAME_None));
	TestEqual(TEXT("control: GrandpaChecksCarousel names no SFX clip"),
		UGNAudioPlayMap::GetBeatSfxClip(EGNBeatCue::GrandpaChecksCarousel), FName(NAME_None));

	// Non-regression: the row edit must not have disturbed the voice lane.
	// CarouselTurnsByItself keeps its Ignat06 line; the two cutscene rows keep
	// their player voice at None (the music sting and the cue are the payload).
	TestEqual(TEXT("CarouselTurnsByItself still carries its Ignat06 voice line"),
		UGNAudioPlayMap::GetBeatVoiceId(EGNBeatCue::CarouselTurnsByItself),
		EGNVoiceLineId::Ignat06);
	TestEqual(TEXT("CutsceneIntro still carries no voice line of its own"),
		UGNAudioPlayMap::GetBeatVoiceId(EGNBeatCue::CutsceneIntro),
		EGNVoiceLineId::None);
	TestEqual(TEXT("CutsceneFinale still carries no voice line of its own"),
		UGNAudioPlayMap::GetBeatVoiceId(EGNBeatCue::CutsceneFinale),
		EGNVoiceLineId::None);

	return true;
}

// =========================================================================
// 4. The positional path puts the source at the carousel
// =========================================================================
//
// GDD.md:170 asks for «точечный 3D» — the carousel is a point in the park, and
// the cue must come FROM it. This test measures the three things that make
// that true and that a 2D implementation would fail: the component's world
// location, bAllowSpatialization, and the attenuation struct the mixer reads
// (sphere radius = CarouselFalloffCm). The second play then proves the voice is
// REUSED rather than accumulated, which is the concurrency guarantee stated at
// the declaration.
//
// The component is isolated by a WORLD DIFF rather than by a hardcoded index,
// the same instrument GNAudioDirectorTests.cpp uses for PlayEndoOneShot: the
// carousel voice is created lazily on first play, so exactly one new component
// can appear, and more than one means the diff is not isolating this play.
//
// SABOTAGE RECIPES:
//   S1  In PlayCarouselCue, pass /*bDry2D*/ true to StartClipOnVoice. This test
//       must go red on "the placed component allows spatialisation" and on
//       bSpatialize.
//   S2  Replace CarouselFalloffCm with 0.0f at the StartClipOnVoice call. This
//       test must go red on the sphere-radius line (the dry block writes
//       AttenuationShapeExtents = ZeroVector).
//   S3  Pass FVector::ZeroVector instead of WorldLocation to StartClipOnVoice.
//       This test must go red on the component-location line.
//   S4  Implement the play as Director->PlayOneShot(ClipId) instead of
//       StartClipOnVoice(CarouselVoice, ...). This test must go red on the
//       location and spatialisation lines together — which is the evidence
//       that a 2D-only shortcut cannot pass.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioCarouselPositionalTest,
	"GrandpaNight.Audio.Carousel.PositionalCuePlacesTheSource",
	GNCarouselTestPrivate::GFlags)

bool FGNAudioCarouselPositionalTest::RunTest(const FString& Parameters)
{
	using namespace GNCarouselTestPrivate;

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

	// Somewhere in the park plaza, not the origin: the park's carousel is the
	// prop the anchor tag resolves to, and the origin is the player's fallback
	// spawn — so a zero-vs-zero comparison could pass by coincidence.
	const FVector RequestedLocation(1200.0, -800.0, 150.0);

	const TArray<UAudioComponent*> Before = CollectComponentsInWorld(TestWorld.World);

	if (!TestTrue(TEXT("PlayCarouselCue starts Carousel_SpinUp"),
		Director->PlayCarouselCue(FName(GSpinUpId), RequestedLocation)))
	{
		return false;
	}

	UAudioComponent* Placed = nullptr;
	for (UAudioComponent* Candidate : CollectComponentsInWorld(TestWorld.World))
	{
		if (Before.Contains(Candidate))
		{
			continue;
		}
		if (Placed != nullptr)
		{
			AddError(FString::Printf(
				TEXT("expected exactly ONE new UAudioComponent from one PlayCarouselCue and found a second. ")
				TEXT("The carousel voice is created lazily on first play and re-used afterwards, so more than ")
				TEXT("one means the world diff is not isolating this play and every read-back below is ambiguous.")));
			return false;
		}
		Placed = Candidate;
	}

	if (!TestNotNull(TEXT("the play created exactly one new UAudioComponent in the test world"), Placed))
	{
		return false;
	}

	// --- the SOURCE is where the carousel is -------------------------------
	// Read the component, not the call argument: this is the transform the
	// mixer will use, and it is the one line a listener-relative (2D)
	// implementation cannot satisfy.
	const FVector PlacedLocation = Placed->GetComponentLocation();
	AddInfo(FString::Printf(TEXT("requested %s, component reports %s"),
		*RequestedLocation.ToString(), *PlacedLocation.ToString()));
	TestTrue(FString::Printf(
			TEXT("the source sits at the requested point — requested %s, got %s"),
			*RequestedLocation.ToString(), *PlacedLocation.ToString()),
		PlacedLocation.Equals(RequestedLocation, 1.0));

	// --- the source is SPATIALISED ------------------------------------------
	// The engine discards the attenuation struct when bAllowSpatialization is
	// false (AudioComponent.cpp: AttenuationSettingsToApply = bAllowSpatialization
	// ? GetAttenuationSettingsToApply() : nullptr), so this flag is the
	// difference between a point source and a sound glued to the listener.
	TestTrue(TEXT("the placed component allows spatialisation — this is the flag AudioComponent hands the struct to the mixer on"),
		Placed->bAllowSpatialization);

	const FSoundAttenuationSettings* const Applied = Placed->GetAttenuationSettingsToApply();
	if (!TestNotNull(TEXT("GetAttenuationSettingsToApply returns the director's override, so AdjustAttenuation ran"),
		Applied))
	{
		return false;
	}

	TestTrue(TEXT("the applied attenuation spatialises — the neutral dry block sets this false"),
		Applied->bSpatialize);

	// For a Sphere only X is read (FBaseAttenuationSettings on
	// AttenuationShapeExtents: "Sphere - X is Sphere Radius. Y and Z are
	// unused"), so X is the whole radius. FVector is double under LWC; the cast
	// mirrors the engine's own UE_REAL_TO_FLOAT.
	const float ShapeExtentCm = static_cast<float>(Applied->AttenuationShapeExtents.X);
	AddInfo(FString::Printf(TEXT("director's public CarouselFalloffCm=%.1f; struct read back off the component: shape extent X=%.1f cm, FalloffDistance=%.1f cm"),
		Director->CarouselFalloffCm, ShapeExtentCm, Applied->FalloffDistance));
	TestEqual(FString::Printf(
			TEXT("the sphere radius is CarouselFalloffCm (%.1f cm) — the value the declaration publishes; it read %.1f"),
			Director->CarouselFalloffCm, ShapeExtentCm),
		ShapeExtentCm, Director->CarouselFalloffCm);
	TestEqual(FString::Printf(
			TEXT("FalloffDistance is the same radius (%.1f cm); it read %.1f"),
			Director->CarouselFalloffCm, Applied->FalloffDistance),
		static_cast<float>(Applied->FalloffDistance), Director->CarouselFalloffCm);

	// --- concurrency is ONE: a second cue re-uses the voice -----------------
	const int32 ComponentsAfterFirstPlay = CollectComponentsInWorld(TestWorld.World).Num();
	TestTrue(TEXT("a second cue (the night loop) starts on the same voice"),
		Director->PlayCarouselCue(FName(GRunningId), RequestedLocation));
	TestEqual(TEXT("the second cue did NOT allocate another component — concurrency is one, replace-on-play"),
		CollectComponentsInWorld(TestWorld.World).Num(), ComponentsAfterFirstPlay);

	// --- Stop clears the state, device-independently ------------------------
	Director->StopCarouselCue(0.0f);
	TestFalse(TEXT("after StopCarouselCue the voice claims no cue — the read cannot be true once the clip id is cleared"),
		Director->IsCarouselCuePlaying());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
