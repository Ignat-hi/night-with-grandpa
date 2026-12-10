// Night with Grandpa — the spatial downmix stage's honesty tests (w19 audio-spatial lane).
//
// WHY THIS FILE EXISTS
// ====================
// The audio-chain audit (2026-12-07) found two defects in GNSpatialDownmix and one
// coverage hole that let both survive:
//
//   D2 — the custom DSP stage is unreachable on EVERY device, because the engine
//        slaves the submix width to the endpoint width (FMixerSubmix::NumChannels =
//        MixerDevice->GetNumDeviceChannels(), AudioMixerSubmix.cpp:473/:487/
//        :1347-1350; the block is filled from that same value at :1589-1590 and
//        :1938). The kernel therefore always takes the bypass copy. The project's
//        binaural layer is Resonance Audio (Config/DefaultEngine.ini:24, plugin
//        HRTF default ResonanceAudioSpatializationSourceSettings.cpp:22, live
//        spatializer _staging/w93_lure_run1.log:1564).
//
//   D3 — AttachToMasterSubmix returned true whenever a world existed, while the
//        engine's AddMasterSubmixEffect / AddSubmixEffect silently no-op when no
//        mixer device exists (AudioMixerBlueprintLibrary.cpp:125-145 / :174-205).
//        Every PIE log on disk shows the false "attached" beside `device=2
//        (fallback)`.
//
//   Coverage — a grep of Tests/ for GNSpatialDownmix/IsBypass/Downmix returned
//        NOTHING before this file. Not one assertion described the stage.
//
// WHAT IS EXECUTED AND WHAT IS CITED
// ==================================
// The engine half of D2 (submix width == device width) is CITED — a headless test
// cannot instantiate the mixer. What is executed here is the module's half: the
// predicate resolves to bypass on every block the engine's contract permits, the
// KERNEL ITSELF is driven on real audio buffers (a bit-exact copy at the engine's
// width, and the documented fold at a genuinely narrower device), and the fold
// computes correctly at the widths where it is defined. The module's state string
// and the attach verdict rule are executed outright.
//
// D3's engine calls are not runnable headlessly either, so its decision rule was
// extracted into UGNSpatialDownmixLibrary::ResolveAttachOutcome — a pure function
// this file drives over its entire truth table. The rule in the product and the
// rule under test are the same function, by construction.
//
// Every test carries its one-line sabotage recipe in the comment above it. The
// recipes were NOT executed by this lane (source lane: no build, no editor); the
// merged build+suite lane runs them.

#include "Misc/AutomationTest.h"

#include "GNSpatialDownmix.h"

#if WITH_DEV_AUTOMATION_TESTS

// The flags the module's newest audio tests use. EditorContext is what the gate
// suite runs (`UnrealEditor-Cmd -ExecCmds="Automation RunTests ..."`).
static constexpr EAutomationTestFlags GNSpatialTestFlags =
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

// ---------------------------------------------------------------------------
// D2 — the stage is dormant under the engine's width contract.
// ---------------------------------------------------------------------------

// EXECUTED: for every width 1..8, a block whose submix width equals its device
// width (the only shape the engine produces) bypasses in every mode, and the
// status names the reason.
//
// Sabotage: change GetStageStatus's equality arm to fall through to Active (or
// change `DeviceChannels == SubmixChannels` to `<`) — the InertEngineWidth count
// below becomes non-zero and this test goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestEngineWidthContract,
	"GrandpaNight.SpatialDownmix.EngineWidthContractLeavesTheStageDormant",
	GNSpatialTestFlags)

bool FGNSpatialTestEngineWidthContract::RunTest(const FString& Parameters)
{
	const EGNOutputMode Modes[] =
	{
		EGNOutputMode::Auto,
		EGNOutputMode::BypassPassthrough,
		EGNOutputMode::HeadphonesBinaural,
		EGNOutputMode::StereoSpeakers,
		EGNOutputMode::Surround51,
		EGNOutputMode::Surround71
	};

	int32 BypassFailures = 0;
	int32 StatusFailures = 0;
	int32 Combinations = 0;

	for (int32 Width = 1; Width <= FGNDownmixMatrix::MaxChannels; ++Width)
	{
		for (const EGNOutputMode Mode : Modes)
		{
			++Combinations;

			if (!FGNDownmixMatrix::IsBypass(Mode, Width, Width))
			{
				++BypassFailures;
			}

			const EGNStageStatus Expected =
				(Mode == EGNOutputMode::BypassPassthrough)
					? EGNStageStatus::InertForcedBypass
					: EGNStageStatus::InertEngineWidth;

			if (FGNDownmixMatrix::GetStageStatus(Mode, Width, Width) != Expected)
			{
				++StatusFailures;
			}
		}
	}

	TestEqual(TEXT("the grid covers every mode x every width"), Combinations, 48);
	TestEqual(TEXT("a block with SubmixChannels == DeviceChannels always bypasses "
		"(AudioMixerSubmix.cpp:473/:487/:1347-1350, :1589-1590 -> the DSP never runs)"),
		BypassFailures, 0);
	TestEqual(TEXT("the status names WHY: inert(engine-width), or inert(forced-bypass) for the forced mode"),
		StatusFailures, 0);

	return true;
}

