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
//
//   EGNCalibWidget_PagesDoNotInheritMeasurements - a page that was skipped files
//       zero, not the previous page's number, and the verify page reports the
//       three readings it exists for (RV11-M1, M4).
//
//   EGNCalibWidget_ManualEntryCommitsOnEnter - the typed fallback is wired: the
//       box's commit delegate is bound and Enter submits through the clamp
//       (RV11-M3).
//
//   EGNCalibWidget_FinishedSessionDoesNotRestart - after Cancel (same end state
//       as Apply) no setter, measure or advance re-opens the wizard (RV11-M6).
//
//   EGNCalibWidget_ApplyAndCancelCloseTheScreen - both functions remove the
//       widget from its parent, because "close" is in both contracts (RV11-H5).

#include "Misc/AutomationTest.h"

// The tests below read the real widget TREE — a button's enablement and a label's
// text are properties of UWidget objects, not of the widget class's own fields,
// and the defect class this file exists for ("a button that looks live and does
// nothing") is only visible through them.
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/EditableTextBox.h"
#include "Components/PanelWidget.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"

#include "GNNitCalibration.h"
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage()) at :717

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

	// THE PRE-START GUARD IS WIDGET ENABLEMENT, NOT HANDLER REFUSAL, and the
	// difference matters. HandleNext -> AdvanceToNextStep, HandleMeasure ->
	// MeasurePatchNits and HandleManualSubmit -> SubmitManualNits all call
	// EnsureSessionStarted (GNNitCalibration.cpp:972-993, :1243, :1111, :1223), so
	// they START a session by design; HandleApply -> ApplyCalibrationAndClose alone
	// refuses one (GNNitCalibration.cpp:1311-1314, and only from Done, RV11-L3).
	// What must therefore hold is that a player cannot CLICK Next / Measure / Apply /
	// Cancel before the session starts: RefreshDisplay owns SetIsEnabled for all four
	// (GNNitCalibrationWidget.inl:642-658) and EnsureTree ends by calling it (:466).
	//
	// ⛔ The previous version of this test asserted only IsCalibrationActive() ==
	// false and never touched a button, so it passed with every button live. That
	// is the facade this file exists to catch.
	Widget->EnsureTree();
	if (!TestNotNull(TEXT("the widget tree exists"), Widget->WidgetTree.Get()))
	{
		return false;
	}

	auto ButtonEnabled = [this, Widget](const TCHAR* Name) -> bool
	{
		UButton* const Button = Cast<UButton>(Widget->WidgetTree->FindWidget(FName(Name)));
		if (!TestNotNull(*FString::Printf(TEXT("button %s exists in the built tree"), Name), Button))
		{
			return false;
		}
		return Button->GetIsEnabled();
	};

	TestFalse(TEXT("Next is greyed before the session starts"),
		ButtonEnabled(TEXT("GNCalibNext")));
	TestFalse(TEXT("Measure is greyed before the session starts"),
		ButtonEnabled(TEXT("GNCalibMeasure")));
	TestFalse(TEXT("Apply is greyed before the session starts"),
		ButtonEnabled(TEXT("GNCalibApply")));
	TestFalse(TEXT("Cancel is greyed before the session starts - there is nothing to cancel"),
		ButtonEnabled(TEXT("GNCalibCancel")));

	Widget->BeginCalibration();
	TestTrue(TEXT("the session is active after BeginCalibration"),
		Widget->IsCalibrationActive());
	TestTrue(TEXT("Next becomes live once the session is active"),
		ButtonEnabled(TEXT("GNCalibNext")));
	TestTrue(TEXT("Measure becomes live once the session is active"),
		ButtonEnabled(TEXT("GNCalibMeasure")));
	TestFalse(TEXT("Apply stays greyed away from the last page"),
		ButtonEnabled(TEXT("GNCalibApply")));
	TestTrue(TEXT("Cancel is live while the session can still be abandoned"),
		ButtonEnabled(TEXT("GNCalibCancel")));

	// Walk to the last page. The step COUNT is branch-dependent (four SDR steps,
	// three HDR steps before Done), so the loop is bounded by the state machine
	// rather than by a literal, and the bound is generous enough for either.
	int32 Advances = 0;
	while (Widget->GetCurrentStep() != EGNCalibStep::Done && Advances < 8)
	{
		Widget->HandleNext();
		++Advances;
	}
	TestTrue(TEXT("the wizard reached its last page in a bounded number of steps"),
		Advances < 8);
	TestEqual(TEXT("the wizard really is on Done"),
		static_cast<int32>(Widget->GetCurrentStep()),
		static_cast<int32>(EGNCalibStep::Done));

	TestFalse(TEXT("Next is greyed on the last page"),
		ButtonEnabled(TEXT("GNCalibNext")));
	TestFalse(TEXT("Measure is greyed on the last page"),
		ButtonEnabled(TEXT("GNCalibMeasure")));
	TestTrue(TEXT("Apply is live on the last page"),
		ButtonEnabled(TEXT("GNCalibApply")));
	// W99/RV11-H5, CORRECTED. The defect H5 named is Cancel remaining ENABLED
	// after the session is over — after Apply (GNNitCalibration.cpp:1430) or
	// Cancel (:1504) — where CancelCalibration early-returns on !bCalibrationActive
	// (:1472-1475) and the button would look live and do nothing. Done reached by
	// Next is NOT that state: AdvanceToNextStep deliberately keeps the session
	// active so reaching the end is not consent (:1284-1287), and Cancel must
	// still restore. The earlier revision of this assertion demanded greyed-on-Done
	// and a forced commit; that was the test's error, not the product's — an
	// assertion written against a claim the code does not make (AGENTS §3 trap 8).
	TestTrue(TEXT("Cancel stays live on the Done page until the values are committed — reaching the end is not consent"),
		ButtonEnabled(TEXT("GNCalibCancel")));

	// The REAL H5 state, pinned in the same fixture: CancelCalibration early-returns
	// once the session is inactive, so a live Cancel there is the dead button.
	Widget->CancelCalibration();
	TestFalse(TEXT("Cancel is greyed once the session is over — the live-looking button RV11-H5 named"),
		ButtonEnabled(TEXT("GNCalibCancel")));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetStepLabelsComeFromTheEnum,
	"NightWithGrandpa.Calibration.Widget.StepLabelsComeFromTheEnum",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetStepLabelsComeFromTheEnum::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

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

	// ⛔ AND THE WIDGET ITSELF, which the block above never checked (W99/RV11-H1).
	// Reading the enum's DisplayNames proves the copy exists; it says nothing about
	// whether the screen shows it. StepText used to be written once at tree-build
	// time and never again, so every page displayed "SDR 1/4" — while this test
	// stayed green. The label must FOLLOW the state.
	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	Widget->EnsureTree();
	if (!TestNotNull(TEXT("the widget tree exists"), Widget->WidgetTree.Get()))
	{
		return false;
	}

	UTextBlock* const StepLabelWidget = Cast<UTextBlock>(
		Widget->WidgetTree->FindWidget(TEXT("GNCalibStepText")));
	if (!TestNotNull(TEXT("the step title label exists in the built tree"), StepLabelWidget))
	{
		return false;
	}

	Widget->BeginCalibration();
	const EGNCalibStep FirstPage = Widget->GetCurrentStep();
	TestEqual(TEXT("the title starts on the page the session opened on"),
		StepLabelWidget->GetText().ToString(),
		Enum->GetDisplayNameTextByValue(static_cast<int64>(FirstPage)).ToString());

	Widget->HandleNext();
	const EGNCalibStep SecondPage = Widget->GetCurrentStep();
	TestTrue(TEXT("the session really advanced a page"),
		static_cast<int32>(SecondPage) != static_cast<int32>(FirstPage));
	TestEqual(TEXT("the title advanced with it"),
		StepLabelWidget->GetText().ToString(),
		Enum->GetDisplayNameTextByValue(static_cast<int64>(SecondPage)).ToString());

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

	// The implication the screen's copy depends on: a project that switches HDR
	// off can never report it available, on ANY machine. That is not a convention
	// this test hopes for — IsHDRAvailable() refuses before it ever consults the
	// display, `if (!IsHDRAllowed()) { return false; }`
	// (GNNitCalibration.cpp:732-735), so the relation is
	// deterministic and the "either answer is acceptable" wording this test used
	// to carry was wrong. A gate that could return true here would make the
	// notice name the display while the project is the reason.
	TestFalse(
		*FString::Printf(TEXT("project policy blocks HDR (%d), so the display gate must not report "
			"it available (IsHDRAvailable=%d)"), bProjectBlocks ? 1 : 0, bHDRAvailable ? 1 : 0),
		bProjectBlocks && bHDRAvailable);

	// And the COPY itself, read out of the built tree — the assertion above says
	// the gate cannot lie, this one says the sentence the player reads credits the
	// right cause. Only asserted on a project-blocked machine; on an HDR-enabled
	// build the notice is legitimately a different sentence.
	if (bProjectBlocks)
	{
		Widget->EnsureTree();
		if (!TestNotNull(TEXT("the widget tree exists"), Widget->WidgetTree.Get()))
		{
			return false;
		}
		UTextBlock* const Notice = Cast<UTextBlock>(Widget->WidgetTree->FindWidget(TEXT("GNCalibNoticeText")));
		if (TestNotNull(TEXT("the notice label exists in the tree"), Notice))
		{
			const FString Copy = Notice->GetText().ToString();
			TestTrue(*FString::Printf(TEXT("the notice blames the project configuration, not the "
				"display: '%s'"), *Copy), Copy.Contains(TEXT("configuration")));
			TestFalse(*FString::Printf(TEXT("the notice does not use the display-blaming sentence: "
				"'%s'"), *Copy), Copy.Contains(TEXT("This display reports no HDR output")));
		}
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
	// number. In a commandlet it refuses at IsReadBackAvailable()
	// (GNNitCalibration.cpp:1116-1119), before the non-asserting
	// GeneratePathToWidgetUnchecked reachability check documented at
	// GNNitCalibration.h:822-830 is ever reached — so this test covers the
	// read-back gate, and the reachability bail is a different contract.
	const bool bMeasured = Widget->MeasurePatchNits(FVector2D(210.0f, 150.0f),
													FVector2D(120.0f, 90.0f));
	TestFalse(TEXT("a measurement with no live window returns false"), bMeasured);
	// The zero below is guaranteed by BeginCalibration, which resets
	// LastMeasuredNits (GNNitCalibration.cpp:877) and which MeasurePatchNits
	// reaches through EnsureSessionStarted. It is asserted as the visible end
	// state, NOT as evidence of clearing — see the next block for that.
	TestEqual(TEXT("and reports no number at all"),
		Widget->GetLastMeasuredNits(), 0.0f);

	// ⛔ THE STALE-NUMBER CONTRACT LIVES ONE LEVEL UP, and the call above cannot
	// test it: MeasurePatchNits returns false WITHOUT clearing a number that is
	// already on screen, so if a previous value existed this function alone would
	// leave it displayed as though it were current. HandleMeasure is what clears
	// it (GNNitCalibrationWidget.inl:710-713). Put a real number back, then fail a
	// measurement through the handler and assert the screen is not left stale.
	Widget->SubmitManualNits(180.0f);
	TestTrue(TEXT("a typed number is on screen before the failed re-measure"),
		Widget->GetLastMeasuredNits() > 0.0f);
	Widget->HandleMeasure();
	TestEqual(TEXT("HandleMeasure clears the stale number when the read-back fails"),
		Widget->GetLastMeasuredNits(), 0.0f);

	// Manual entry is the documented fallback, and on THIS machine it is the only
	// path to a number at all, because the read-back cannot run. It must work.
	//
	// It does NOT pass the typed value through, and the first version of this test
	// was wrong about that: it asserted 180 in and 180 out and failed with
	// "Expected 'a typed number is recorded' to be 180.000000, but it was
	// 100.000000". SubmitManualNits clamps through the same
	// ClampPaperWhiteNits policy the MEASURED path uses (GNNitCalibration.cpp:1221-1236)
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

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetPagesDoNotInheritMeasurements,
	"NightWithGrandpa.Calibration.Widget.PagesDoNotInheritMeasurements",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetPagesDoNotInheritMeasurements::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	// W99/RV11-M1. AdvanceToNextStep filed LastMeasuredNits under the page being
	// left but never cleared it, so a page with no measurement of its own filed the
	// PREVIOUS page's number under its own name: one 2-nit black-point reading
	// became the paper white, then the peak, and Apply reported it three times. The
	// code's own comment claimed the opposite. This test pins the contract in both
	// directions: what was measured is filed once, and what was skipped stays zero.
	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	Widget->EnsureTree();
	Widget->BeginCalibration();

	if (Widget->IsUsingHDRBranch())
	{
		// The assertions below name the SDR page roster, and this project's policy
		// gate (r.AllowHDR ReadOnly default 0) makes that branch the shipped one.
		// On an HDR-enabled build the same file/clear contract holds, but the page
		// names differ; that build does not exist on this machine.
		AddInfo(TEXT("HDR branch is selected, so the SDR page roster does not apply; "
					 "the file/clear contract is exercised by the widget code alone."));
		return true;
	}

	TestEqual(TEXT("the SDR branch starts on the black-point page"),
		static_cast<int32>(Widget->GetCurrentStep()),
		static_cast<int32>(EGNCalibStep::SDR_SetBlackPoint));

	// A real reading on page 1. SubmitManualNits clamps through ClampPaperWhiteNits,
	// so 180 becomes the 100-nit floor in a commandlet; either way it is > 0 and is
	// the number that must be filed EXACTLY once.
	Widget->SubmitManualNits(180.0f);
	const float FiledBlack = Widget->GetLastMeasuredNits();
	TestTrue(TEXT("page 1 has a reading to file"), FiledBlack > 0.0f);

	Widget->HandleNext();
	TestEqual(TEXT("turning the page files the reading under the black point"),
		Widget->GetMeasuredBlackNits(), FiledBlack);
	TestEqual(TEXT("and clears the number it just filed"),
		Widget->GetLastMeasuredNits(), 0.0f);
	TestFalse(TEXT("the manual marker is cleared with the number"),
		Widget->IsLastMeasurementManual());
	TestEqual(TEXT("the paper-white page the player skipped inherited nothing"),
		Widget->GetMeasuredPaperWhiteNits(), 0.0f);

	Widget->HandleNext();
	Widget->HandleNext();
	TestEqual(TEXT("the wizard reached the SDR verify page"),
		static_cast<int32>(Widget->GetCurrentStep()),
		static_cast<int32>(EGNCalibStep::SDR_Verify));
	TestEqual(TEXT("the peak page the player skipped inherited nothing either"),
		Widget->GetMeasuredPeakNits(), 0.0f);

	// W99/RV11-M4: the verify page must REPORT the three filed readings. It used to
	// show LastMeasuredNits like every other page, and MeasuredBlackNits had no
	// reader at all in C++ or Blueprint.
	if (!TestNotNull(TEXT("the widget tree exists"), Widget->WidgetTree.Get()))
	{
		return false;
	}
	UTextBlock* const Value = Cast<UTextBlock>(
		Widget->WidgetTree->FindWidget(TEXT("GNCalibValueText")));
	if (!TestNotNull(TEXT("the value label exists in the built tree"), Value))
	{
		return false;
	}
	const FString Report = Value->GetText().ToString();
	TestTrue(*FString::Printf(TEXT("the verify page names all three readings: '%s'"), *Report),
		Report.Contains(TEXT("black"))
		&& Report.Contains(TEXT("paper white"))
		&& Report.Contains(TEXT("peak")));
	TestTrue(*FString::Printf(TEXT("and marks the skipped pages as not measured: '%s'"), *Report),
		Report.Contains(TEXT("not measured")));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetManualEntryCommitsOnEnter,
	"NightWithGrandpa.Calibration.Widget.ManualEntryCommitsOnEnter",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetManualEntryCommitsOnEnter::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	// W99/RV11-M3: the entry box accepted a number and discarded it — nothing bound
	// OnTextCommitted, HandleManualSubmit had no caller, and the UseTyped enum
	// member never became a button. On a machine with no read-back, typing is the
	// ONLY path to a number, so this was the fallback being dead UI.
	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	Widget->EnsureTree();
	if (!TestNotNull(TEXT("the widget tree exists"), Widget->WidgetTree.Get()))
	{
		return false;
	}
	UEditableTextBox* const Entry = Cast<UEditableTextBox>(
		Widget->WidgetTree->FindWidget(TEXT("GNCalibManualEntry")));
	if (!TestNotNull(TEXT("the manual entry box exists in the built tree"), Entry))
	{
		return false;
	}

	// The wiring itself, before any value moves: this assertion is what fails on
	// the pre-fix tree, where the delegate had no binding at all.
	TestTrue(TEXT("the built entry has a commit handler bound"),
		Entry->OnTextCommitted.IsBound());

	Widget->BeginCalibration();
	Entry->SetText(FText::FromString(TEXT("180")));
	Widget->HandleManualTextCommitted(Entry->GetText(), ETextCommit::OnEnter);
	TestTrue(TEXT("Enter submits the typed number"), Widget->GetLastMeasuredNits() > 0.0f);
	TestTrue(TEXT("and it is marked as typed, never as measured"),
		Widget->IsLastMeasurementManual());

	const float AfterEnter = Widget->GetLastMeasuredNits();

	// Clearing the box is not a submission; Escape must not calibrate to 0.
	Entry->SetText(FText::FromString(TEXT("77")));
	Widget->HandleManualTextCommitted(Entry->GetText(), ETextCommit::OnCleared);
	TestEqual(TEXT("clearing the box leaves the number alone"),
		Widget->GetLastMeasuredNits(), AfterEnter);

	// A partial parse would silently calibrate to a value the player did not type.
	Entry->SetText(FText::FromString(TEXT("not a number")));
	Widget->HandleManualTextCommitted(Entry->GetText(), ETextCommit::OnEnter);
	TestEqual(TEXT("a non-numeric entry leaves the number alone"),
		Widget->GetLastMeasuredNits(), AfterEnter);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetFinishedSessionDoesNotRestart,
	"NightWithGrandpa.Calibration.Widget.FinishedSessionDoesNotRestart",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetFinishedSessionDoesNotRestart::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	// W99/RV11-M6. Every working setter called EnsureSessionStarted, which called
	// BeginCalibration whenever the session was inactive — and Apply/Cancel leave it
	// inactive on the SAME widget. A WBP slider that ticked after Apply therefore
	// reset the wizard to page 1 and discarded the reported result (HDR: took a new
	// pre-session snapshot, so Cancel could never return to the original state).
	UGNNitCalibrationWidget* Widget = Make(nullptr);
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	Widget->EnsureTree();
	Widget->BeginCalibration();

	int32 Advances = 0;
	while (Widget->GetCurrentStep() != EGNCalibStep::Done && Advances < 8)
	{
		Widget->HandleNext();
		++Advances;
	}
	if (!TestTrue(TEXT("the wizard reached Done in a bounded number of steps"), Advances < 8))
	{
		return false;
	}

	// Finish through Cancel: it restores the snapshot at the same values and takes
	// the SAME inactive+Done end state Apply does, without persisting anything (the
	// test has no world, and Apply would write the developer's Engine.ini).
	Widget->CancelCalibration();
	TestFalse(TEXT("Cancel ends the session"), Widget->IsCalibrationActive());
	TestEqual(TEXT("and leaves the widget on Done"),
		static_cast<int32>(Widget->GetCurrentStep()),
		static_cast<int32>(EGNCalibStep::Done));

	// Everything the Blueprint layer can call after Apply/Cancel. None of it may
	// re-open the session.
	Widget->SetWorkingExposureBiasEv(1.0f);
	Widget->SetWorkingOutputTransfer(1);
	Widget->SetWorkingPaperWhiteNits(150.0f);
	Widget->SetWorkingPeakNits(1200);
	Widget->SubmitManualNits(180.0f);
	const bool bMeasured = Widget->MeasurePatchNits(
		FVector2D(10.0f, 10.0f), FVector2D(8.0f, 8.0f));
	Widget->AdvanceToNextStep();

	TestFalse(TEXT("a measurement after the session finished refuses"), bMeasured);
	TestFalse(TEXT("no setter re-activated the session"), Widget->IsCalibrationActive());
	TestEqual(TEXT("no setter moved the wizard off Done"),
		static_cast<int32>(Widget->GetCurrentStep()),
		static_cast<int32>(EGNCalibStep::Done));
	TestEqual(TEXT("no setter produced a measurement"), Widget->GetLastMeasuredNits(), 0.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetApplyAndCancelCloseTheScreen,
	"NightWithGrandpa.Calibration.Widget.ApplyAndCancelCloseTheScreen",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetApplyAndCancelCloseTheScreen::RunTest(const FString& Parameters)
{
	using namespace GNCalibWidgetTestsPrivate;

	// W99/RV11-H5. Both contracts say "close" and neither function removed the
	// widget: Apply left a Done page where every control was inert, and the only
	// exit was Esc, which also closed the settings page behind the calibration.
	// Parent into a real panel first, so "closed" is observable — a widget that was
	// never parented has a null parent before the fix too, and the assertion would
	// be vacuous.
	//
	// ⚠ This fixture has no UGNMenuSystem, so NotifyClosed takes its
	// RemoveFromParent fallback. The menu-owned branch — calling the menu's
	// CloseNitsCalibration so its CalibrationWidget pointer is cleared and the row
	// can open a NEW screen later — is UNVERIFIED here and needs a PIE run.
	AddInfo(TEXT("no UGNMenuSystem in this fixture: only the fallback close is exercised"));

	UVerticalBox* const Host = NewObject<UVerticalBox>(GetTransientPackage());
	if (!TestNotNull(TEXT("a host panel could be constructed"), Host))
	{
		return false;
	}

	UGNNitCalibrationWidget* ApplyWidget = Make(nullptr);
	if (ApplyWidget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	ApplyWidget->EnsureTree();
	Host->AddChild(ApplyWidget);
	TestTrue(TEXT("the widget starts parented to the host"),
		ApplyWidget->GetParent() == Host);

	ApplyWidget->BeginCalibration();
	int32 Advances = 0;
	while (ApplyWidget->GetCurrentStep() != EGNCalibStep::Done && Advances < 8)
	{
		ApplyWidget->HandleNext();
		++Advances;
	}
	TestTrue(TEXT("the widget reached Done before Apply"), Advances < 8);

	if (ApplyWidget->IsUsingHDRBranch())
	{
		// The HDR commit path drives real swapchain state and is unreachable on this
		// project (r.AllowHDR ReadOnly default 0). The Cancel half below is
		// branch-independent; the Apply half is not exercised here.
		AddInfo(TEXT("HDR branch selected; the Apply half needs a real HDR panel."));
	}
	else
	{
		ApplyWidget->HandleApply();
		TestTrue(TEXT("Apply removes the screen from its parent"),
			ApplyWidget->GetParent() == nullptr);
		TestFalse(TEXT("and the session is over"), ApplyWidget->IsCalibrationActive());
	}

	UGNNitCalibrationWidget* CancelWidget = Make(nullptr);
	if (CancelWidget == nullptr)
	{
		AddError(TEXT("the second calibration widget could not be constructed"));
		return false;
	}
	CancelWidget->EnsureTree();
	Host->AddChild(CancelWidget);
	TestTrue(TEXT("the second widget starts parented to the host"),
		CancelWidget->GetParent() == Host);

	CancelWidget->BeginCalibration();
	CancelWidget->HandleCancel();
	TestTrue(TEXT("Cancel removes the screen from its parent"),
		CancelWidget->GetParent() == nullptr);
	TestFalse(TEXT("and the session is over"), CancelWidget->IsCalibrationActive());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
