// Night with Grandpa - the music-lane volume control.
//
// WHY THIS FILE
// =============
// The audio objective was "every cue at or below -4 dBTP", and the suite went
// green on it while the mix was still wrong: a true-peak ceiling bounds the
// tallest sample and says nothing about loudness. Measured, the cue that opens
// the game played LOUDER than the median dialogue line, and the owner heard it
// before any instrument did (Research/beta1_receipt_2026-10-26.md section 2.1).
//
// The measured fix moved the ratio. This file covers the other half of the
// answer, which is the half a player owns: a control, in dB, on the music lane
// alone. A master-only knob cannot express it - scaling the whole mixer leaves
// the music/dialogue ratio exactly where it was.
//
// Three things can silently render that control useless, and each has a case
// below because each one is invisible on screen:
//
//   A FIRST-ORDER MATH BUG. 10^(dB/10) instead of 10^(dB/20) makes -6 dB read
//   as 0.25 instead of 0.5, i.e. a slider labelled in dB that is wrong by a
//   factor of two in amplitude. Nothing looks broken.
//
//   A CLAMP THAT DISAGREES WITH THE ROW. If the row advertises -24..+6 and the
//   setter clamps to something else, a player can move a slider to a value the
//   class refuses to reproduce, and the row then snaps back on the next redraw.
//
//   THE HDR GATE. Every scalar row used to be an HDR row, so "grey the scalars
//   on an SDR display" was correct by accident. HDR is off for good on this
//   machine (r.AllowHDR is ECVF_ReadOnly, default 0), so an inherited gate ships
//   a volume slider that cannot be moved - on the only build a player has.

#include "Misc/AutomationTest.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GNGameUserSettings.h"
#include "GNMenuSystem.h"

#if WITH_DEV_AUTOMATION_TESTS

// The conversion, against hand-computed values rather than against itself.
//
// -6.0206 dB is exactly half amplitude: 10^(-6.0206/20) = 0.5. -6.0 is close
// enough that the case uses the round number and asserts the round answer,
// because that is what a slider in whole dB will actually write.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioVolumeGainConversion,
	"GrandpaNight.Audio.Volume.MusicGainIsAmplitudeNotPower",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNAudioVolumeGainConversion::RunTest(const FString& Parameters)
{
	UGNGameUserSettings* const Settings = NewObject<UGNGameUserSettings>();
	TestNotNull(TEXT("a settings object was constructed"), Settings);
	if (Settings == nullptr)
	{
		return false;
	}

	// 0 dB is a BYTE-IDENTICAL mix: this is the default, and it is the value the
	// shipped archive plays at until a player moves the row.
	Settings->SetMusicLoudnessDb(0.0f);
	TestEqual(TEXT("0 dB is unity gain, so an untouched row does not touch the mix"),
		Settings->GetMusicLoudnessGain(), 1.0f);

	Settings->SetMusicLoudnessDb(-6.0f);
	TestTrue(TEXT("-6 dB is 0.5012, i.e. HALF amplitude (the /20 convention, not /10)"),
		FMath::IsNearlyEqual(Settings->GetMusicLoudnessGain(), 0.50119f, 0.0005f));

	// The /10 mistake, stated as a number so a future reader does not have to
	// re-derive it: a power-ratio conversion would report 0.2512 here.
	TestFalse(TEXT("-6 dB is nowhere near 0.2512 (which is what a 10^(dB/10) bug reports)"),
		FMath::IsNearlyEqual(Settings->GetMusicLoudnessGain(), 0.25119f, 0.01f));

	Settings->SetMusicLoudnessDb(-24.0f);
	TestTrue(TEXT("the -24 dB floor is 0.0631, quiet but not silence"),
		FMath::IsNearlyEqual(Settings->GetMusicLoudnessGain(), 0.06310f, 0.0005f));

	Settings->SetMusicLoudnessDb(6.0f);
	TestTrue(TEXT("the +6 dB ceiling is 1.9953, just under double amplitude"),
		FMath::IsNearlyEqual(Settings->GetMusicLoudnessGain(), 1.99526f, 0.0005f));

	Settings->SetMusicLoudnessDb(0.0f);
	return true;
}