// EXECUTED: the fold engages exactly where it is defined — device strictly
// narrower than the submix. This is the dormant capability, kept alive and
// proven, not dead code.
//
// Sabotage: make GetStageStatus return InertEngineWidth unconditionally — the
// Active count below becomes non-zero and this test goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestNarrowerDeviceActivates,
	"GrandpaNight.SpatialDownmix.FoldEngagesOnlyWhenTheDeviceIsNarrower",
	GNSpatialTestFlags)

bool FGNSpatialTestNarrowerDeviceActivates::RunTest(const FString& Parameters)
{
	const EGNOutputMode Modes[] =
	{
		EGNOutputMode::HeadphonesBinaural,
		EGNOutputMode::StereoSpeakers,
		EGNOutputMode::Surround51,
		EGNOutputMode::Surround71
	};

	int32 BypassFailures = 0;
	int32 ActiveFailures = 0;
	int32 Combinations = 0;

	for (const EGNOutputMode Mode : Modes)
	{
		for (int32 Submix = 2; Submix <= FGNDownmixMatrix::MaxChannels; ++Submix)
		{
			for (int32 Device = 1; Device < Submix; ++Device)
			{
				++Combinations;
				if (FGNDownmixMatrix::IsBypass(Mode, Submix, Device))
				{
					++BypassFailures;
				}
				if (FGNDownmixMatrix::GetStageStatus(Mode, Submix, Device) != EGNStageStatus::Active)
				{
					++ActiveFailures;
				}
			}
		}
	}

	TestEqual(TEXT("the grid covers every non-forced mode x every narrower device"),
		Combinations, 4 * 28);
	TestEqual(TEXT("a narrower device does NOT bypass"), BypassFailures, 0);
	TestEqual(TEXT("a narrower device reports stage=active"), ActiveFailures, 0);

	return true;
}

// EXECUTED: a device wider than the submix takes the bit-exact copy by design.
//
// Sabotage: delete the InertDeviceWider arm from GetStageStatus (return
// InertEngineWidth instead) — this test goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestWiderDeviceCopies,
	"GrandpaNight.SpatialDownmix.WideDeviceGetsABitExactCopy",
	GNSpatialTestFlags)

bool FGNSpatialTestWiderDeviceCopies::RunTest(const FString& Parameters)
{
	int32 Failures = 0;
	int32 Combinations = 0;

	for (int32 Submix = 1; Submix < FGNDownmixMatrix::MaxChannels; ++Submix)
	{
		for (int32 Device = Submix + 1; Device <= FGNDownmixMatrix::MaxChannels; ++Device)
		{
			++Combinations;
			const EGNStageStatus Status =
				FGNDownmixMatrix::GetStageStatus(EGNOutputMode::StereoSpeakers, Submix, Device);
			if (Status != EGNStageStatus::InertDeviceWider
				|| !FGNDownmixMatrix::IsBypass(EGNOutputMode::StereoSpeakers, Submix, Device))
			{
				++Failures;
			}
		}
	}

	TestEqual(TEXT("the grid covers every submix/device pair where device > submix"), Combinations, 28);
	TestEqual(TEXT("every wider device bypasses and is named inert(device-wider)"), Failures, 0);

	return true;
}

// EXECUTED: BypassPassthrough is a forced copy at every width pair, including a
// narrower device.
//
// Sabotage: return Active from GetStageStatus before the BypassPassthrough check
// — this test goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestForcedBypass,
	"GrandpaNight.SpatialDownmix.ForcedBypassIsHonestAtEveryWidth",
	GNSpatialTestFlags)

