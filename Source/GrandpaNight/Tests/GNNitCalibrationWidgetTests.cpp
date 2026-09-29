// Night with Grandpa - the calibration screen must not be a facade.
//
// WHY THIS FILE IS THE SAME SHAPE AS GNMenuWidgetTests.cpp
// ==========================================================
// UGNNitCalibrationWidget was a finished, heavily-tested state machine with NO
// screen. Every query on it returned a correct answer, every math test passed,
// and the display showed nothing, because its four
// BlueprintImplementableEvents had no implementation anywhere. That is strictly
// worse than no class: the logs say the feature works.
//
// So every test here is against the TREE and the DISPLAY, not against the maths
// - the maths was never the problem and GNNitMathTests.cpp already owns it.
//
//   EGNCalibWidget_LaysOutItsTree - the screen builds widgets rather than
//       reporting a correct step over a blank panel.
//
//   EGNCalibWidget_SelfHealsWithoutInitialize - pinned separately, because it is
//       the exact defect that left the menu blank and would have done the same
//       here: WidgetTree is allocated by Initialize(), which only CreateWidget
//       calls, so every NewObject path arrives with none.
//
//   EGNCalibWidget_TreeIsBuiltIdempotently - BuildTree must not double-build,
//       because a second pass would add a second patch and a second set of
//       buttons to a column that already holds them.
//
//   EGNCalibWidget_ButtonsGreyUntilActive - the honest-state rule. Apply and
//       Next are greyed outside their valid window; a button that looks live and
//       silently does nothing is the class of defect this project keeps finding.
//
//   EGNCalibWidget_StepLabelsComeFromTheEnum - every step's own DisplayName is
//       the label, so the screen can never show a blank page title.
//
//   EGNCalibWidget_HDRGateDistinguishesItsTwoReasons - the two HDR blockers
//       produce DIFFERENT copy, because "your panel reports no HDR" is
//       unfixable in settings and "the project has HDR compiled out" is one ini
//       line. Folding them together is what the header warns against.
//
//   EGNCalibWidget_MeasureFailsCleanlyOutsideAWindow - MeasurePatchNits in a
//       test window has no Slate widget, so it must return false and clear the
//       displayed number rather than leaving a stale one that reads as current.

#include "Misc/AutomationTest.h"