// The clamp is the row's advertisement, or the row lies.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioVolumeClamp,
	"GrandpaNight.Audio.Volume.MusicTrimClampsToTheAdvertisedRange",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNAudioVolumeClamp::RunTest(const FString& Parameters)
{
	UGNGameUserSettings* const Settings = NewObject<UGNGameUserSettings>();
	TestNotNull(TEXT("a settings object was constructed"), Settings);
	if (Settings == nullptr)
	{
		return false;
	}

	Settings->SetMusicLoudnessDb(-1000.0f);
	TestEqual(TEXT("a corrupted config cannot drive the lane below its floor"),
		Settings->GetMusicLoudnessDb(), UGNGameUserSettings::GetMinMusicLoudnessDb());

	Settings->SetMusicLoudnessDb(1000.0f);
	TestEqual(TEXT("nor above its ceiling, where the -4 dBTP mastering headroom stops meaning anything"),
		Settings->GetMusicLoudnessDb(), UGNGameUserSettings::GetMaxMusicLoudnessDb());

	Settings->SetMusicLoudnessDb(-6.0f);
	TestEqual(TEXT("an in-range value is stored verbatim"),
		Settings->GetMusicLoudnessDb(), -6.0f);

	// The default a fresh install gets. Stated as a case because "the row is at
	// 0 and the mix is as mastered" is a promise, not an implementation detail.
	UGNGameUserSettings* const Fresh = NewObject<UGNGameUserSettings>();
	TestEqual(TEXT("the default is 0 dB, i.e. the mix exactly as REAPER rendered it"),
		Fresh->GetMusicLoudnessDb(), 0.0f);

	Settings->SetMusicLoudnessDb(0.0f);
	return true;
}

// The gate, which is the one class of failure a rendered PNG cannot show: a
// greyed row still draws, still has a name, and still sits in the list.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioVolumeNotHDRGated,
	"GrandpaNight.Audio.Volume.VolumeRowsAreNotHDROnly",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNAudioVolumeNotHDRGated::RunTest(const FString& Parameters)
{
	// The three HDR rows keep the gate they need: on an SDR path they are stored
	// but not emitted, and a live slider there moves a number the frame does not
	// read.
	TestTrue(TEXT("HDR paper white is HDR-only, so it is correctly greyed on SDR"),
		UGNMenuSystem::IsHDROnlyScalar(EGNScalarKind::HDRPaperWhiteNits));
	TestTrue(TEXT("HDR peak brightness is HDR-only"),
		UGNMenuSystem::IsHDROnlyScalar(EGNScalarKind::HDRPeakNits));
	TestTrue(TEXT("the HDR UI level is HDR-only"),
		UGNMenuSystem::IsHDROnlyScalar(EGNScalarKind::HDRUILevel));

	// The volume rows are NOT, and this is the assertion that would have caught
	// the defect: with the pre-existing "gate every scalar" shape, both of these
	// would be grey for every player of this build.
	TestFalse(TEXT("the music volume is usable on an SDR display - which is every player's display"),
		UGNMenuSystem::IsHDROnlyScalar(EGNScalarKind::MusicVolume));
	TestFalse(TEXT("the master volume is usable on an SDR display"),
		UGNMenuSystem::IsHDROnlyScalar(EGNScalarKind::MasterVolume));
	return true;
}