bool FGNSpatialTestForcedBypass::RunTest(const FString& Parameters)
{
	int32 Failures = 0;
	int32 Combinations = 0;

	for (int32 Submix = 1; Submix <= FGNDownmixMatrix::MaxChannels; ++Submix)
	{
		for (int32 Device = 1; Device <= FGNDownmixMatrix::MaxChannels; ++Device)
		{
			++Combinations;
			if (!FGNDownmixMatrix::IsBypass(EGNOutputMode::BypassPassthrough, Submix, Device)
				|| FGNDownmixMatrix::GetStageStatus(EGNOutputMode::BypassPassthrough, Submix, Device)
					!= EGNStageStatus::InertForcedBypass)
			{
				++Failures;
			}
		}
	}

	TestEqual(TEXT("the grid covers every width pair"), Combinations, 64);
	TestEqual(TEXT("the forced mode never processes, whatever the widths are"), Failures, 0);

	return true;
}

// EXECUTED: IsBypass and GetStageStatus are one rule in two spellings, over every
// mode and every width pair. This is the guard against the diagnostic and the
// kernel's decision drifting apart.
//
// Sabotage: make IsBypass return `DeviceChannels >= SubmixChannels` on its own
// again while GetStageStatus changes — the disagreement count becomes non-zero.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestStatusMatchesBypass,
	"GrandpaNight.SpatialDownmix.StatusAndBypassAgreeOnEveryWidth",
	GNSpatialTestFlags)

bool FGNSpatialTestStatusMatchesBypass::RunTest(const FString& Parameters)
{
	const EGNOutputMode Modes[] =
	{
		EGNOutputMode::Auto,
		EGNOutputMode::BypassPassthrough,
		EGNOutputMode::HeadphonesBinaural,
		EGNOutputMode::StereoSpeakers,
		EGNOutputMode::Surround51,
		EGNOutputMode::Surround71
	};

	int32 Disagreements = 0;

	for (const EGNOutputMode Mode : Modes)
	{
		for (int32 Submix = 1; Submix <= FGNDownmixMatrix::MaxChannels; ++Submix)
		{
			for (int32 Device = 1; Device <= FGNDownmixMatrix::MaxChannels; ++Device)
			{
				const bool bBypass = FGNDownmixMatrix::IsBypass(Mode, Submix, Device);
				const bool bActive =
					FGNDownmixMatrix::GetStageStatus(Mode, Submix, Device) == EGNStageStatus::Active;
				if (bBypass == bActive)
				{
					++Disagreements;
				}
			}
		}
	}

	TestEqual(TEXT("IsBypass(...) == (GetStageStatus(...) != Active) over the whole grid"),
		Disagreements, 0);

	return true;
}

// EXECUTED: the Auto resolution rule and the nominal mode widths, which every
// fold target is derived from.
//
// Sabotage: change GetModeOutputWidth(Surround51) from 6 to 8 — this test goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestModeResolution,
	"GrandpaNight.SpatialDownmix.ModeWidthsAndAutoResolution",
	GNSpatialTestFlags)

bool FGNSpatialTestModeResolution::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("stereo folds to 2"), FGNDownmixMatrix::GetModeOutputWidth(EGNOutputMode::StereoSpeakers), 2);
	TestEqual(TEXT("headphones folds to 2"), FGNDownmixMatrix::GetModeOutputWidth(EGNOutputMode::HeadphonesBinaural), 2);
	TestEqual(TEXT("5.1 folds to 6"), FGNDownmixMatrix::GetModeOutputWidth(EGNOutputMode::Surround51), 6);
	TestEqual(TEXT("7.1 is the 8-slot identity"), FGNDownmixMatrix::GetModeOutputWidth(EGNOutputMode::Surround71), 8);

	for (int32 Device = 1; Device <= 5; ++Device)
	{
		TestEqual(TEXT("Auto on a 2..5-channel endpoint resolves to the stereo fold"),
			FGNDownmixMatrix::ResolveMode(EGNOutputMode::Auto, Device), EGNOutputMode::StereoSpeakers);
	}
	for (int32 Device = 6; Device <= 7; ++Device)
	{
		TestEqual(TEXT("Auto on a 6..7-channel endpoint resolves to 5.1"),
			FGNDownmixMatrix::ResolveMode(EGNOutputMode::Auto, Device), EGNOutputMode::Surround51);
	}
	TestEqual(TEXT("Auto on 8 channels resolves to 7.1"),
		FGNDownmixMatrix::ResolveMode(EGNOutputMode::Auto, 8), EGNOutputMode::Surround71);

	TestEqual(TEXT("an explicit mode is never rewritten by the resolver"),
		FGNDownmixMatrix::ResolveMode(EGNOutputMode::HeadphonesBinaural, 2), EGNOutputMode::HeadphonesBinaural);

	return true;
}