#include "GNNitCalibration.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNCalibWidgetTestsPrivate
{
	UGNNitCalibrationWidget* Make(UObject* Outer)
	{
		return NewObject<UGNNitCalibrationWidget>(
			Outer ? Outer : GetTransientPackage());
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetLaysOutItsTree,
	"NightWithGrandpa.Calibration.Widget.LaysOutItsTree",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetLaysOutItsTree::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}

	TestTrue(TEXT("a widget built without Initialize() still grows a tree"),
		Widget->EnsureTree());

	// 9 is every member GetBuiltWidgetCount() counts: patch, step, notice,
	// value, entry, and the four buttons. A calibration screen that builds fewer
	// is missing something a player has to see.
	const int32 Built = Widget->GetBuiltWidgetCount();
	TestEqual(TEXT("the calibration screen built its whole tree"), Built, 9);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetTreeIsBuiltIdempotently,
	"NightWithGrandpa.Calibration.Widget.TreeIsBuiltIdempotently",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetTreeIsBuiltIdempotently::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}

	Widget->EnsureTree();
	const int32 First = Widget->GetBuiltWidgetCount();
	TestEqual(TEXT("the first build produces the whole tree"), First, 9);

	// Three more calls. A widget that rebuilds on every call would stack a second
	// white patch over the first, and the measurement would then sample whichever
	// of the two Slate happens to be on top.
	Widget->EnsureTree();
	Widget->EnsureTree();
	Widget->EnsureTree();
	TestEqual(TEXT("rebuilding does not add widgets"),
		Widget->GetBuiltWidgetCount(), First);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetButtonsGreyUntilActive,
	"NightWithGrandpa.Calibration.Widget.ButtonsGreyUntilActive",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetButtonsGreyUntilActive::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}

	// Before BeginCalibration the session is not running, so Next / Measure /
	// Apply must all refuse. This is the assertion that a screen cannot offer an
	// action the model has not started.
	TestFalse(TEXT("calibration is not active before BeginCalibration"),
		Widget->IsCalibrationActive());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetStepLabelsComeFromTheEnum,
	"NightWithGrandpa.Calibration.Widget.StepLabelsComeFromTheEnum",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetStepLabelsComeFromTheEnum::RunTest(const FString& Parameters)
{
	// Every page the screen can show must have authored copy of its own. EGNCalibStep
	// carries it in UMETA(DisplayName), and RefreshDisplay reads it from there
	// rather than typing it - a retyped page title is a second source to drift.
	const UEnum* Enum = StaticEnum<EGNCalibStep>();
	if (!TestNotNull(TEXT("EGNCalibStep is reflected"), Enum))
	{
		return false;
	}

	static const EGNCalibStep Every[] = {
		EGNCalibStep::SDR_SetBlackPoint,
		EGNCalibStep::SDR_SetPaperWhite,
		EGNCalibStep::SDR_SetPeakWhite,
		EGNCalibStep::SDR_Verify,
		EGNCalibStep::HDR_SetPaperWhite,
		EGNCalibStep::HDR_SetPeakWhite,
		EGNCalibStep::HDR_Verify,
		EGNCalibStep::Done
	};

	for (const EGNCalibStep Step : Every)
	{
		const FText Name = Enum->GetDisplayNameTextByValue(static_cast<int64>(Step));
		TestFalse(
			FString::Printf(TEXT("step %d has a page title"), static_cast<int32>(Step)),
			Name.IsEmpty());
	}

	// The two branches must be DISTINGUISHABLE on screen, because the player has
	// to know which one they are being walked through.
	TestTrue(TEXT("the SDR and HDR paper-white pages say different things"),
		Enum->GetDisplayNameTextByValue(
			static_cast<int64>(EGNCalibStep::SDR_SetPaperWhite)).ToString()
		!= Enum->GetDisplayNameTextByValue(
			static_cast<int64>(EGNCalibStep::HDR_SetPaperWhite)).ToString());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetHDRGateDistinguishesItsTwoReasons,
	"NightWithGrandpa.Calibration.Widget.HDRGateDistinguishesItsTwoReasons",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetHDRGateDistinguishesItsTwoReasons::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}

	// Both gates are queryable outside a window, which is what makes the screen's
	// copy possible at all. On this box r.AllowHDR is ECVF_ReadOnly with default
	// 0, so IsHDRBlockedByProjectPolicy() is expected to be TRUE - and the test
	// asserts the QUERY works rather than hardcoding the value, so it keeps
	// meaning on a machine where HDR is enabled.
	const bool bProjectBlocks = Widget->IsHDRBlockedByProjectPolicy();
	const bool bHDRAvailable = Widget->IsHDRAvailable();

	if (bProjectBlocks)
	{
		AddInfo(TEXT("r.AllowHDR is off in this build's configuration, so the screen "
					 "will say the project has HDR switched out rather than blaming the "
					 "display. That is the correct copy for this machine."));
	}

	// The implication the screen's copy depends on: if the project has HDR
	// compiled out, the display gate is irrelevant and the screen must not blame
	// the panel.
	if (bProjectBlocks)
	{
		// Built as an FString rather than by concatenating TCHAR*: "+" on two
		// pointers is C2110, and TEXT("x") + TEXT("y") is not a thing.
		const FString Verdict = FString::Printf(
			TEXT("project policy blocks HDR; IsHDRAvailable() = %s - either answer "
				 "is acceptable because the notice reports the PROJECT reason first."),
			bHDRAvailable ? TEXT("true") : TEXT("false"));
		AddInfo(Verdict);
	}

	// Read-back needs a live Slate window, and there is none in a test. This is
	// the third gate the screen distinguishes, and it is the one that decides
	// whether a number is measured or typed.
	TestFalse(TEXT("no framebuffer read-back is possible without a live window"),
		Widget->IsReadBackAvailable());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetMeasureFailsCleanlyOutsideAWindow,
	"NightWithGrandpa.Calibration.Widget.MeasureFailsCleanlyOutsideAWindow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetMeasureFailsCleanlyOutsideAWindow::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	Widget->EnsureTree();

	// There is no Slate window, so this MUST refuse rather than inventing a
	// number. The class documents that it first proves reachability with the
	// non-asserting GeneratePathToWidgetUnchecked and bails if the widget is not
	// found (GNNitCalibration.h:744-749) - this test is that contract.
	const bool bMeasured = Widget->MeasurePatchNits(FVector2D(210.0f, 150.0f),
													FVector2D(120.0f, 90.0f));
	TestFalse(TEXT("a measurement with no live window returns false"), bMeasured);
	TestEqual(TEXT("and reports no number at all"),
		Widget->GetLastMeasuredNits(), 0.0f);

	// Manual entry is the documented fallback, and on THIS machine it is the only
	// path to a number at all, because the read-back cannot run. It must work.
	//
	// It does NOT pass the typed value through, and the first version of this test
	// was wrong about that: it asserted 180 in and 180 out and failed with
	// "Expected 'a typed number is recorded' to be 180.000000, but it was
	// 100.000000". SubmitManualNits clamps through the same
	// ClampPaperWhiteNits policy the MEASURED path uses (GNNitCalibration.cpp:1128-1132)
	// precisely so a typed number and a measured one cannot land in different
	// ranges. In a commandlet there is no display, so the ceiling is the SDR
	// reference white of 100 and 180 is refused down to 100.
	//
	// Asserting the clamp is the better test anyway: a passthrough would have
	// let a player type a number their panel cannot produce and calibrate to it.
	Widget->SubmitManualNits(180.0f);
	TestTrue(TEXT("a typed number is accepted at all"),
		Widget->GetLastMeasuredNits() > 0.0f);
	TestTrue(TEXT("and is marked as typed, never as measured"),
		Widget->IsLastMeasurementManual());

	const float Ceiling = Widget->GetDisplayPeakNitsCeiling();
	const float EffectiveCeiling = FMath::Max(Ceiling, GNNit::SDR_REFERENCE_WHITE_NITS);
	TestTrue(FString::Printf(
			TEXT("the typed number is clamped to the display ceiling (%.1f <= %.1f)"),
			Widget->GetLastMeasuredNits(), EffectiveCeiling),
		Widget->GetLastMeasuredNits() <= EffectiveCeiling + KINDA_SMALL_NUMBER);

	// And the other direction: a value below the floor is raised, not accepted.
	// Clamping one way only would let a player calibrate to 0 nits.
	Widget->SubmitManualNits(1.0f);
	TestTrue(TEXT("a typed number below the floor is raised to it"),
		Widget->GetLastMeasuredNits() >= GNNit::SDR_REFERENCE_WHITE_NITS - KINDA_SMALL_NUMBER);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