// The rows exist, in the reading order the settings page renders, and they are
// APPENDED rather than inserted - the enum's own rule, because these ordinals
// are written into configs already on player disks.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNAudioVolumeRowsExist,
	"GrandpaNight.Audio.Volume.VolumeRowsAreOnTheSettingsPage",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNAudioVolumeRowsExist::RunTest(const FString& Parameters)
{
	// UGNMenuSystem is a UGameInstanceSubsystem, so `NewObject<UGNMenuSystem>()`
	// is not a menu: it trips the ClassWithin ensure at UObjectGlobals.cpp:3321
	// ("created in invalid Outer") and the test fails inside the engine rather
	// than on an assertion. This is the fixture GNMenuWidgetTests.cpp:152-199
	// already uses for the same reason, copied rather than reinvented: a
	// standalone game instance builds the world, the world context and the local
	// player slot the subsystem hangs off.
	//
	// ⚠ That is not a formality — it is the finding this test cost one red run
	// to learn. A subsystem cannot be poked into existence; the only honest way
	// to assert "the row is on the settings page" is to ask a real one.
	if (GEngine == nullptr)
	{
		AddError(TEXT("GEngine is null: these tests need EditorContext, not a bare commandlet."));
		return false;
	}

	UGameInstance* const GameInstance = NewObject<UGameInstance>(GEngine,
		UGameInstance::StaticClass(), NAME_None, RF_Transient);
	if (!TestNotNull(TEXT("a standalone game instance"), GameInstance))
	{
		return false;
	}
	GameInstance->InitializeStandalone(TEXT("GNAudioVolumeTestWorld"));
	UWorld* const World = GameInstance->GetWorld();
	UGNMenuSystem* const Menu = GameInstance->GetSubsystem<UGNMenuSystem>();

	const bool bRowsOk = [&]() -> bool
	{
		if (!TestNotNull(TEXT("InitializeStandalone produced a world"), World)
			|| !TestNotNull(TEXT("the menu subsystem exists on that world"), Menu))
		{
			return false;
		}

		const TArray<EGNScalarKind> Rows = Menu->GetScalarSettingRows();

		// The three HDR rows come first, unchanged, so a config written by an
		// earlier build still lands on the same ordinals.
		if (!TestEqual(TEXT("the three HDR scalar rows are still there, plus the two volume rows"),
			Rows.Num(), 5))
		{
			return false;
		}
		TestEqual(TEXT("row 0 is still HDR paper white"), Rows[0], EGNScalarKind::HDRPaperWhiteNits);
		TestEqual(TEXT("row 1 is still HDR peak brightness"), Rows[1], EGNScalarKind::HDRPeakNits);
		TestEqual(TEXT("row 2 is still the HDR UI level"), Rows[2], EGNScalarKind::HDRUILevel);

		// And the two new ones are on the END, which is the whole reason the
		// enum's ordinal rule exists.
		TestEqual(TEXT("the music row is appended after the HDR rows"), Rows[3], EGNScalarKind::MusicVolume);
		TestEqual(TEXT("the master row is appended last"), Rows[4], EGNScalarKind::MasterVolume);

		// Ordinals, not just order: these are what a saved config stores.
		TestEqual(TEXT("MusicVolume's ordinal is 3 so nothing already on disk shifts"),
			static_cast<int32>(EGNScalarKind::MusicVolume), 3);
		TestEqual(TEXT("MasterVolume's ordinal is 4"),
			static_cast<int32>(EGNScalarKind::MasterVolume), 4);

		// And the row describes itself consistently with the settings class,
		// which is the property that makes the slider honest: a row that
		// advertised a different range than its own setter enforces would snap
		// back on the next redraw.
		const FGNScalarSetting Music = Menu->DescribeScalar(EGNScalarKind::MusicVolume);
		TestEqual(TEXT("the music row's low bound is the settings class's own"),
			Music.MinValue, UGNGameUserSettings::GetMinMusicLoudnessDb());
		TestEqual(TEXT("the music row's high bound is the settings class's own"),
			Music.MaxValue, UGNGameUserSettings::GetMaxMusicLoudnessDb());
		TestTrue(TEXT("the music row's reported value sits inside its own range"),
			Music.Value >= Music.MinValue && Music.Value <= Music.MaxValue);
		return true;
	}();

	// The teardown is not optional: a subsystem that outlives its world is a
	// crash in a commandlet.
	GameInstance->Shutdown();
	if (World != nullptr)
	{
		GEngine->DestroyWorldContext(World);
		World->DestroyWorld(false);
	}

	return bRowsOk;
}

#endif // WITH_DEV_AUTOMATION_TESTS