// EXECUTED: the two documented local corrections to the engine's Ac-3 table —
// the LFE column admitted at the trim (the engine drops LFE entirely) and the
// centre restored to unity (the engine puts 0.707 there) — plus the binaural
// pair split's power preservation.
//
// WHY 4 -> 2 AND NOT 8 -> 2: BuildMatrix's engine-map path calls
// Audio::FMixerDevice::Get2DChannelMap, which reads a static cache filled when an
// audio mixer device initialises. A unit test must not depend on the process's
// audio device, and 4 input channels are the engine's own special-cased width
// that takes the documented identity fallback (BuildMatrix's bGenericPath is
// false for 1 and 4). The fallback still runs the LFE and centre corrections,
// which is what this test is about; the engine-map transpose itself remains
// unexecuted here and is noted as such in the lane receipt.
//
// Sabotage: delete the centre correction (`OutGains[*][ChC] = 1.0f`) — the unity
// assertions go red. Or set the LFE gain to 0 — the LFE assertions go red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestMatrixCorrections,
	"GrandpaNight.SpatialDownmix.FoldAppliesItsTwoDocumentedCorrections",
	GNSpatialTestFlags)

bool FGNSpatialTestMatrixCorrections::RunTest(const FString& Parameters)
{
	float Gains[FGNDownmixMatrix::MaxChannels][FGNDownmixMatrix::MaxChannels];

	// Baseline: the shipped -10 dB LFE trim.
	FGNDownmixMatrix::SetLfeGainDb(-10.0f);
	FGNDownmixMatrix::BuildMatrix(4, 2, EGNOutputMode::StereoSpeakers, Gains);

	// The documented identity fallback: L->L and R->R only, no cross terms.
	TestEqual(TEXT("the quad input takes the documented identity fallback on the left"),
		Gains[0][FGNDownmixMatrix::ChL], 1.0f);
	TestEqual(TEXT("the quad input takes the documented identity fallback on the right"),
		Gains[1][FGNDownmixMatrix::ChR], 1.0f);
	TestEqual(TEXT("the fallback does not leak the right input into the left output"),
		Gains[0][FGNDownmixMatrix::ChR], 0.0f);

	const float ExpectedLfe = FMath::Pow(10.0f, -10.0f / 20.0f);
	TestTrue(TEXT("the LFE column reaches BOTH stereo outputs at -10 dB (0.3162)"),
		FMath::IsNearlyEqual(Gains[0][FGNDownmixMatrix::ChLFE], ExpectedLfe, 1.0e-4f)
		&& FMath::IsNearlyEqual(Gains[1][FGNDownmixMatrix::ChLFE], ExpectedLfe, 1.0e-4f));

	TestEqual(TEXT("the centre is restored to unity on the left output"),
		Gains[0][FGNDownmixMatrix::ChC], 1.0f);
	TestEqual(TEXT("the centre is restored to unity on the right output"),
		Gains[1][FGNDownmixMatrix::ChC], 1.0f);
	TestFalse(TEXT("the centre is NOT the engine's -3 dB (0.707)"),
		FMath::IsNearlyEqual(Gains[0][FGNDownmixMatrix::ChC], 0.70710678f, 1.0e-3f));

	// The trim is live, not baked into the table.
	FGNDownmixMatrix::SetLfeGainDb(-20.0f);
	FGNDownmixMatrix::BuildMatrix(4, 2, EGNOutputMode::StereoSpeakers, Gains);
	TestTrue(TEXT("moving the LFE trim to -20 dB moves the matrix entry to 0.1"),
		FMath::IsNearlyEqual(Gains[0][FGNDownmixMatrix::ChLFE], 0.1f, 1.0e-4f)
		&& FMath::IsNearlyEqual(Gains[1][FGNDownmixMatrix::ChLFE], 0.1f, 1.0e-4f));

	// Restore the shipped value so the process-global statics do not leak into
	// any later test in the same run.
	FGNDownmixMatrix::SetLfeGainDb(-10.0f);

	// The binaural replacement: a power-preserving ILD split, mirrored per side.
	FGNDownmixMatrix::BuildMatrix(4, 2, EGNOutputMode::HeadphonesBinaural, Gains);

	const float LeftPower =
		Gains[0][FGNDownmixMatrix::ChL] * Gains[0][FGNDownmixMatrix::ChL]
		+ Gains[1][FGNDownmixMatrix::ChL] * Gains[1][FGNDownmixMatrix::ChL];

	TestTrue(TEXT("the ILD split preserves the pair's power (gNear^2 + gFar^2 == 1)"),
		FMath::IsNearlyEqual(LeftPower, 1.0f, 1.0e-4f));
	TestTrue(TEXT("a left-side source is louder in the left output than in the right"),
		Gains[0][FGNDownmixMatrix::ChL] > Gains[1][FGNDownmixMatrix::ChL]);
	TestTrue(TEXT("the far ear still receives the source"),
		Gains[1][FGNDownmixMatrix::ChL] > 0.0f);
	TestTrue(TEXT("the right-side source is the exact mirror"),
		FMath::IsNearlyEqual(Gains[1][FGNDownmixMatrix::ChR], Gains[0][FGNDownmixMatrix::ChL], 1.0e-5f)
		&& FMath::IsNearlyEqual(Gains[0][FGNDownmixMatrix::ChR], Gains[1][FGNDownmixMatrix::ChL], 1.0e-5f));

	return true;
}

// ---------------------------------------------------------------------------
// D2 — the kernel itself, driven on real audio blocks.
// ---------------------------------------------------------------------------

// EXECUTED: FGNSpatialDownmixKernel::OnProcessAudio on the block shape the
// engine actually produces (NumChannels == NumDeviceChannels). The output must
// be a bit-exact copy of the input AND the pre-filled output must be
// overwritten — that is what "the DSP never executes" means at block level,
// not only in the predicate above.
//
// Sabotage: in GetStageStatus, replace the `DeviceChannels == SubmixChannels`
// arm with `return EGNStageStatus::Active;` -> the kernel takes the DSP branch,
// the centre/LFE terms change the samples and the memcmp assertion goes red.
// Or delete PassThrough's memcpy -> the output keeps the prefill -> red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestKernelBypassesAtEngineWidth,
	"GrandpaNight.SpatialDownmix.KernelCopiesBitExactAtEngineWidth",
	GNSpatialTestFlags)

bool FGNSpatialTestKernelBypassesAtEngineWidth::RunTest(const FString& Parameters)
{
	for (const int32 Channels : { 2, 8 })
	{
		FGNSpatialDownmixKernel Kernel;
		FSoundEffectSubmixInitData InitData;
		InitData.SampleRate = 48000.0f;
		Kernel.Setup(InitData);

		const int32 Frames = 8;
		const int32 NumSamples = Frames * Channels;

		Audio::FAlignedFloatBuffer In;
		In.SetNumZeroed(NumSamples);
		for (int32 Index = 0; Index < NumSamples; ++Index)
		{
			// A pattern whose every channel differs, so a fold or a filter cannot
			// reproduce it by coincidence.
			In[Index] = 0.01f * static_cast<float>(Index + 1) * ((Index & 1) ? -1.0f : 1.0f);
		}

		Audio::FAlignedFloatBuffer Out;
		Out.SetNumZeroed(NumSamples);
		for (int32 Index = 0; Index < NumSamples; ++Index)
		{
			Out[Index] = 123.0f; // the prefill: proves the kernel wrote the output
		}

		FSoundEffectSubmixInputData InData;
		InData.NumFrames = Frames;
		InData.NumChannels = Channels;
		InData.NumDeviceChannels = Channels; // the engine's only shape (D2)
		InData.AudioBuffer = &In;

		FSoundEffectSubmixOutputData OutData;
		OutData.AudioBuffer = &Out;
		OutData.NumChannels = Channels;

		Kernel.OnProcessAudio(InData, OutData);

		TestEqual(TEXT("a block at the engine's width is copied bit-exact - the DSP branch never runs"),
			FMemory::Memcmp(In.GetData(), Out.GetData(), sizeof(float) * NumSamples), 0);
		TestFalse(TEXT("and the copy is real work, not a leftover buffer"),
			FMath::IsNearlyEqual(Out[0], 123.0f));
	}

	return true;
}

// EXECUTED: the fold path itself, at a width where it is defined. 4 input
// channels take BuildMatrix's documented identity fallback (the engine map's
// generic path is excluded for 1 and 4), so the arithmetic is deterministic and
// needs no audio device: with L=1, R=2, C=0.5, LFE=0 the stereo fold is
// Out[0] = L + C = 1.5 and Out[1] = R + C = 2.5, and the two retired channels
// are silenced.
//
// Sabotage: make IsBypass return true unconditionally -> the output is a copy
// (Out[0] = 1) and both fold assertions go red. Or delete the centre correction
// in BuildMatrix -> Out[0] = 1, Out[1] = 2 -> red. Or stop zeroing the full
// buffer width in the frame loop -> Out[2] keeps the prefill -> red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestKernelFoldsWhenDeviceIsNarrower,
	"GrandpaNight.SpatialDownmix.KernelFoldsWhenTheDeviceIsNarrower",
	GNSpatialTestFlags)

bool FGNSpatialTestKernelFoldsWhenDeviceIsNarrower::RunTest(const FString& Parameters)
{
	FGNSpatialDownmixKernel Kernel;
	FSoundEffectSubmixInitData InitData;
	InitData.SampleRate = 48000.0f;
	Kernel.Setup(InitData);

	const int32 Frames = 4;
	const int32 NumChannels = 4; // L, R, C, LFE
	const int32 NumSamples = Frames * NumChannels;

	Audio::FAlignedFloatBuffer In;
	In.SetNumZeroed(NumSamples);
	for (int32 Frame = 0; Frame < Frames; ++Frame)
	{
		In[Frame * NumChannels + 0] = 1.0f; // L
		In[Frame * NumChannels + 1] = 2.0f; // R
		In[Frame * NumChannels + 2] = 0.5f; // C
		In[Frame * NumChannels + 3] = 0.0f; // LFE
	}

	Audio::FAlignedFloatBuffer Out;
	Out.SetNumZeroed(NumSamples);
	for (int32 Index = 0; Index < NumSamples; ++Index)
	{
		Out[Index] = 123.0f;
	}

	FSoundEffectSubmixInputData InData;
	InData.NumFrames = Frames;
	InData.NumChannels = NumChannels;
	InData.NumDeviceChannels = 2; // narrower than the submix: the fold is defined
	InData.AudioBuffer = &In;

	FSoundEffectSubmixOutputData OutData;
	OutData.AudioBuffer = &Out;
	OutData.NumChannels = 2;

	Kernel.OnProcessAudio(InData, OutData);

	for (int32 Frame = 0; Frame < Frames; ++Frame)
	{
		TestTrue(TEXT("left output = L + C (the centre is at the documented unity gain)"),
			FMath::IsNearlyEqual(Out[Frame * NumChannels + 0], 1.5f, 1.0e-5f));
		TestTrue(TEXT("right output = R + C"),
			FMath::IsNearlyEqual(Out[Frame * NumChannels + 1], 2.5f, 1.0e-5f));
		TestTrue(TEXT("the channels the fold retired are silenced, not left holding the prefill"),
			FMath::IsNearlyZero(Out[Frame * NumChannels + 2])
			&& FMath::IsNearlyZero(Out[Frame * NumChannels + 3]));
	}

	return true;
}

// ---------------------------------------------------------------------------
// D3 — the attach verdict and the diagnostic string.
// ---------------------------------------------------------------------------

// EXECUTED: the attach decision over its whole truth table. The D3 row is
// explicit: a world with NO mixer device must never be reported as attached,
// because that is the exact state in which the engine's Add* calls silently do
// nothing.
//
// Sabotage: drop the `!bMixerDevicePresent` arm from ResolveAttachOutcome — the
// "never attached without a mixer" count below becomes non-zero.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestAttachVerdict,
	"GrandpaNight.SpatialDownmix.AttachVerdictRefusesAMissingMixerDevice",
	GNSpatialTestFlags)

bool FGNSpatialTestAttachVerdict::RunTest(const FString& Parameters)
{
	// The D3 defect, stated as one row. The old code returned true here.
	TestEqual(TEXT("world + no mixer device is a REFUSAL, not 'attached' (the D3 defect)"),
		UGNSpatialDownmixLibrary::ResolveAttachOutcome(/*World*/ true, /*Mixer*/ false, /*Named*/ false, 0),
		EGNSpatialAttachOutcome::RefusedNoMixerDevice);

	TestEqual(TEXT("no world at all is its own cause"),
		UGNSpatialDownmixLibrary::ResolveAttachOutcome(/*World*/ false, /*Mixer*/ true, /*Named*/ false, 0),
		EGNSpatialAttachOutcome::RefusedNoWorld);

	TestEqual(TEXT("a named submix that returns 0 is a refusal"),
		UGNSpatialDownmixLibrary::ResolveAttachOutcome(/*World*/ true, /*Mixer*/ true, /*Named*/ true, 0),
		EGNSpatialAttachOutcome::RefusedNoSubmix);

	TestEqual(TEXT("a named submix that returns a positive count is accepted"),
		UGNSpatialDownmixLibrary::ResolveAttachOutcome(/*World*/ true, /*Mixer*/ true, /*Named*/ true, 4),
		EGNSpatialAttachOutcome::Attached);

	TestEqual(TEXT("the master path ignores the (unused) submix count"),
		UGNSpatialDownmixLibrary::ResolveAttachOutcome(/*World*/ true, /*Mixer*/ true, /*Named*/ false, 0),
		EGNSpatialAttachOutcome::Attached);

	// And exhaustively: no engine fact set may yield Attached without a world and
	// a live mixer device, and the named-submix rule may not be skipped.
	int32 IllegalAttached = 0;
	int32 WrongVerdict = 0;

	for (int32 World = 0; World <= 1; ++World)
	{
		for (int32 Mixer = 0; Mixer <= 1; ++Mixer)
		{
			for (int32 Named = 0; Named <= 1; ++Named)
			{
				for (int32 Count = 0; Count <= 1; ++Count)
				{
					const EGNSpatialAttachOutcome Outcome = UGNSpatialDownmixLibrary::ResolveAttachOutcome(
						World != 0, Mixer != 0, Named != 0, Count);

					const bool bAttached = (Outcome == EGNSpatialAttachOutcome::Attached);
					if (bAttached && (World == 0 || Mixer == 0 || (Named != 0 && Count <= 0)))
					{
						++IllegalAttached;
					}

					EGNSpatialAttachOutcome Expected = EGNSpatialAttachOutcome::Attached;
					if (World == 0)
					{
						Expected = EGNSpatialAttachOutcome::RefusedNoWorld;
					}
					else if (Mixer == 0)
					{
						Expected = EGNSpatialAttachOutcome::RefusedNoMixerDevice;
					}
					else if (Named != 0 && Count <= 0)
					{
						Expected = EGNSpatialAttachOutcome::RefusedNoSubmix;
					}

					if (Outcome != Expected)
					{
						++WrongVerdict;
					}
				}
			}
		}
	}

	TestEqual(TEXT("no fact set attaches without a world and a mixer device"), IllegalAttached, 0);
	TestEqual(TEXT("every fact set resolves to its documented verdict"), WrongVerdict, 0);

	return true;
}

// EXECUTED: the chain-state tri-state. Present wins; a just-issued attach is
// PENDING (the master add is queued to the audio render thread and cannot be
// observed synchronously); everything else is absent.
//
// Sabotage: make ResolveChainState return Absent when the last outcome is
// Attached — the pending assertions go red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestChainState,
	"GrandpaNight.SpatialDownmix.ChainStateIsPresentPendingOrAbsent",
	GNSpatialTestFlags)

bool FGNSpatialTestChainState::RunTest(const FString& Parameters)
{
	const EGNSpatialAttachOutcome Outcomes[] =
	{
		EGNSpatialAttachOutcome::NotAttempted,
		EGNSpatialAttachOutcome::Attached,
		EGNSpatialAttachOutcome::Detached,
		EGNSpatialAttachOutcome::RefusedNoWorld,
		EGNSpatialAttachOutcome::RefusedNoMixerDevice,
		EGNSpatialAttachOutcome::RefusedNoSubmix
	};

	int32 Failures = 0;

	for (const EGNSpatialAttachOutcome Outcome : Outcomes)
	{
		if (UGNSpatialDownmixLibrary::ResolveChainState(Outcome, /*Present*/ true) != EGNSpatialChainState::Present)
		{
			++Failures;
		}

		const EGNSpatialChainState ExpectedAbsentOrPending =
			(Outcome == EGNSpatialAttachOutcome::Attached)
				? EGNSpatialChainState::Pending
				: EGNSpatialChainState::Absent;

		if (UGNSpatialDownmixLibrary::ResolveChainState(Outcome, /*Present*/ false) != ExpectedAbsentOrPending)
		{
			++Failures;
		}
	}

	TestEqual(TEXT("present wins; a queued attach is pending; every other state is absent"), Failures, 0);

	return true;
}

// EXECUTED: every enum value has a distinct, greppable name — the log fields
// (attach=..., chain=..., stage=...) are only useful if they are stable strings.
//
// Sabotage: return TEXT("") for one arm of AttachOutcomeName — the emptiness
// assertion goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestNames,
	"GrandpaNight.SpatialDownmix.EveryStateHasAGreppableName",
	GNSpatialTestFlags)

bool FGNSpatialTestNames::RunTest(const FString& Parameters)
{
	const EGNSpatialAttachOutcome Outcomes[] =
	{
		EGNSpatialAttachOutcome::NotAttempted,
		EGNSpatialAttachOutcome::Attached,
		EGNSpatialAttachOutcome::Detached,
		EGNSpatialAttachOutcome::RefusedNoWorld,
		EGNSpatialAttachOutcome::RefusedNoMixerDevice,
		EGNSpatialAttachOutcome::RefusedNoSubmix
	};

	TArray<FString> AttachNames;
	for (const EGNSpatialAttachOutcome Outcome : Outcomes)
	{
		const FString Name = UGNSpatialDownmixLibrary::AttachOutcomeName(Outcome);
		TestFalse(TEXT("every attach outcome has a non-empty name"), Name.IsEmpty());
		TestFalse(TEXT("every attach outcome name is unique"), AttachNames.Contains(Name));
		AttachNames.Add(Name);
	}

	const EGNSpatialChainState ChainStates[] =
	{
		EGNSpatialChainState::Present,
		EGNSpatialChainState::Pending,
		EGNSpatialChainState::Absent
	};

	TArray<FString> ChainNames;
	for (const EGNSpatialChainState State : ChainStates)
	{
		const FString Name = UGNSpatialDownmixLibrary::ChainStateName(State);
		TestFalse(TEXT("every chain state has a non-empty name"), Name.IsEmpty());
		TestFalse(TEXT("every chain state name is unique"), ChainNames.Contains(Name));
		ChainNames.Add(Name);
	}

	const EGNStageStatus StageStates[] =
	{
		EGNStageStatus::Active,
		EGNStageStatus::InertEngineWidth,
		EGNStageStatus::InertDeviceWider,
		EGNStageStatus::InertForcedBypass
	};

	TArray<FString> StageNames;
	for (const EGNStageStatus Status : StageStates)
	{
		const FString Name = FGNDownmixMatrix::GetStageStatusName(Status);
		TestFalse(TEXT("every stage status has a non-empty name"), Name.IsEmpty());
		TestFalse(TEXT("every stage status name is unique"), StageNames.Contains(Name));
		StageNames.Add(Name);
	}

	return true;
}

// EXECUTED: the one-greppable-line diagnosis. On ANY device, Describe's own
// assumption is NumChannels == NumDeviceChannels, so the stage field must name
// the dormancy and the binaural owner — not merely say "bypass".
//
// Sabotage: drop the stage= field from the format string — the first assertion
// goes red. Or print stage=active unconditionally — the last assertion goes red.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpatialTestDescribe,
	"GrandpaNight.SpatialDownmix.StateStringNamesTheDormancyAndTheOwner",
	GNSpatialTestFlags)

bool FGNSpatialTestDescribe::RunTest(const FString& Parameters)
{
	// Deterministic mode: Auto is the shipped default and the only value this test
	// is about. (Another test could have set a mode; this restores the baseline.)
	UGNSpatialDownmixLibrary::SetGNSpatialOutputMode(EGNOutputMode::Auto);

	const FString State = UGNSpatialDownmixLibrary::DescribeGNSpatialOutputState();

	TestTrue(TEXT("the state line says WHY the stage is bypassed: stage=inert(engine-width)"),
		State.Contains(TEXT("stage=inert(engine-width)")));
	TestFalse(TEXT("the state line must never claim the DSP is active under the engine's contract"),
		State.Contains(TEXT("stage=active")));
	TestTrue(TEXT("the state line names the real owner of the binaural layer"),
		State.Contains(TEXT("hrtf=ResonanceAudio(config)")));
	TestTrue(TEXT("the state line carries the last attach verdict"),
		State.Contains(TEXT("attach=")));
	TestTrue(TEXT("the state line carries the live chain state"),
		State.Contains(TEXT("chain=")));
	TestTrue(TEXT("the state line keeps the bypass verdict"),
		State.Contains(TEXT("bypass=YES")));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
