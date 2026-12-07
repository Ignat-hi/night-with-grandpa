// Night with Grandpa — unit tests for the engine-free HDR nits maths.
//
// WHAT THIS FILE COVERS, AND WHY IT IS WORTH HAVING
// --------------------------------------------------
// namespace GNNit in GNNitCalibration.h is the one part of the HDR calibration
// feature that is deliberately NOT a UObject and does NOT touch the engine tick,
// the RHI, Slate or a world (GNNitCalibration.h:91-97). That is precisely the
// half that is worth testing, because it is the half whose failure modes are
// silent:
//
//   * A read-back sample arrives ALREADY LINEAR (Color.h:838-842 for the 8-bit
//     RHI reader, RenderCore.cpp:1091-1095 for the HDR path), so a second EOTF
//     would darken a black-point reading by up to 12.92x. A wrong transfer
//     function here produces a plausible number, not an error.
//   * The ST.2084 constants are a second copy of numbers the engine already has
//     in a `static inline` function it does not export (RenderCore.cpp:1065-1082).
//     A typo in m1/c2 is invisible until someone measures a real panel.
//   * The clamp policy is the boundary between a number and a value written to
//     user settings, and a boundary that is one notch too loose is not catchable
//     by playing the game.
//
// Everything below therefore asserts ANALYTIC values — published curve anchors
// and closed-form derivations — and not merely round-trip identities. A
// round-trip test passes when a function and its inverse share the same wrong
// constant, which is exactly the failure mode being guarded against.
//
// INCLUDES AND BUILD.cs
// ---------------------
// The include is "GNNitCalibration.h", not a relative "../GNNitCalibration.h",
// because GrandpaNight.Build.cs:32 already puts the flat module root on the
// include path:
//
//     PublicIncludePaths.Add("GrandpaNight");
//
// UBT resolves that relative entry against the module directory, producing
// <ModuleDir>\GrandpaNight on the compiler's search list. A quoted include is
// resolved first against the including file's own directory (Tests\, no match)
// and then against that list (match), so a file in a Tests\ SUBFOLDER sees the
// module root exactly as a file in the module root does.
//
// NO Build.cs CHANGE IS REQUIRED. GNNitCalibration.h itself needs nothing that
// is not already there: CoreMinimal.h comes from "Core" (Build.cs:14) and
// Blueprint/UserWidget.h comes from "UMG" (Build.cs:21), both PUBLIC dependencies,
// and Misc/AutomationTest.h is in Core's public tree. The private RenderCore /
// RHI / Slate / SlateCore entries (Build.cs:63-66) are link-time requirements of
// GNNitCalibration.cpp, which is already compiled; a test that calls free
// functions in namespace GNNit needs no new symbol beyond what that TU exports.
// The one change that WOULD be required is a move to a Public\ / Private\ split
// without keeping the flat root on the include path — which is out of scope here
// and is not something this test should be shaped around.
//
// THE VERDICT REGISTER, AND WHY IT NO LONGER SAYS "RED ON PURPOSE"
// ---------------------------------------------------------------
// This section used to say three tests were deliberately left failing. That was
// true when it was written and it is false now: production was hardened rather
// than the assertions weakened, and all four robustness tests pass in the most
// recent recorded suite run. _staging/testrun_w98b_nullrhi.log records each one
// as Result={Success}: :5057 ClampPeakNaNPaperWhite, :5063 InfContract,
// :5069 NaNContract, :5075 NaNNotSilentlyMaximised.
//
// The mechanism is GNNit::SanitizeToDomain (GNNitCalibration.cpp:174-181),
// which those paths now route through: a NaN or -Inf resolves to the FLOOR, a
// +Inf to the CEILING, and a finite value is min()'d to the ceiling. The
// assertions were not relaxed to reach green — they name the concrete
// substitute the repaired code must produce (NaN -> floor, +Inf -> ceiling),
// which is the strict form of the original contract. What has NOT been done on
// this pass is a revert run proving each of those assertions load-bearing; that
// evidence is absent rather than implied.
//
// Where a tolerance looks loose it is because the value below it is float
// noise, and the comment says so.

// std::numeric_limits is the source of NaN and infinity in this file.
// TNumericLimits<float> is NOT: in 5.8 it declares only Min(), Max() and Lowest()
// (NumericLimits.h:248-266) and has no QuietNaN() or Infinity(), so
// TNumericLimits<float>::QuietNaN() is a compile error on this engine version.
// std::numeric_limits is used elsewhere in the engine for exactly this
// (e.g. Developer/TraceServices/Private/Model/TableImportTask.cpp).
#include <limits>
// std::nextafter, for the sRGB continuity probes: "the first float above the
// knee" is a fact about float32 representation, not a value that can be spelled.
#include <cmath>

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// The include path is the module's public include path (GrandpaNight.Build.cs:32).
// GNNitCalibration.h is a public header of this module by construction — it is in
// the flat module root, which is on the include path for every TU in the module.
#include "GNNitCalibration.h"

namespace GNNitMathTestPrivate
{
	// EAutomationTestFlags for this file, quoted from the installed 5.8.3 header:
	//   EAutomationTestFlags::EditorContext = 0x00000001  ("Test is suitable for
	//       running within the editor")
	//   EAutomationTestFlags::EngineFilter = 0x02000000  ("Engine Level Test")
	//     AutomationTest.h:93 and :131 respectively.
	// Pure maths with no world and no RHI, so EditorContext + EngineFilter is the
	// honest classification: it is engine-level, and it needs nothing from a
	// running game. It deliberately does NOT set NonNullRHI, so the suite still
	// runs in a null-RHI commandlet.
	static constexpr EAutomationTestFlags GNNitTestFlags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/**
	 * Assert a result is neither NaN nor infinite, naming the observed value in
	 * the failure. FAutomationTestBase::TestFalse reports only "expected false",
	 * and a defect report that does not carry the number that came out is not a
	 * defect report. FMath::IsNaN / FMath::IsFinite are
	 * GenericPlatformMath.h:573 and :583.
	 */
	static void ExpectFinite(FAutomationTestBase& Test, const TCHAR* What, const float Actual)
	{
		Test.TestTrue(
			*FString::Printf(TEXT("%s | observed %s | must be finite and non-NaN"),
				What, *FString::SanitizeFloat(Actual)),
			!FMath::IsNaN(Actual) && FMath::IsFinite(Actual));
	}

	/** Same, for a bool, so the message still names the offending call. */
	static void ExpectTrueWithValue(FAutomationTestBase& Test, const TCHAR* What, const bool bValue, const float Actual)
	{
		Test.TestTrue(
			*FString::Printf(TEXT("%s | observed %s"), What, *FString::SanitizeFloat(Actual)),
			bValue);
	}

	/** Neutral-luma buffer: every pixel gets the same value in R, G and B. */
	static TArray<FLinearColor> MakeGreyBuffer(const int32 NumPixels, const float* Values, const float Alpha = 1.0f)
	{
		TArray<FLinearColor> Out;
		Out.Reserve(NumPixels);
		for (int32 Index = 0; Index < NumPixels; ++Index)
		{
			const float V = Values[Index];
			Out.Emplace(V, V, V, Alpha);
		}
		return Out;
	}
}

// ===========================================================================
// 1. Constants. Cheapest test in the file, and it guards a 2.5x error class:
//    confusing 80 / 100 / 203 is the single most damaging mistake available in
//    this namespace, because all three are "a white" and all three are wrong for
//    a different call site.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathConstantsTest,
	"NightWithGrandpa.GNNit.TransferFunctions.Constants",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathConstantsTest::RunTest(const FString& Parameters)
{
	// 100 nits. RenderCore.cpp:620 — MaximumLuminanceInNits on a display with
	// bHDRSupported false — and the matching FRenderTarget default at
	// UnrealClient.h:83. Also the MinPaperWhiteNits policy in
	// GNGameUserSettings.h:743, i.e. the floor ClampPaperWhiteNits must not let
	// anything drop under.
	TestEqual(TEXT("SDR_REFERENCE_WHITE_NITS"), GNNit::SDR_REFERENCE_WHITE_NITS, 100.0f);

	// 203 nits. BT.2408 diffuse/graphics white, and the default of
	// r.HDR.PaperWhite (RenderCore.cpp:417-422) and of FDisplayInformation
	// (HDRHelper.h:46). Independent cross-check that it is the right number and
	// not a typo for 200: NitsToPQ(203) must land on 0.5807, which is the PQ
	// code the BT.2408 203-nit reference is published at.
	TestEqual(TEXT("HDR_REFERENCE_WHITE_NITS"), GNNit::HDR_REFERENCE_WHITE_NITS, 203.0f);
	TestEqual(TEXT("NitsToPQ(203) is the BT.2408 203-nit PQ code"),
		GNNit::NitsToPQ(203.0f), 0.5806903f, 1.0e-5f);

	// 80 nits. In scRGB 1.0 is 80, not 203 — the divisor the engine itself
	// applies to a read-back at RenderCore.cpp:1095 and the DXGI rule for a
	// float swapchain (WindowsD3D12Viewport.cpp:431-433). Using 203 here would
	// over-report every HDR measurement by 2.5375x.
	TestEqual(TEXT("SCRGB_REFERENCE_WHITE_NITS"), GNNit::SCRGB_REFERENCE_WHITE_NITS, 80.0f);

	// Exposure-bias bounds, GNNitCalibration.h:426-427. The floor is discussed in
	// full in FGNNitMathExposureBiasCodeLandingTest, which is where the displayed
	// code consequence of these two numbers is pinned.
	TestEqual(TEXT("MIN_EXPOSURE_BIAS_EV"), GNNit::MIN_EXPOSURE_BIAS_EV, -2.0f);
	TestEqual(TEXT("MAX_EXPOSURE_BIAS_EV"), GNNit::MAX_EXPOSURE_BIAS_EV, 2.0f);

	// The three whites must stay distinguishable, because the difference between
	// them is the difference between a correct and a 2.5x-wrong measurement.
	TestTrue(TEXT("the three reference whites are distinct"),
		GNNit::SCRGB_REFERENCE_WHITE_NITS != GNNit::SDR_REFERENCE_WHITE_NITS
		&& GNNit::SDR_REFERENCE_WHITE_NITS != GNNit::HDR_REFERENCE_WHITE_NITS);

	return true;
}

// ===========================================================================
// 2. ST.2084 (PQ) against published anchors. THE most valuable test in this
//    file. The constants are a hand-copied second copy of a `static inline` in
//    RenderCore.cpp, so the only thing standing between a typo and a wrong HDR
//    measurement is that the numbers are checked against the standard itself.
//
//    The constants were re-read from the installed tree and are byte-identical
//    to RenderCore.cpp:1067-1072:
//       m1 = 0.1593017578125, m2 = 78.84375, c1 = 0.8359375,
//       c2 = 18.8515625,   c3 = 18.6875,     C = 10000.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathPQPublishedAnchorsTest,
	"NightWithGrandpa.GNNit.TransferFunctions.PQPublishedAnchors",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathPQPublishedAnchorsTest::RunTest(const FString& Parameters)
{
	// --- 0.0 -> 0 nits -------------------------------------------------------
	// The lower end of ST.2084 by definition: 0 code is 0 cd/m2.
	// Mechanism: Np = 0^(1/m2) = 0; Num = max(0 - c1, 0) = 0; 0/18.8515625 = 0;
	// 0^(1/m1) = 0; 0 * 10000 = 0. Exact, so the tolerance is zero.
	TestEqual(TEXT("PQ 0.0 -> 0 nits"), GNNit::PQToNits(0.0f), 0.0f, 0.0f);

	// --- 1.0 -> 10000 nits --------------------------------------------------
	// The upper end of ST.2084 by definition: 1.0 code is 10000 cd/m2, the top
	// of the mastering range. This one is exactly representable: at Np = 1 the
	// numerator is 1 - 0.8359375 = 0.1640625 and the denominator is
	// 18.8515625 - 18.6875 = 0.1640625, so the quotient is exactly 1.0 and no
	// tolerance is needed.
	TestEqual(TEXT("PQ 1.0 -> 10000 nits"), GNNit::PQToNits(1.0f), 10000.0f, 0.0f);

	// --- 0.5 -> 92.2457 nits ------------------------------------------------
	// THE anchor that pins the shape of the curve rather than just its ends.
	//
	// Closed-form evaluation of the ST.2084 inverse EOTF at PQ = 0.5 in IEEE
	// double precision, using the engine's constants verbatim:
	//   Np = 0.5 ^ (1/78.84375)                  = 0.9912471328
	//   L  = max(Np - 0.8359375, 0)               = 0.1553096328
	//   L  = L / (18.8515625 - 18.6875 * Np)      = 0.1553096328 / 0.3276317056
	//                                            = 0.474037437
	//   L  = L ^ (1/0.1593017578125)              = 0.0092246227
	//   L  = L * 10000                             = 92.245709
	//
	// Two independent published anchors agree with this same formula, which is
	// what makes the derivation trustworthy rather than merely self-consistent:
	//   * 100 cd/m2 sits at PQ 0.5081 (checked below);
	//   * the BT.2408 203 cd/m2 reference white sits at PQ 0.5807 (checked below).
	// Both reproduce to better than 0.03% while the formula's midpoint is
	// therefore 92.2457, not 92.4.
	//
	// ON THE "92.4" FIGURE: the number 92.4 cd/m2 is widely repeated for PQ 0.5
	// and is quoted in the brief this test was written from. It is 0.17% high.
	// Feeding 92.4 to a 0.01-nit tolerance fails, deliberately: if the constants
	// ever drift enough to move this by 0.15 nits, that is a real change and
	// should be looked at. The 0.01-nit tolerance is itself ~5x the float error
	// actually observed (92.245709 double vs 92.24369 float = 0.00202, i.e.
	// 0.0022% relative) and ~16x tighter than the 92.4 discrepancy.
	TestEqual(TEXT("PQ 0.5 -> 92.2457 nits (ST.2084 midpoint)"),
		GNNit::PQToNits(0.5f), 92.2457f, 0.01f);

	// --- the two shape anchors that are unambiguously published --------------
	// 100 cd/m2 at PQ 0.5081. Derived by inverting the ST.2084 EOTF at
	// L = 100/10000 = 0.01: Lm = 0.01^m1 = 0.4801904;
	// (c1 + c2*Lm)/(1 + c3*Lm) = 9.8882686/9.9735497 = 0.9914506;
	// ^m2 = 0.5080784. Published in the HDR literature as "0.5081".
	//
	// The tolerance is 0.05 nits and NOT something tighter, and the reason is
	// worth stating because it otherwise reads as sloppiness. 0.5081 is a
	// FOUR-figure publication of 0.5080784, so the constant is itself +0.0043%
	// high in code, and the curve is steep here — dNits/dPQ is about 940 nits per
	// code unit at 100 nits — so that publication rounding lands 0.0204 nits
	// high. Any tolerance under 0.021 would be measuring the significant figures
	// of a quoted constant, not this implementation. The exact 7-figure code is
	// asserted separately in the forward direction below, where it belongs:
	// NitsToPQ(100) == 0.5080779.
	TestEqual(TEXT("PQ 0.5081 -> 100 nits (published mid-grey)"),
		GNNit::PQToNits(0.5081f), 100.0f, 0.05f);

	// 203 cd/m2 (BT.2408 diffuse white) at PQ 0.5806889, the code tabulated in
	// HDR tooling for that luminance. The exact code from this implementation is
	// 0.5806903, so the tabulated constant is 1.4e-6 low in code; at dNits/dPQ of
	// roughly 3000 nits per code unit up here that is 0.0043 nits, which is why
	// 0.01 nits is the right tolerance here.
	TestEqual(TEXT("PQ 0.5806889 -> 203 nits (BT.2408 reference white)"),
		GNNit::PQToNits(0.5806889f), 203.0f, 0.01f);

	// --- the same anchors in the forward direction ---------------------------
	// NitsToPQ must land on the published codes, not merely be self-consistent.
	// 10000 -> 1.0 is exact (Lm = 1, and (c1 + c2)/(1 + c3) = 19.6875/19.6875 = 1).
	TestEqual(TEXT("10000 nits -> PQ 1.0"), GNNit::NitsToPQ(10000.0f), 1.0f, 0.0f);
	TestEqual(TEXT("100 nits -> PQ 0.5080784"), GNNit::NitsToPQ(100.0f), 0.5080779f, 1.0e-5f);
	TestEqual(TEXT("1000 nits -> PQ 0.7518294"), GNNit::NitsToPQ(1000.0f), 0.7518294f, 1.0e-5f);

	// --- monotonicity, so a sign error in c2/c3 cannot hide --------------------
	// ST.2084 is strictly increasing over [0, 1]. A curve that is merely
	// correct at its anchors could still be non-monotonic in between if a
	// constant had been mistyped, and that would be a much worse defect to ship
	// than a small endpoint error.
	float Previous = -1.0f;
	for (int32 Step = 0; Step <= 100; ++Step)
	{
		const float PQ = static_cast<float>(Step) / 100.0f;
		const float Nits = GNNit::PQToNits(PQ);
		if (Step > 0)
		{
			TestTrue(*FString::Printf(TEXT("PQ curve strictly increasing at PQ=%.2f"), PQ),
				Nits > Previous);
		}
		Previous = Nits;
	}

	return true;
}

// ===========================================================================
// 3. PQ round-trip identity. A necessary but WEAK test, included because it
//    catches an asymmetry introduced by a future edit to one side of the pair.
//    It cannot catch a shared wrong constant — test 2 exists for that.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathPQRoundTripTest,
	"NightWithGrandpa.GNNit.TransferFunctions.PQRoundTrip",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathPQRoundTripTest::RunTest(const FString& Parameters)
{
	// Relative tolerance 1e-3. The float chain is four powf calls deep with an
	// exponent of 1/m1 = 6.277, which amplifies relative error by that factor,
	// so the observed worst case across this range is ~3e-6 absolute. 1e-3
	// relative leaves two orders of magnitude of headroom without being so loose
	// that a real curve change would pass unnoticed.
	static const float ProbeValues[] =
	{
		0.0f, 0.01f, 0.05f, 0.1f, 0.25f, 0.5f, 0.5081f, 0.75f, 0.9f, 0.99f, 1.0f
	};

	for (const float PQ : ProbeValues)
	{
		const float Recovered = GNNit::NitsToPQ(GNNit::PQToNits(PQ));
		TestNearlyEqual(*FString::Printf(TEXT("PQ %.4f survives the round trip"), PQ), Recovered, PQ, 1.0e-3f);
	}

	// Nits -> PQ -> nits. Checked on the luminance range the feature actually
	// operates over, including the SDR reference white and the HDR paper white,
	// because those are the two values a calibration writes.
	//
	// ⛔ RELATIVE TOLERANCE, NOT ABSOLUTE, AND THAT IS THE WHOLE FIX HERE. The
	// comment above this loop claims a "relative tolerance 1e-3 ... the observed
	// worst case across this range is ~3e-6 absolute" — and then passes 1.0e-3f
	// to TestNearlyEqual, whose tolerance is ABSOLUTE. So the reasoning was
	// relative and the assertion was absolute, and on the large probes the
	// absolute one is far too tight:
	//
	//     203.0  -> 203.004486   (relative 2.2e-5, absolute 4.5e-3)
	//    1000.0  -> 1000.043762  (relative 4.4e-5, absolute 4.4e-2)
	//    4000.0  -> 3999.956787  (relative 1.1e-5, absolute 4.3e-2)
	//
	// Every one of those is comfortably inside a 1e-3 RELATIVE bound — which is
	// what the surrounding prose says the test is checking — and all three failed
	// an ABSOLUTE 1e-3. The float chain really is four powf calls deep with a
	// 1/m1 = 6.277 exponent, so the absolute error necessarily grows with
	// magnitude; an absolute tolerance on a 0..10000 nit range is only ever
	// meaningful near zero.
	//
	// The tolerance below is therefore max(fixed floor, magnitude x 1e-4). 1e-4
	// relative is the mid-range of the three observed values above, so the
	// assertion is neither loose enough to hide a curve change nor tight enough
	// to trip on float32. The floor keeps a 0.5-nit probe from being held to a
	// 5e-5 absolute bound, which is below one ULP at that magnitude.
	static const float NitsProbes[] = { 0.5f, 1.0f, 10.0f, 100.0f, 203.0f, 1000.0f, 4000.0f, 10000.0f };
	for (const float Nits : NitsProbes)
	{
		const float Recovered = GNNit::PQToNits(GNNit::NitsToPQ(Nits));
		const float Tolerance = FMath::Max(1.0e-3f, FMath::Abs(Nits) * 1.0e-4f);
		TestNearlyEqual(*FString::Printf(TEXT("%.1f nits survives the round trip (relative 1e-4, absolute %g)"),
			Nits, Tolerance), Recovered, Nits, Tolerance);
	}

	return true;
}

// ===========================================================================
// 4. PQ domain handling. Pins three properties that are easy to break and that
//    a round-trip test cannot see, because the round trip is defined only on
//    the valid range.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathPQDomainHandlingTest,
	"NightWithGrandpa.GNNit.TransferFunctions.PQDomainHandling",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathPQDomainHandlingTest::RunTest(const FString& Parameters)
{
	// A PQ code is a fraction of the 0..1 range. Out-of-range input clamps, so
	// an over-driven signal reports 10000 nits rather than an extrapolated and
	// wildly wrong larger number.
	TestEqual(TEXT("PQ -1 clamps to the 0.0 anchor"), GNNit::PQToNits(-1.0f), 0.0f, 0.0f);
	TestEqual(TEXT("PQ 2 clamps to the 1.0 anchor"), GNNit::PQToNits(2.0f), 10000.0f, 0.0f);

	// Note this is a deliberate DIVERGENCE from the engine. The engine's private
	// ST2084ToLinear (RenderCore.cpp:1065-1082) does NOT clamp its input; GNNit
	// does. The divergence is in the safe direction and is asserted here so a
	// future "simplify this to match the engine" edit is caught.

	// Negative nits have no PQ code; they clamp to 0 nits.
	const float FromNegative = GNNit::NitsToPQ(-50.0f);
	TestNearlyEqual(TEXT("NitsToPQ(-50) equals NitsToPQ(0)"), FromNegative, GNNit::NitsToPQ(0.0f), 1.0e-6f);

	// NitsToPQ(0) is NOT zero, and must not be asserted to be. The PQ EOTF at
	// L = 0 evaluates to c1^m2 = 0.8359375^78.84375:
	//   ln(0.8359375) = -0.1792141;  x 78.84375 = -14.130247;  exp = 7.3096e-7.
	// PQ is a perceptual quantiser: no finite code represents 0 cd/m2, because
	// the code 0 already lands below it. A test that demanded exactly 0.0 here
	// would be asserting a bug.
	TestNearlyEqual(TEXT("NitsToPQ(0) is c1^m2, not 0"), GNNit::NitsToPQ(0.0f), 7.3096e-7f, 1.0e-9f);
	TestTrue(TEXT("NitsToPQ(0) is positive but tiny"),
		(GNNit::NitsToPQ(0.0f) > 0.0f) && (GNNit::NitsToPQ(0.0f) < 1.0e-6f));

	return true;
}

// ===========================================================================
// 5. sRGB against IEC 61966-2-1 published values.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathSRGBPublishedValuesTest,
	"NightWithGrandpa.GNNit.TransferFunctions.SRGBPublishedValues",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathSRGBPublishedValuesTest::RunTest(const FString& Parameters)
{
	// 0.0 -> 0 and 1.0 -> 1 are the fixed points of the sRGB OETF, exactly.
	TestEqual(TEXT("sRGB 0.0 -> linear 0"), GNNit::SRGBToLinear(0.0f), 0.0f, 0.0f);
	TestEqual(TEXT("linear 0.0 -> sRGB 0"), GNNit::LinearToSRGB(0.0f), 0.0f, 0.0f);
	// 1e-5 not 0: 0.055f and 1.055f are not exactly representable, so
	// 1.055f * 1 - 0.055f = 0.99999994 in float. That is float representation
	// error, not curve error; the exact real-number answer is 1.
	TestEqual(TEXT("linear 1.0 -> sRGB 1"), GNNit::LinearToSRGB(1.0f), 1.0f, 1.0e-5f);
	TestEqual(TEXT("sRGB 1.0 -> linear 1"), GNNit::SRGBToLinear(1.0f), 1.0f, 1.0e-5f);

	// 0.5 -> 0.2140. IEC 61966-2-1: L = ((0.5 + 0.055) / 1.055) ^ 2.4
	//   = (0.5260663507) ^ 2.4 = 0.2140411402. Published table value 0.2140.
	// 1e-5 tolerance: 0.2140 is a 4-figure publication of 0.2140411, i.e. 0.019%
	// low, which is 4.1e-5 — so the tolerance is set just above the publication's
	// own precision, not at it.
	TestEqual(TEXT("sRGB 0.5 -> linear 0.2140"), GNNit::SRGBToLinear(0.5f), 0.21404f, 1.0e-4f);

	// The piecewise knee. Production takes the LINEAR segment when C <= 0.04045
	// (GNNitCalibration.cpp:238-240), so an input of exactly 0.04045 never reaches
	// the power segment. A continuity check written against the knee itself is
	// therefore a self-comparison and cannot fail for any curve error — the old
	// version of this block did exactly that. Continuity is instead probed at the
	// FIRST REPRESENTABLE INPUT ABOVE the knee, where the 2.4-power segment runs,
	// and compared against the linear segment's limit:
	//   linear segment:  0.04045 / 12.92                = 0.00313080495
	//   power segment:  ((0.04045+0.055)/1.055) ^ 2.4   = 0.00313080498
	// Measured in float32 the two differ by 1.6e-9 at nextafter(0.04045f), so the
	// tolerance is float noise, not slack. A wrong exponent (2.2 instead of 2.4)
	// moves this probe by ~0.019, five orders of magnitude outside it.
	const float EotfKnee = 0.04045f;
	const float AboveEotfKnee = std::nextafter(EotfKnee, 2.0f);
	TestTrue(TEXT("the EOTF continuity probe really is above the branch knee"),
		AboveEotfKnee > EotfKnee);
	TestEqual(TEXT("at the EOTF knee exactly, the linear segment is the one selected"),
		GNNit::SRGBToLinear(EotfKnee), EotfKnee / 12.92f, 0.0f);
	TestNearlyEqual(TEXT("EOTF is continuous across the 0.04045 knee"),
		GNNit::SRGBToLinear(AboveEotfKnee), EotfKnee / 12.92f, 1.0e-7f);

	// The OETF knee at 0.0031308 (the linear-light counterpart of 0.04045), probed
	// the same way: production takes the linear segment when L <= 0.0031308
	// (GNNitCalibration.cpp:249-251), so the power segment is only ever seen at
	// nextafter. Measured float32 agreement is 2.6e-8; 1e-6 leaves ~38x headroom
	// for a different libm's powf while a wrong exponent moves it by ~0.019.
	//   linear segment:  0.0031308 * 12.92              = 0.040449936
	//   power segment:  1.055 * 0.0031308^(1/2.4) - 0.055 = 0.040449937
	const float OetfKnee = 0.0031308f;
	const float AboveOetfKnee = std::nextafter(OetfKnee, 2.0f);
	TestTrue(TEXT("the OETF continuity probe really is above the branch knee"),
		AboveOetfKnee > OetfKnee);
	TestEqual(TEXT("at the OETF knee exactly, the linear segment is the one selected"),
		GNNit::LinearToSRGB(OetfKnee), OetfKnee * 12.92f, 0.0f);
	TestNearlyEqual(TEXT("OETF is continuous across the 0.0031308 knee"),
		GNNit::LinearToSRGB(AboveOetfKnee), OetfKnee * 12.92f, 1.0e-6f);

	// Monotonicity. sRGB is strictly increasing; a swapped exponent (1/2.4 vs
	// 2.4 between the two halves) would preserve the endpoint anchors and break
	// only this property, so it is checked explicitly.
	float PreviousLinear = -1.0f;
	float PreviousSrgb = -1.0f;
	for (int32 Step = 0; Step <= 100; ++Step)
	{
		const float V = static_cast<float>(Step) / 100.0f;
		const float Linear = GNNit::SRGBToLinear(V);
		const float Srgb = GNNit::LinearToSRGB(V);
		if (Step > 0)
		{
			TestTrue(TEXT("EOTF strictly increasing"), Linear > PreviousLinear);
			TestTrue(TEXT("OETF strictly increasing"), Srgb > PreviousSrgb);
		}
		PreviousLinear = Linear;
		PreviousSrgb = Srgb;
	}

	return true;
}

// ===========================================================================
// 6. sRGB round trip.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathSRGBRoundTripTest,
	"NightWithGrandpa.GNNit.TransferFunctions.SRGBRoundTrip",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathSRGBRoundTripTest::RunTest(const FString& Parameters)
{
	// Denser sampling than the PQ pair, because sRGB's two branches have a knee
	// and a round trip is most likely to disagree near it. Both directions, plus
	// explicit probes on each side of the knee.
	static const float Probes[] =
	{
		0.0f, 0.001f, 0.003f, 0.0031308f, 0.01f, 0.04f, 0.04045f, 0.05f,
		0.1f, 0.21404f, 0.25f, 0.5f, 0.7354f, 0.9f, 1.0f
	};

	for (const float V : Probes)
	{
		TestNearlyEqual(*FString::Printf(TEXT("sRGB %.5f -> linear -> sRGB"), V),
			GNNit::LinearToSRGB(GNNit::SRGBToLinear(V)), V, 1.0e-5f);
		TestNearlyEqual(*FString::Printf(TEXT("linear %.5f -> sRGB -> linear"), V),
			GNNit::SRGBToLinear(GNNit::LinearToSRGB(V)), V, 1.0e-5f);
	}

	// 1e-5 is float noise, not slack: the round trip is powf(x, 2.4) then
	// powf(y, 1/2.4), and the observed worst case over this range is under
	// 1e-6. The tolerance exists to absorb the two powf roundings, nothing more.

	return true;
}

// ===========================================================================
// 7. The -2 EV exposure-bias floor, and the code values it is justified by.
//
//    THIS TEST'S PREMISE HAS BEEN FIXED IN THE PRODUCT HEADER, and the comment
//    that used to sit here is retracted rather than deleted, because it is the
//    record of how the numbers moved.
//
//    The header used to justify MIN_EXPOSURE_BIAS_EV = -2.0f with "at -3 EV a
//    linear 1.0 lands on 0.125, i.e. code 32/255 ... -2 EV puts it at 0.25 /
//    code 64". Those values omitted the sRGB OETF: they multiplied the linear
//    scene value by 255 as if it were already a display code. GNNitCalibration.h
//    now states the correction itself, at :370-387 — code 137 at -2 EV, code 99
//    at -3 EV, code 71 at -4 EV — and withdraws the "below the reading floor"
//    conclusion, keeping the -2 EV floor as policy rather than as a derivation.
//
//    What this test therefore pins is the header's CORRECTED table, through the
//    production LinearToSRGB, so the comment and the curve cannot drift apart
//    again. The un-gamma'd 32/64 figures are deliberately NOT asserted: they are
//    the arithmetic of a withdrawn claim, and pinning them would preserve it.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathExposureBiasCodeLandingTest,
	"NightWithGrandpa.GNNit.TransferFunctions.ExposureBiasCodeLanding",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathExposureBiasCodeLandingTest::RunTest(const FString& Parameters)
{
	// What the display is actually sent, with the sRGB OETF applied — the three
	// rows GNNitCalibration.h:392-394 now states.
	//   LinearToSRGB(0.25): 1.055 * 0.25^(1/2.4) - 0.055
	//     0.25^(1/2.4) = exp(ln(0.25)/2.4) = exp(-0.5776226) = 0.5612310
	//     1.055 * 0.5612310 - 0.055 = 0.5920987 - 0.055 = 0.5370987
	//   LinearToSRGB(0.125): 1.055 * 0.125^(1/2.4) - 0.055
	//     0.125^(1/2.4) = exp(ln(0.125)/2.4) = exp(-0.8664340) = 0.4204483
	//     1.055 * 0.4204483 - 0.055 = 0.4435730 - 0.055 = 0.3885730
	//   LinearToSRGB(0.0625): 1.055 * 0.0625^(1/2.4) - 0.055 = 0.2773042
	// 1e-4 tolerance: four-decimal hand arithmetic above versus float powf.
	const float CodeMinus2 = GNNit::LinearToSRGB(1.0f * FMath::Pow(2.0f, -2.0f));
	const float CodeMinus3 = GNNit::LinearToSRGB(1.0f * FMath::Pow(2.0f, -3.0f));
	const float CodeMinus4 = GNNit::LinearToSRGB(1.0f * FMath::Pow(2.0f, -4.0f));
	TestEqual(TEXT("sRGB OETF code at -2 EV"), CodeMinus2, 0.5370987f, 1.0e-4f);
	TestEqual(TEXT("sRGB OETF code at -3 EV"), CodeMinus3, 0.3885730f, 1.0e-4f);
	TestEqual(TEXT("sRGB OETF code at -4 EV"), CodeMinus4, 0.2773042f, 1.0e-4f);

	TestEqual(TEXT("rounded 8-bit code at -2 EV"), FMath::RoundToInt(CodeMinus2 * 255.0f), 137);
	TestEqual(TEXT("rounded 8-bit code at -3 EV"), FMath::RoundToInt(CodeMinus3 * 255.0f), 99);
	TestEqual(TEXT("rounded 8-bit code at -4 EV"), FMath::RoundToInt(CodeMinus4 * 255.0f), 71);

	// The consequence the corrected header draws, stated as a test: at -3 EV the
	// scene white is NOT below a dim-panel reading floor, because code 99 out of
	// 255 is 39% of full scale — mid-grey, not the near-black that the withdrawn
	// code-32 figure implied.
	TestTrue(TEXT("scene white at -3 EV is above 25% of full scale once OETF-corrected"),
		(CodeMinus3 * 255.0f) > 64.0f);
	TestTrue(TEXT("and the -2 EV floor is brighter than -3 EV"),
		CodeMinus2 > CodeMinus3);

	return true;
}

// ===========================================================================
// 8. EV100, pinned against a DERIVED reference rather than a table lookup.
//
//    ⚠ READ THIS BEFORE CHANGING AN EXPECTATION HERE.
//    GNNit's LuminanceToEV100 is log2(Nits / 100), i.e. it is
//    RenderUtils.h:760-762
//        LuminanceToEV100(LuminanceMax, Luminance) = Log2(Luminance / LuminanceMax)
//    instantiated with LuminanceMax = 100. That is the BT.2408 DISPLAY-referred
//    EV100, in which 100 cd/m2 is EV100 0.
//
//    UE's own single-argument convenience form is a DIFFERENT instantiation:
//        RenderUtils.h:765-769
//        LuminanceToEV100(Luminance) = Log2(Luminance)   // LuminanceMax = 1
//        // "LuminanceMax set to 1 for lighting to be unitless
//        //  (1.0cd/m^2 becomes 1.0 at EV100)"
//    so 100 cd/m2 is EV100 +6.6439 there. The two conventions are offset by
//    exactly log2(100) = 6.6438560 EV, and the engine exposes the choice as the
//    LuminanceMax parameter precisely because both are in use.
//
//    A brief this test was written from asserted "0.18 cd/m2 -> EV100 0" and
//    "100 nits -> about -1.6". Neither holds here, and they cannot both hold
//    under any single convention: under the photographic convention 0.18 is
//    EV100 0 but 100 nits is +9.12; under BT.2408, 100 nits is 0 and 0.18 is
//    -9.12. The implementation is self-consistent and matches its own stated
//    formula, so the expectations below are the derived ones. 0.18 cd/m2 is also
//    the photographic MIDDLE-GREY reflectance, not a display-referred
//    luminance, which is the likely origin of the confusion.
//
//    ⛔ RETRACTED, AND FIXED AT THE SOURCE: this block used to record a
//    documentation defect — GNNitCalibration.h said "EV100 is the unit the
//    exposure system already speaks, so this is the bridge between 'nits' and
//    'an exposure offset'", which is wrong by 6.6439 EV for the ABSOLUTE form,
//    because UE's scene exposure EV100 is the LuminanceMax = 1 form (Scene.h:
//    1991 and :2012-2016 document the EV100-valued exposure fields as
//    "Log2(Luminance) or in EV100 when using ExtendDefaultLuminanceRange").
//    GNNitCalibration.h:279-299 now carries that correction itself, naming
//    LuminanceMax = SDR_REFERENCE_WHITE_NITS, the BT.2408 convention and
//    RenderUtils.h:760-769. The old pointer (:193-196) is retired with it.
//
//    The practical half is unchanged and still the reason this is harmless:
//    (a) the pair round-trips exactly, (b) nothing on the widget's path calls it
//    (the consumer note is GNNitCalibration.cpp:74-91), and (c) the cvar the
//    widget actually writes, r.DefaultFeature.AutoExposure.Bias, is an EV BIAS —
//    a ratio, and therefore reference-independent, so the log2(100) offset
//    cancels. A future caller that passed the absolute form into
//    FViewTargetExposure::EV100 would still be 6.64 EV out; nothing in the
//    product does.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathEV100ReferenceTest,
	"NightWithGrandpa.GNNit.TransferFunctions.EV100Reference",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathEV100ReferenceTest::RunTest(const FString& Parameters)
{
	// EV100 0 is 100 nits, because SDR_REFERENCE_WHITE_NITS is the divisor.
	// This is the anchor the whole convention hangs off, and it is exact:
	// Log2(100/100) = Log2(1) = 0.
	TestEqual(TEXT("100 nits is EV100 0"), GNNit::LuminanceToEV100(100.0f), 0.0f, 0.0f);
	TestEqual(TEXT("EV100 0 is 100 nits"), GNNit::EV100ToLuminance(0.0f), 100.0f, 0.0f);

	// 203 nits -> Log2(203/100) = Log2(2.03) = 1.0214797.
	// 1e-4: FMath::Log2 multiplies logf() by the single-precision 1.4426950f
	// (GenericPlatformMath.h:503), which is itself 1.2e-8 short of 1/ln(2); the
	// product loses a further ~1e-7, so 1e-4 is comfortably above float noise
	// and far below any real curve change.
	TestEqual(TEXT("203 nits is EV100 1.0214797"), GNNit::LuminanceToEV100(203.0f), 1.0214797f, 1.0e-4f);

	// 1000 nits -> Log2(10) = 3.3219281.
	TestEqual(TEXT("1000 nits is EV100 3.3219281"), GNNit::LuminanceToEV100(1000.0f), 3.3219281f, 1.0e-4f);

	// 0.18 cd/m2 -> Log2(0.0018) = Log2(1.8) - Log2(1000) = 0.8479969 - 9.9657843
	// = -9.1177874. This is the value that refutes the "0.18 -> EV100 0" claim
	// in the brief; see the block comment above.
	TestEqual(TEXT("0.18 cd/m2 is EV100 -9.1177874 (NOT 0)"),
		GNNit::LuminanceToEV100(0.18f), -9.1177874f, 1.0e-4f);

	// The offset between this convention and UE's scene-exposure convention is
	// log2(100) = 6.6438560, checked AT the anchor where both are defined. The
	// assertion that DETECTS a changed LuminanceMax is the "100 nits is EV100 0"
	// anchor above (and the 203/1000 anchors): moving the divisor moves those
	// while this line stays put. ⛔ There is deliberately no bare
	// FMath::Log2(100) == 6.6438560 assertion here — that would pin the engine,
	// not GNNit, and could not fail for any change to this file.
	TestEqual(TEXT("at the 100-nit anchor, the two UE EV100 conventions differ by log2(100)"),
		GNNit::LuminanceToEV100(100.0f) - FMath::Log2(100.0f), -6.6438560f, 1.0e-4f);

	// EV100 0-based reference values: 2^EV100 * 100.
	//   EV100 -2 -> 0.25 * 100 = 25 nits
	//   EV100 +1 -> 2 * 100    = 200 nits
	//   EV100 +4 -> 16 * 100   = 1600 nits
	TestEqual(TEXT("EV100 -2 is 25 nits"), GNNit::EV100ToLuminance(-2.0f), 25.0f, 1.0e-3f);
	TestEqual(TEXT("EV100 +1 is 200 nits"), GNNit::EV100ToLuminance(1.0f), 200.0f, 1.0e-2f);
	TestEqual(TEXT("EV100 +4 is 1600 nits"), GNNit::EV100ToLuminance(4.0f), 1600.0f, 1.0f);

	// Strict monotonicity across the working range. A sign error or a swapped
	// divisor in the log would leave the 100-nit anchor intact and break only
	// this, so it is checked directly rather than inferred from the anchors.
	float Previous = -1.0e9f;
	for (int32 Step = 0; Step <= 200; ++Step)
	{
		// 1e-3 .. 1e5 nits, log-spaced, i.e. EV100 about -6.64 .. +8.29.
		const float Nits = FMath::Pow(10.0f, -3.0f + (8.0f * static_cast<float>(Step) / 200.0f));
		const float EV100 = GNNit::LuminanceToEV100(Nits);
		TestTrue(TEXT("LuminanceToEV100 strictly increasing"), EV100 > Previous);
		Previous = EV100;
	}

	return true;
}

// ===========================================================================
// 9. EV100 round trip, and the EV-offset pair. The offset pair is
//    reference-independent by construction — it is a ratio, so the log2(100)
//    convention question above cannot affect it — which is exactly why the
//    widget can safely use it for r.DefaultFeature.AutoExposure.Bias.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathEVRoundTripTest,
	"NightWithGrandpa.GNNit.TransferFunctions.EVRoundTrip",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathEVRoundTripTest::RunTest(const FString& Parameters)
{
	// LuminanceToEV100 <-> EV100ToLuminance. Relative 1e-3: one log2, one powf,
	// observed error well under 1e-5 relative over this range.
	static const float NitsProbes[] = { 0.1f, 1.0f, 25.0f, 100.0f, 203.0f, 1000.0f, 5000.0f };
	for (const float Nits : NitsProbes)
	{
		TestNearlyEqual(*FString::Printf(TEXT("%.2f nits survives Luminance<->EV100"), Nits),
			GNNit::EV100ToLuminance(GNNit::LuminanceToEV100(Nits)), Nits, 1.0e-3f);
	}

	// NitsFromEVOffset <-> EVOffsetFromNits, at several bases so that a base
	// that is accidentally hard-coded to 100 would be caught.
	static const float Bases[] = { 1.0f, 80.0f, 100.0f, 203.0f, 1000.0f };
	static const float Offsets[] = { -2.0f, -1.0f, 0.0f, 1.0f, 2.0f, 3.5f };
	for (const float Base : Bases)
	{
		for (const float Offset : Offsets)
		{
			const float Nits = GNNit::NitsFromEVOffset(Base, Offset);
			TestNearlyEqual(
				*FString::Printf(TEXT("base %.0f nits, offset %+.1f EV round trip"), Base, Offset),
				GNNit::EVOffsetFromNits(Base, Nits), Offset, 1.0e-3f);
		}
	}

	// A stop is a doubling. This is the entire definition, and it is the reason
	// NitsFromEVOffset is a multiply by 2^EV and not a multiply by the EV.
	TestEqual(TEXT("+1 EV doubles the nits"), GNNit::NitsFromEVOffset(100.0f, 1.0f), 200.0f, 1.0e-3f);
	TestEqual(TEXT("-1 EV halves the nits"), GNNit::NitsFromEVOffset(100.0f, -1.0f), 50.0f, 1.0e-3f);
	TestEqual(TEXT("-2 EV quarters the nits"), GNNit::NitsFromEVOffset(100.0f, -2.0f), 25.0f, 1.0e-3f);
	TestEqual(TEXT("0 EV is the identity"), GNNit::NitsFromEVOffset(100.0f, 0.0f), 100.0f, 1.0e-3f);

	// And the inverse reads the doubling back.
	TestEqual(TEXT("200 from 100 is +1 EV"), GNNit::EVOffsetFromNits(100.0f, 200.0f), 1.0f, 1.0e-4f);
	TestEqual(TEXT("25 from 100 is -2 EV"), GNNit::EVOffsetFromNits(100.0f, 25.0f), -2.0f, 1.0e-4f);
	TestEqual(TEXT("100 from 100 is 0 EV"), GNNit::EVOffsetFromNits(100.0f, 100.0f), 0.0f, 1.0e-4f);

	// Negative base nits are meaningless and floor to 0 rather than producing a
	// negative luminance, which downstream would be a negative nits value in user
	// settings.
	TestEqual(TEXT("negative base floors to 0 nits"), GNNit::NitsFromEVOffset(-100.0f, 0.0f), 0.0f, 0.0f);

	return true;
}

// ===========================================================================
// 10. SignalToNits. The one function on this list that is on the LIVE
//     measurement path (called at GNNitCalibration.cpp:1213), and the one whose
//     two branches encode the single most expensive misunderstanding in the
//     feature: whether the sample is a fraction of the display's white or an
//     absolute nits figure.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathSignalToNitsTest,
	"NightWithGrandpa.GNNit.TransferFunctions.SignalToNits",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathSignalToNitsTest::RunTest(const FString& Parameters)
{
	using GNNit::ESignalEncoding;

	// LinearAbsoluteNits: the sample came out of ConvertPixelDataToSCRGB, which
	// already divided by 80 (RenderCore.cpp:1095), so multiplying by 80 is the
	// exact reciprocal. A full-scale scRGB 1.0 is 80 nits.
	TestEqual(TEXT("absolute 1.0 is 80 nits (scRGB reference white)"),
		GNNit::SignalToNits(1.0f, ESignalEncoding::LinearAbsoluteNits, 300.0f), 80.0f, 1.0e-4f);
	TestEqual(TEXT("absolute 0.5 is 40 nits"),
		GNNit::SignalToNits(0.5f, ESignalEncoding::LinearAbsoluteNits, 300.0f), 40.0f, 1.0e-4f);

	// The panel maximum is DELIBERATELY ignored for the absolute branch, so that
	// a mis-reported panel maximum cannot silently rescale every measurement
	// (GNNitCalibration.h:327-333). Asserted with a deliberately absurd panel
	// value: if the panel ever leaks into this branch, 0.5 would read as 150.
	TestEqual(TEXT("absolute branch ignores the display peak"),
		GNNit::SignalToNits(0.5f, ESignalEncoding::LinearAbsoluteNits, 300.0f), 40.0f, 1.0e-4f);
	TestEqual(TEXT("absolute branch ignores even an absurd display peak"),
		GNNit::SignalToNits(0.5f, ESignalEncoding::LinearAbsoluteNits, 4000.0f), 40.0f, 1.0e-4f);

	// LinearRelativeToDisplayWhite: a fraction of the display's own white, which
	// the engine reports as FViewport::GetMaximumLuminanceInNits
	// (SceneViewport.h:288) and which is 100 on an SDR panel (RenderCore.cpp:620).
	TestEqual(TEXT("relative 1.0 against a 300-nit ceiling is 300 nits"),
		GNNit::SignalToNits(1.0f, ESignalEncoding::LinearRelativeToDisplayWhite, 300.0f), 300.0f, 1.0e-4f);
	TestEqual(TEXT("relative 1.0 against the SDR reference is 100 nits"),
		GNNit::SignalToNits(1.0f, ESignalEncoding::LinearRelativeToDisplayWhite, 100.0f), 100.0f, 1.0e-4f);
	TestEqual(TEXT("relative 0.25 against the SDR reference is 25 nits"),
		GNNit::SignalToNits(0.25f, ESignalEncoding::LinearRelativeToDisplayWhite, 100.0f), 25.0f, 1.0e-4f);

	// A display that reports 0 nits must not turn a full-scale white sample into
	// a 0-nit reading; the scale is floored at 1 so the worst case is one
	// mis-scaled sample rather than a black patch.
	TestEqual(TEXT("relative branch floors the display peak at 1 nit"),
		GNNit::SignalToNits(1.0f, ESignalEncoding::LinearRelativeToDisplayWhite, 0.0f), 1.0f, 1.0e-4f);
	TestEqual(TEXT("relative branch floors a negative display peak at 1 nit"),
		GNNit::SignalToNits(1.0f, ESignalEncoding::LinearRelativeToDisplayWhite, -50.0f), 1.0f, 1.0e-4f);

	// A negative sample has no physical meaning and reads as 0 nits, which is
	// the correct reading for "the patch is black" rather than a negative value
	// that would poison a later sum.
	TestEqual(TEXT("relative -1.0 reads as 0 nits"),
		GNNit::SignalToNits(-1.0f, ESignalEncoding::LinearRelativeToDisplayWhite, 300.0f), 0.0f, 0.0f);
	TestEqual(TEXT("absolute -1.0 reads as 0 nits"),
		GNNit::SignalToNits(-1.0f, ESignalEncoding::LinearAbsoluteNits, 300.0f), 0.0f, 0.0f);

	// THE PROPERTY THAT MATTERS MOST, and the reason ESignalEncoding exists:
	// neither branch applies a transfer function. A sample of 0.25 must come out
	// as exactly a quarter of the reference white, NOT as SRGBToLinear(0.25) =
	// 0.0509 of it. A second EOTF here is the documented 12.92x black-point
	// error, and it would be invisible because the result is still a plausible
	// small number.
	const float QuarterOfWhite = GNNit::SignalToNits(0.25f, ESignalEncoding::LinearRelativeToDisplayWhite, 100.0f);
	TestEqual(TEXT("no EOTF is applied to a measured sample"), QuarterOfWhite, 25.0f, 1.0e-4f);
	TestNotEqual(TEXT("a second sRGB decode would have produced something else"),
		QuarterOfWhite,
		GNNit::SRGBToLinear(0.25f) * 100.0f,
		1.0e-3f);

	return true;
}

// ===========================================================================
// 11. AverageLinearLuminance — the stride. This is the reason the function takes
//     a stride at all: a TArray<FLinearColor> carries no width, so every stride
//     inferred from the element count is wrong for a non-square buffer, and a
//     screen is not square.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathAverageLuminanceStrideTest,
	"NightWithGrandpa.GNNit.Measurement.AverageLinearLuminanceStride",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathAverageLuminanceStrideTest::RunTest(const FString& Parameters)
{
	// 5 wide by 2 tall. Chosen so that NO plausible guess at the stride is
	// correct: Num = 10, so sqrt(Num) = 3 is wrong, Num/2 = 5 is right only by
	// knowing the height, and a hardcoded 1920 is nonsense. Indices 1, 2, 3 and
	// 6, 7, 8 are lit; the rest are black.
	static const float Stride5[10] =
	{
		0.0f, 1.0f, 1.0f, 1.0f, 0.0f,   // row 0, y=0
		0.0f, 1.0f, 1.0f, 1.0f, 0.0f    // row 1, y=1
	};
	const TArray<FLinearColor> Buffer = GNNitMathTestPrivate::MakeGreyBuffer(10, Stride5);

	// Region x in [1,4), y in [0,2): six pixels, indices
	//   y=0 -> 0*5+1=1, 0*5+2=2, 0*5+3=3
	//   y=1 -> 1*5+1=6, 1*5+2=7, 1*5+3=8
	// all of which are lit, so the mean is exactly 1.0. A mean of 1.0 out of a
	// region that is entirely white is a result only the correct stride produces.
	TestEqual(TEXT("stride 5: the exact region averages to 1.0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(1, 0, 4, 2), 5), 1.0f, 1.0e-5f);

	// THE SENSITIVITY PROOF. Same buffer, same region, wrong stride. With
	// stride 4, Rows = 10/4 = 2 and the extent becomes (0,0,4,2), so row 1 is
	// read as indices 4,5,6 rather than 5,6,7,8: only two of the three row-1
	// pixels are lit and the mean drops to 5/6. If this assertion ever fails
	// because the two values became equal, the test would have stopped being
	// able to detect a stride regression, so the difference itself is asserted.
	TestEqual(TEXT("stride 4 on the same region reads a different mean"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(1, 0, 4, 2), 4), 5.0f / 6.0f, 1.0e-5f);
	TestNotEqual(TEXT("stride is load-bearing, not decorative"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(1, 0, 4, 2), 5),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(1, 0, 4, 2), 4),
		1.0e-3f);

	// A single full row: 3 of 5 lit, so 0.6. This also pins that rows are
	// addressed as y * stride rather than as a flattened index.
	TestEqual(TEXT("stride 5: row 0 alone averages 0.6"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(0, 0, 5, 1), 5), 0.6f, 1.0e-5f);

	// Row 1 alone is the same by symmetry, which catches an off-by-one in the
	// row base address that a single-row test would miss.
	TestEqual(TEXT("stride 5: row 1 alone averages 0.6"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(0, 1, 5, 2), 5), 0.6f, 1.0e-5f);

	// A single column, x=1, both rows: indices 1 and 6, both lit -> 1.0. This
	// is the case that separates a correct stride from a correct row count.
	TestEqual(TEXT("stride 5: column 1 alone averages 1.0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(1, 0, 2, 2), 5), 1.0f, 1.0e-5f);

	// A constant buffer of constant value must return that value, for any stride
	// and any region. This is the Rec.709 weight check: 0.2126 + 0.7152 + 0.0722
	// = 1.0 exactly, so a neutral patch of luminance L has luma L and is not
	// reported as brighter than the white it is meant to be
	// (GNNitCalibration.h:363-367). The literals are doubles and Sum is a
	// double (GNNitCalibration.cpp:416, :424), so the weights are summed in
	// double and the residual is pure float rounding at the final cast.
	static const float ConstantValues[6] = { 0.5f, 0.5f, 0.5f, 0.5f, 0.5f, 0.5f };
	const TArray<FLinearColor> Grey = GNNitMathTestPrivate::MakeGreyBuffer(6, ConstantValues);
	TestEqual(TEXT("Rec.709 weights sum to 1: a 0.5 grey reads 0.5"),
		GNNit::AverageLinearLuminance(Grey, FIntRect(0, 0, 3, 2), 3), 0.5f, 1.0e-6f);

	static const float Tenths[4] = { 0.1f, 0.1f, 0.1f, 0.1f };
	TestEqual(TEXT("Rec.709 weights sum to 1: a 0.1 grey reads 0.1"),
		GNNit::AverageLinearLuminance(GNNitMathTestPrivate::MakeGreyBuffer(4, Tenths), FIntRect(0, 0, 2, 2), 2),
		0.1f, 1.0e-6f);

	// A saturated channel is weighted, not averaged: pure red (1,0,0) has luma
	// 0.2126, not 0.3333. A plain mean over channels would be a third, and
	// Rec.709 luma is not. This is the assertion that would fail if someone
	// "simplified" the three weights into one divided by three.
	TArray<FLinearColor> PureRed;
	PureRed.Emplace(1.0f, 0.0f, 0.0f, 1.0f);
	TestEqual(TEXT("pure red has Rec.709 luma 0.2126, not 0.3333"),
		GNNit::AverageLinearLuminance(PureRed, FIntRect(0, 0, 1, 1), 1), 0.2126f, 1.0e-6f);

	TArray<FLinearColor> PureGreen;
	PureGreen.Emplace(0.0f, 1.0f, 0.0f, 1.0f);
	TestEqual(TEXT("pure green has Rec.709 luma 0.7152"),
		GNNit::AverageLinearLuminance(PureGreen, FIntRect(0, 0, 1, 1), 1), 0.7152f, 1.0e-6f);

	TArray<FLinearColor> PureBlue;
	PureBlue.Emplace(0.0f, 0.0f, 1.0f, 1.0f);
	TestEqual(TEXT("pure blue has Rec.709 luma 0.0722"),
		GNNit::AverageLinearLuminance(PureBlue, FIntRect(0, 0, 1, 1), 1), 0.0722f, 1.0e-6f);

	// Alpha is not part of Rec.709 luma, and a patch the read-back reported as
	// transparent must still contribute its colour. If alpha were premultiplied
	// in, a patch that came back with alpha 0 would read as black and the whole
	// measurement would silently collapse.
	TArray<FLinearColor> Transparent;
	Transparent.Emplace(1.0f, 1.0f, 1.0f, 0.0f);
	TestEqual(TEXT("alpha is ignored: a 0,0,0,0 pixel still reads 1.0"),
		GNNit::AverageLinearLuminance(Transparent, FIntRect(0, 0, 1, 1), 1), 1.0f, 1.0e-6f);

	return true;
}

// ===========================================================================
// 12. AverageLinearLuminance — clipping and degenerate input. The contract is
//     that a caller who forgets to bounds-check gets a visibly dark reading
//     rather than a wild one (GNNitCalibration.h:365-367).
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathAverageLuminanceClippingTest,
	"NightWithGrandpa.GNNit.Measurement.AverageLinearLuminanceClipping",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathAverageLuminanceClippingTest::RunTest(const FString& Parameters)
{
	static const float Stride5[10] =
	{
		0.0f, 1.0f, 1.0f, 1.0f, 0.0f,
		0.0f, 1.0f, 1.0f, 1.0f, 0.0f
	};
	const TArray<FLinearColor> Buffer = GNNitMathTestPrivate::MakeGreyBuffer(10, Stride5);

	// An over-large region is clipped to the buffer, not rejected and not read
	// out of bounds. Region x [3,99) y [0,99) clips to x [3,5) y [0,2), i.e.
	// indices 3, 4, 8, 9 = lit, black, lit, black -> 2/4 = 0.5.
	TestEqual(TEXT("an over-large region is clipped to the buffer"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(3, 0, 99, 99), 5), 0.5f, 1.0e-5f);

	// A region beyond the buffer entirely: FIntRect::Clip collapses the width to
	// zero (IntRect.h:294-304, "return zero area if not overlapping") and the
	// result is 0 rather than a read of unrelated memory.
	TestEqual(TEXT("a disjoint region reads 0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(50, 0, 60, 2), 5), 0.0f, 0.0f);
	TestEqual(TEXT("a region below the buffer reads 0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(0, 90, 5, 95), 5), 0.0f, 0.0f);

	// Degenerate inputs. Each of these must be 0 rather than a divide-by-zero or
	// an out-of-bounds read.
	TestEqual(TEXT("an empty buffer reads 0"),
		GNNit::AverageLinearLuminance(TArray<FLinearColor>(), FIntRect(0, 0, 4, 4), 4), 0.0f, 0.0f);
	TestEqual(TEXT("a zero stride reads 0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(0, 0, 4, 2), 0), 0.0f, 0.0f);
	TestEqual(TEXT("a negative stride reads 0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(0, 0, 4, 2), -5), 0.0f, 0.0f);
	TestEqual(TEXT("an empty region reads 0"),
		GNNit::AverageLinearLuminance(Buffer, FIntRect(2, 2, 2, 2), 5), 0.0f, 0.0f);

	// A partial trailing row is silently dropped, because Rows is integer
	// division (GNNitCalibration.cpp:403). Twelve pixels at stride 5 gives
	// Rows = 2, so indices 10 and 11 are never addressed. They are lit here, so
	// a correct implementation returns 0.0 and one that read all twelve would
	// return 2/12 = 0.1667. This is worth pinning rather than treating as an
	// accident: a read-back whose element count is not an exact multiple of the
	// width must not pull in padding.
	static const float PartialRow[12] =
	{
		0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
		0.0f, 0.0f, 0.0f, 0.0f, 0.0f,
		1.0f, 1.0f                            // the orphaned tail
	};
	TestEqual(TEXT("a partial trailing row is dropped, not averaged in"),
		GNNit::AverageLinearLuminance(GNNitMathTestPrivate::MakeGreyBuffer(12, PartialRow), FIntRect(0, 0, 5, 2), 5),
		0.0f, 0.0f);

	return true;
}

// ===========================================================================
// 13-15. The clamp policy. This is the boundary between a measurement and a
//        value written to user settings, so each bound is pinned as an
//        independent assertion rather than as one "clamping works" test.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathClampExposureBiasTest,
	"NightWithGrandpa.GNNit.Clamping.ExposureBias",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathClampExposureBiasTest::RunTest(const FString& Parameters)
{
	// The floor: MIN_EXPOSURE_BIAS_EV. (Its displayed-code consequence is pinned
	// in FGNNitMathExposureBiasCodeLandingTest, together with a discrepancy in
	// the header's stated reason for it.)
	TestEqual(TEXT("-5 EV floors at -2 EV"), GNNit::ClampExposureBiasEv(-5.0f), -2.0f, 0.0f);
	TestEqual(TEXT("-2 EV is inside the range and unchanged"), GNNit::ClampExposureBiasEv(-2.0f), -2.0f, 0.0f);
	TestEqual(TEXT("+5 EV caps at +2 EV"), GNNit::ClampExposureBiasEv(5.0f), 2.0f, 0.0f);
	TestEqual(TEXT("+2 EV is inside the range and unchanged"), GNNit::ClampExposureBiasEv(2.0f), 2.0f, 0.0f);

	// Interior values pass through untouched — the clamp must not quantise or
	// round-trip the player's slider position.
	TestEqual(TEXT("0 EV is unchanged"), GNNit::ClampExposureBiasEv(0.0f), 0.0f, 0.0f);
	TestEqual(TEXT("-1.5 EV is unchanged"), GNNit::ClampExposureBiasEv(-1.5f), -1.5f, 0.0f);
	TestEqual(TEXT("+0.25 EV is unchanged"), GNNit::ClampExposureBiasEv(0.25f), 0.25f, 0.0f);

	// The range is exactly two stops either way, which is the "two stops of
	// downward room" the header claims is left above the floor.
	TestEqual(TEXT("the range spans 4 EV"), GNNit::MAX_EXPOSURE_BIAS_EV - GNNit::MIN_EXPOSURE_BIAS_EV, 4.0f, 0.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathClampPaperWhiteTest,
	"NightWithGrandpa.GNNit.Clamping.PaperWhite",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathClampPaperWhiteTest::RunTest(const FString& Parameters)
{
	// The policy range used throughout is the project's own, from
	// UGNGameUserSettings::Min/MaxPaperWhiteNits (GNGameUserSettings.h:743-744):
	// floor 100 (the SDR reference white, RenderCore.cpp:620) and ceiling 400.
	const float MinNits = GNNit::SDR_REFERENCE_WHITE_NITS;
	const float MaxNits = 400.0f;
	const float NaN = std::numeric_limits<float>::quiet_NaN();

	// Floor. Below 100 nits the game's white is dimmer than every SDR window
	// beside it, which reads as broken rather than dim.
	TestEqual(TEXT("50 nits floors to 100"),
		GNNit::ClampPaperWhiteNits(50.0f, MinNits, MaxNits, 1000.0f), 100.0f, 0.0f);
	TestEqual(TEXT("0 nits floors to 100"),
		GNNit::ClampPaperWhiteNits(0.0f, MinNits, MaxNits, 1000.0f), 100.0f, 0.0f);
	// Negative input too: a negative nits value in user settings is nonsense and
	// the floor is the only thing standing between it and the config file.
	TestEqual(TEXT("-500 nits floors to 100"),
		GNNit::ClampPaperWhiteNits(-500.0f, MinNits, MaxNits, 1000.0f), 100.0f, 0.0f);

	// Interior passes through.
	TestEqual(TEXT("203 nits is unchanged inside the range"),
		GNNit::ClampPaperWhiteNits(203.0f, MinNits, MaxNits, 1000.0f), 203.0f, 0.0f);

	// Policy ceiling.
	TestEqual(TEXT("500 nits caps at the policy max 400"),
		GNNit::ClampPaperWhiteNits(500.0f, MinNits, MaxNits, 1000.0f), 400.0f, 0.0f);

	// The display's own ceiling binds below the policy ceiling. A panel that says
	// it tops out at 300 nits must not be handed a 400-nit request.
	TestEqual(TEXT("a 300-nit display caps a 500-nit request at 300"),
		GNNit::ClampPaperWhiteNits(500.0f, MinNits, MaxNits, 300.0f), 300.0f, 0.0f);
	TestEqual(TEXT("a 300-nit display leaves an interior request alone"),
		GNNit::ClampPaperWhiteNits(250.0f, MinNits, MaxNits, 300.0f), 250.0f, 0.0f);

	// THE INVARIANT THE HEADER PROMISES, at its boundary. GNNitCalibration.h:
	// 446-450 says the bounds themselves are sanitised "so a non-finite bound
	// cannot become the returned number", and :443-445 that a NaN value resolves
	// to the FLOOR; the floor is justified at :434-441 as the "can the player
	// still see anything" bound. When the display reports less than the floor the
	// two bounds invert, and the result must still honour the floor — otherwise a
	// mis-reported panel destroys exactly that guarantee.
	//
	// It holds because production resolves the conflict EXPLICITLY, not by
	// relying on the engine's clamp shape (GNNitCalibration.cpp:481-485):
	//     Floor          = SanitizeToDomain(InMinNits, 100,   PQ_Peak)
	//     PolicyCeiling  = SanitizeToDomain(InMaxNits, Floor, PQ_Peak)
	//     DisplayCeiling = SanitizeToDomain(Peak,      1,     PQ_Peak)
	//     Ceiling        = Max(Floor, Min(PolicyCeiling, DisplayCeiling))
	//     return SanitizeToDomain(InNits, Floor, Ceiling)
	// The ceiling can never sit below the floor by construction (the Max), and a
	// NaN bound is scrubbed before it can reach the comparison or the return.
	//
	// ⛔ THIS COMMENT USED TO ATTRIBUTE THE RESULT TO UE 5.8's Clamp SHAPE
	// (Max(Min(X, Max), Min) fall-through) and to call it "a property of the
	// ENGINE's Clamp implementation, not of this file". That was stale: the code
	// no longer clamps against the raw bounds. The assertions below pin the
	// OBSERVABLE contract, which is unchanged.
	TestEqual(TEXT("a 1-nit display report still yields the 100-nit floor"),
		GNNit::ClampPaperWhiteNits(250.0f, MinNits, MaxNits, 1.0f), 100.0f, 0.0f);
	TestEqual(TEXT("a 50-nit display report still yields the 100-nit floor"),
		GNNit::ClampPaperWhiteNits(250.0f, MinNits, MaxNits, 50.0f), 100.0f, 0.0f);
	TestEqual(TEXT("a 0-nit display report still yields the 100-nit floor"),
		GNNit::ClampPaperWhiteNits(250.0f, MinNits, MaxNits, 0.0f), 100.0f, 0.0f);
	TestEqual(TEXT("a negative display report still yields the 100-nit floor"),
		GNNit::ClampPaperWhiteNits(250.0f, MinNits, MaxNits, -900.0f), 100.0f, 0.0f);

	// A NON-FINITE BOUND cannot become the returned number. The explicit
	// sanitisation at GNNitCalibration.cpp:481-485 is what makes that true, and
	// the NaN-floor cases below are a PAIR — only together do they pin it:
	//
	//   ClampPaperWhiteNits(250, NaN, 400, 1000)
	//       Floor = SanitizeToDomain(NaN, 100, PQ_Peak) = 100. Every comparison
	//       against a NaN is false, so !(NaN > 100) is true and the call returns
	//       its floor argument (:174-181). PolicyCeiling is 400 and DisplayCeiling
	//       1000, so Ceiling = Max(100, Min(400, 1000)) = 400. 250 is inside
	//       [100, 400] and comes back UNCHANGED: 250. The sanitised floor repairs
	//       the BOUND; it does not disturb a good reading, and it does not turn an
	//       in-range value into the floor.
	//
	//   ClampPaperWhiteNits(50, NaN, 400, 1000)
	//       The same 100-nit floor, and 50 is not above it, so the return is the
	//       floor: 100. This is the case that proves the fallback BINDS: an
	//       implementation that passes the NaN through as the bound has no 100 in
	//       it and cannot produce this value — it returns the raw 50, or a NaN,
	//       depending on its clamp shape, never the floor.
	//
	// The NaN display-ceiling case below is the third shape: the ceiling
	// sanitises to 1 nit, the Max at :484 lifts it back to the 100-nit floor, and
	// the value is then clamped to that floor — which is what fails if the Max is
	// ever dropped in favour of a plain Min.
	TestEqual(TEXT("a NaN policy floor leaves an in-range 250-nit value untouched"),
		GNNit::ClampPaperWhiteNits(250.0f, NaN, MaxNits, 1000.0f), 250.0f, 0.0f);
	TestEqual(TEXT("a 50-nit value under a NaN policy floor is rescued by the 100-nit SDR reference white"),
		GNNit::ClampPaperWhiteNits(50.0f, NaN, MaxNits, 1000.0f), 100.0f, 0.0f);
	TestEqual(TEXT("a NaN display ceiling falls back to 1 nit, so the policy floor still wins"),
		GNNit::ClampPaperWhiteNits(250.0f, MinNits, MaxNits, NaN), 100.0f, 0.0f);

	// Inverted POLICY range (max below min) is the case the source calls
	// impossible by construction; handled anyway so a corrupted config cannot
	// invert the range silently. The policy max is sanitised up to the floor
	// (SanitizeToDomain(InMaxNits, Floor, PQ_Peak) at GNNitCalibration.cpp:482), so the floor wins.
	TestEqual(TEXT("an inverted policy range yields the higher bound"),
		GNNit::ClampPaperWhiteNits(50.0f, 400.0f, 100.0f, 1000.0f), 400.0f, 0.0f);

	// The result is never below the floor, and never above the lower of the two
	// ceilings EXCEPT where the floor itself is above that ceiling — in which
	// case the floor wins and the result is the floor. Stated over a hostile
	// sweep rather than as a few cases, so a regression anywhere in the ceiling
	// computation is caught.
	//
	// The floor-wins-when-they-conflict part is not an arbitrary reading of the
	// spec; it is the Max(Floor, ...) at GNNitCalibration.cpp:484, and it is the
	// only reason a 1-nit display report cannot produce a 1-nit paper white. See
	// the individual assertions above.
	static const float HostileIn[] = { -1.0e30f, -1.0f, 0.0f, 1.0f, 99.0f, 100.0f, 250.0f, 1000.0f, 1.0e30f };
	static const float HostileDisplayPeaks[] = { -1.0f, 0.0f, 1.0f, 99.0f, 100.0f, 300.0f, 400.0f, 1000.0f, 10000.0f };
	for (const float In : HostileIn)
	{
		for (const float Peak : HostileDisplayPeaks)
		{
			const float Out = GNNit::ClampPaperWhiteNits(In, MinNits, MaxNits, Peak);
			// The effective ceiling, with the floor raised to meet it so that an
			// inverted pair is represented honestly instead of being compared
			// against a bound the function deliberately ignored.
			const float EffectiveCeiling = FMath::Max(MinNits, FMath::Min(MaxNits, FMath::Max(1.0f, Peak)));
			TestTrue(
				*FString::Printf(TEXT("paper white never drops below the 100-nit floor (in %.4g, peak %.4g -> %.4g)"), In, Peak, Out),
				Out >= MinNits);
			TestTrue(
				*FString::Printf(TEXT("paper white never exceeds the lower of the two ceilings (in %.4g, peak %.4g -> %.4g)"), In, Peak, Out),
				Out <= EffectiveCeiling);
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathClampPeakTest,
	"NightWithGrandpa.GNNit.Clamping.Peak",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathClampPeakTest::RunTest(const FString& Parameters)
{
	const int32 MinPeak = 100;
	const int32 MaxPeak = 4000;

	// Interior passes through.
	TestEqual(TEXT("500 nits against a 200-nit paper white is unchanged"),
		GNNit::ClampPeakNits(500, 200.0f, MinPeak, MaxPeak, 1000.0f), 500);

	// Floored at paper white: a peak at or below paper white is not a peak
	// (GNNitCalibration.h:454-461). The floor is CEIL of the paper white, so a
	// peak can never come out below it even for a fractional paper white.
	TestEqual(TEXT("150 nits against a 200-nit paper white floors to 200"),
		GNNit::ClampPeakNits(150, 200.0f, MinPeak, MaxPeak, 1000.0f), 200);
	TestEqual(TEXT("0 nits against a 200-nit paper white floors to 200"),
		GNNit::ClampPeakNits(0, 200.0f, MinPeak, MaxPeak, 1000.0f), 200);
	TestEqual(TEXT("a negative peak floors to the paper white"),
		GNNit::ClampPeakNits(-900, 200.0f, MinPeak, MaxPeak, 1000.0f), 200);
	// The floor is a CEIL, not a trunc: paper white 200.1 requires peak 201.
	TestEqual(TEXT("a fractional paper white rounds the peak floor UP"),
		GNNit::ClampPeakNits(1, 200.1f, MinPeak, MaxPeak, 1000.0f), 201);
	TestEqual(TEXT("a paper white already floored at the policy min is honoured"),
		GNNit::ClampPeakNits(1, 50.0f, MinPeak, MaxPeak, 1000.0f), 100);

	// Capped by the display's own reported maximum, and by the policy maximum.
	TestEqual(TEXT("5000 nits against a 1000-nit display caps at 1000"),
		GNNit::ClampPeakNits(5000, 200.0f, MinPeak, MaxPeak, 1000.0f), 1000);
	TestEqual(TEXT("5000 nits against a 4000-nit policy caps at 4000"),
		GNNit::ClampPeakNits(5000, 200.0f, MinPeak, MaxPeak, 4000.0f), 4000);
	// The display cap is a FLOOR to int, so a 1000.9-nit report permits 1000.
	TestEqual(TEXT("the display cap is floored, not rounded"),
		GNNit::ClampPeakNits(5000, 200.0f, MinPeak, MaxPeak, 1000.9f), 1000);

	// "Peak >= paper white" is enforced even when that exceeds the display
	// ceiling. This is the one place the code knowingly prefers one invariant
	// over another: an impossible request (paper white above the panel's own
	// maximum) resolves upward so the peak is never below the paper white, and
	// the result exceeds the display ceiling rather than inverting the two
	// (GNNitCalibration.cpp:530-536). Asserted because the alternative — letting
	// the peak fall below paper white — is the failure the function exists to
	// prevent. ClampCalibration cannot reach this state, because it clamps the
	// paper white against the same display peak first.
	TestEqual(TEXT("an impossible paper white above the display max wins over the display cap"),
		GNNit::ClampPeakNits(500, 1200.0f, MinPeak, MaxPeak, 1000.0f), 1200);

	// The reachable hostile sweep: whatever goes in, the peak comes out at or
	// above the paper white floor and inside the policy range's upper end unless
	// the paper white forced it higher.
	for (int32 In = -500; In <= 5000; In += 137)
	{
		const float Paper = 200.0f;
		const int32 Out = GNNit::ClampPeakNits(In, Paper, MinPeak, MaxPeak, 1000.0f);
		TestTrue(
			*FString::Printf(TEXT("peak %d stays at or above the 200-nit paper white (got %d)"), In, Out),
			Out >= 200);
		TestTrue(
			*FString::Printf(TEXT("peak %d stays at or below the 1000-nit display ceiling (got %d)"), In, Out),
			Out <= 1000);
	}

	return true;
}

// ===========================================================================
// 16. ClampCalibration under hostile input. The contract is that it ALWAYS
//     returns a fully valid pair, because this is the last gate before the
//     numbers are written to user settings and there is no second gate after it.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathClampCalibrationHostileInputTest,
	"NightWithGrandpa.GNNit.Clamping.CalibrationHostileInput",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathClampCalibrationHostileInputTest::RunTest(const FString& Parameters)
{
	// The project's own policy bounds, as the widget supplies them
	// (GNNitCalibration.cpp:1008-1012 calls
	// UGNGameUserSettings::GetMin/MaxPaperWhiteNits and GetMin/MaxPeakNits).
	const float MinPaper = 100.0f;
	const float MaxPaper = 400.0f;
	const int32 MinPeak = 100;
	const int32 MaxPeak = 4000;
	const float DisplayPeak = 1000.0f;

	// The normal case, and the one place bWasClamped must be false. Anything
	// inside both the policy range and the display ceiling must be reported as
	// untouched, or the UI would show a "calibrated" banner for no reason.
	const GNNit::FClampedCalibration Clean = GNNit::ClampCalibration(
		203.0f, 1000, MinPaper, MaxPaper, MinPeak, MaxPeak, DisplayPeak);
	TestEqual(TEXT("in-policy paper white is unchanged"), Clean.PaperWhiteNits, 203.0f, 0.0f);
	TestEqual(TEXT("in-policy peak is unchanged"), Clean.PeakNits, 1000);
	TestFalse(TEXT("an in-policy pair is not reported as clamped"), Clean.bWasClamped);

	// Out of policy, and the flag must flip.
	const GNNit::FClampedCalibration Dirty = GNNit::ClampCalibration(
		500.0f, 1000, MinPaper, MaxPaper, MinPeak, MaxPeak, DisplayPeak);
	TestEqual(TEXT("over-max paper white is capped"), Dirty.PaperWhiteNits, 400.0f, 0.0f);
	TestTrue(TEXT("an over-max pair is reported as clamped"), Dirty.bWasClamped);

	// A peak that had to move must also set the flag, even when the paper white
	// did not — the flag is about the pair, not about one field.
	const GNNit::FClampedCalibration PeakMoved = GNNit::ClampCalibration(
		203.0f, 5000, MinPaper, MaxPaper, MinPeak, MaxPeak, DisplayPeak);
	TestEqual(TEXT("over-display peak is capped"), PeakMoved.PeakNits, 1000);
	TestTrue(TEXT("a moved peak alone sets the clamped flag"), PeakMoved.bWasClamped);

	// HOSTILE INPUT SWEEP. For every one of these the result must be a pair a
	// settings file can legally hold: paper white finite and inside
	// [MinPaper, min(MaxPaper, display ceiling)], peak >= paper white.
	//
	// The inputs are chosen to cover every shape the real caller can produce:
	// zeros, negatives, NaN, infinities, values far past any display, and the
	// "paper white above peak" inversion. Nothing here may yield NaN, because a
	// NaN in a config file is unfixable from the menu.
	const float HostileFloats[] = { 0.0f, -1.0f, -1.0e9f, 1.0e9f, 203.0f, 400.0f, 1000.0f, 250.0f, 150.0f };
	const int32 HostileInts[] = { 0, -1, -1000000, 1000000, 100, 203, 400, 1000, 4000 };
	const float HostilePeaks[] = { 0.0f, 1.0f, -50.0f, 100.0f, 300.0f, 1000.0f, 4000.0f };

	for (const float PaperIn : HostileFloats)
	{
		for (const int32 PeakIn : HostileInts)
		{
			for (const float DisplayIn : HostilePeaks)
			{
				const GNNit::FClampedCalibration Out = GNNit::ClampCalibration(
					PaperIn, PeakIn, MinPaper, MaxPaper, MinPeak, MaxPeak, DisplayIn);

				const FString Label = FString::Printf(
					TEXT("(paper %.4g, peak %d, display %.4g) -> (paper %.4g, peak %d)"),
					PaperIn, PeakIn, DisplayIn, Out.PaperWhiteNits, Out.PeakNits);

				GNNitMathTestPrivate::ExpectFinite(*this,
					*FString::Printf(TEXT("ClampCalibration paper white is finite | %s"), *Label),
					Out.PaperWhiteNits);

				TestTrue(*FString::Printf(TEXT("ClampCalibration paper white >= 100 | %s"), *Label),
					Out.PaperWhiteNits >= MinPaper);
				TestTrue(*FString::Printf(TEXT("ClampCalibration peak >= paper white | %s"), *Label),
					Out.PeakNits >= FMath::CeilToInt(Out.PaperWhiteNits));
				TestTrue(*FString::Printf(TEXT("ClampCalibration peak >= the policy minimum | %s"), *Label),
					Out.PeakNits >= MinPeak);
			}
		}
	}

	// NaN and infinity are separated out, because unlike the finite cases above
	// they are the ones the clamp is not documented to handle and the ones a
	// corrupted or hand-edited config can actually produce.
	//
	// The result is good, and the reason is the engine rather than this file:
	// UE 5.8's FMath::Clamp is Max(Min(X, MaxValue), MinValue)
	// (UnrealMathUtility.h:594) with Min(A,B) = (A<B)?A:B (:971) and
	// Max(A,B) = (B<A)?A:B (:949). Every comparison against NaN is false, so Min
	// falls through to its SECOND argument and Max falls through to its FIRST.
	// A NaN therefore becomes the UPPER bound of whatever it was clamped into.
	// Pinned explicitly, because "NaN is handled" is a claim that would otherwise
	// rest entirely on an implementation detail three files away.
	// ⛔ THE TWO ASSERTIONS BELOW USED TO ASSERT THE OLD DEFECT, AND THE COMMENT
	// ABOVE THEM DESCRIBES THE OLD ENGINE BEHAVIOUR AS IF IT WERE STILL TRUE.
	// They read "the policy ceiling" (400) for a NaN, and "an infinite paper
	// white is scrubbed rather than propagated" was implemented as
	// `!IsFinite(FromInf.PaperWhiteNits)` — i.e. it asserted that the infinity
	// SURVIVED as an infinity, which is the bug, not the scrub. Observed: NaN
	// gave 100.0 and +Inf gave a finite 400.
	//
	// Both are correct now. GNNitCalibration routes through SanitizeToDomain
	// (:131-138), whose whole comment block at :114-130 is the design: a NaN is
	// a broken read-back and takes the FLOOR; a +Inf is a real out-of-range
	// reading and takes the CEILING. ClampPaperWhiteNits says so in its own
	// terms at :422-427 ("A NaN therefore takes the FLOOR, the same 100 nits a
	// too-dim reading takes and the end the player can see is wrong").
	//
	// So the claims are restated, not deleted: the NaN is pinned to the floor and
	// the infinity to the ceiling, and the "scrubbed, not propagated" claim is
	// kept and INVERTED into the assertion that actually means something — that
	// neither input escapes the legal range.
	const GNNit::FClampedCalibration FromNaN = GNNit::ClampCalibration(
		std::numeric_limits<float>::quiet_NaN(), 1000, MinPaper, MaxPaper, MinPeak, MaxPeak, DisplayPeak);
	TestTrue(TEXT("a NaN paper white is scrubbed rather than propagated"),
		!FMath::IsNaN(FromNaN.PaperWhiteNits));
	TestEqual(TEXT("a NaN paper white resolves to the policy FLOOR, not the ceiling — a broken read-back "
		"must not look like a measurement of a bright panel (GNNitCalibration.cpp:467-472)"),
		FromNaN.PaperWhiteNits, MinPaper, 0.0f);

	const GNNit::FClampedCalibration FromInf = GNNit::ClampCalibration(
		std::numeric_limits<float>::infinity(), 1000, MinPaper, MaxPaper, MinPeak, MaxPeak, DisplayPeak);
	// ⛔ THIS ONE WAS INVERTED. It used to assert !IsFinite(...), which asserted
	// that the infinity was still an infinity — the defect. The claim "scrubbed
	// rather than propagated" means the opposite: it is now FINITE.
	TestTrue(TEXT("an infinite paper white is scrubbed rather than propagated — this used to assert "
		"!IsFinite(), i.e. it asserted the bug"),
		FMath::IsFinite(FromInf.PaperWhiteNits));
	TestEqual(TEXT("an infinite paper white resolves to the policy CEILING, because an infinity is a real "
		"out-of-range reading rather than a corrupt one (GNNitCalibration.cpp:180)"),
		FromInf.PaperWhiteNits, MaxPaper, 0.0f);

	// bWasClamped must be true whenever anything moved, including for the NaN
	// and infinite inputs — the UI needs to know a value was not taken at face
	// value even though the result is legal.
	TestTrue(TEXT("a NaN input is reported as clamped"), FromNaN.bWasClamped);
	TestTrue(TEXT("an infinite input is reported as clamped"), FromInf.bWasClamped);

	return true;
}

// ===========================================================================
// 17. ResolveDisplayPeakNits — which white a measurement is expressed against.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathResolveDisplayPeakTest,
	"NightWithGrandpa.GNNit.Measurement.ResolveDisplayPeakNits",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathResolveDisplayPeakTest::RunTest(const FString& Parameters)
{
	// SDR always resolves to 100 nits regardless of what the panel claims,
	// because an SDR display has one white and the engine calls it 100
	// (RenderCore.cpp:620). This is the substitution that makes the whole screen
	// work on a panel that reports no HDR at all.
	TestEqual(TEXT("SDR resolves to 100 nits even when the panel claims 1000"),
		GNNit::ResolveDisplayPeakNits(1000.0f, false), 100.0f, 0.0f);
	TestEqual(TEXT("SDR resolves to 100 nits when the panel reports 0"),
		GNNit::ResolveDisplayPeakNits(0.0f, false), 100.0f, 0.0f);
	TestEqual(TEXT("SDR ignores a negative panel report"),
		GNNit::ResolveDisplayPeakNits(-500.0f, false), 100.0f, 0.0f);
	// NaN on the SDR branch is safe only because the branch never reads the
	// panel value. Pinned so that reordering the branch cannot change it.
	TestEqual(TEXT("SDR ignores a NaN panel report"),
		GNNit::ResolveDisplayPeakNits(std::numeric_limits<float>::quiet_NaN(), false), 100.0f, 0.0f);

	// HDR believes the panel, but never below the reference white: a mis-reported
	// zero must not turn every measurement into zero.
	TestEqual(TEXT("HDR believes a 1000-nit panel"),
		GNNit::ResolveDisplayPeakNits(1000.0f, true), 1000.0f, 0.0f);
	TestEqual(TEXT("a 0-nit HDR report floors to 100"),
		GNNit::ResolveDisplayPeakNits(0.0f, true), 100.0f, 0.0f);
	TestEqual(TEXT("a 50-nit HDR report floors to 100"),
		GNNit::ResolveDisplayPeakNits(50.0f, true), 100.0f, 0.0f);
	TestEqual(TEXT("a negative HDR report floors to 100"),
		GNNit::ResolveDisplayPeakNits(-5.0f, true), 100.0f, 0.0f);

	// The two branches must never return the same value for a plausible panel,
	// or the HDR/SDR distinction in the widget is not doing anything. On a
	// 1000-nit panel the HDR branch is 10x the SDR branch.
	TestEqual(TEXT("HDR resolves 10x higher than SDR on a 1000-nit panel"),
		GNNit::ResolveDisplayPeakNits(1000.0f, true) / GNNit::ResolveDisplayPeakNits(1000.0f, false),
		10.0f, 1.0e-4f);

	return true;
}

// ===========================================================================
// 18. NaN CONTRACT — GREEN, AND THIS HEADER USED TO SAY "RED ON PURPOSE".
//
//     The requirement this test encodes: no function in namespace GNNit may
//     return NaN for a NaN input, because a NaN nits value written to user
//     settings is unfixable from the menu.
//
//     ⛔ RETRACTED: this header used to say the test "currently fails for five
//     functions", name NitsToPQ / EV100ToLuminance / NitsFromEVOffset /
//     SignalToNits / ResolveDisplayPeakNits as unguarded, and say the one-line
//     fix was "deliberately NOT applied" because GNNitCalibration.h/.cpp were
//     outside the editing task. That described an earlier revision. Production
//     now routes those paths through SanitizeToDomain (GNNitCalibration.cpp:
//     174-181), applied at :194, :215, :237, :248, :272, :316, :334-335, :361,
//     :390, :454, :481-485, :526-528 and :594, and this test passes in the
//     current suite: _staging/testrun_w98b_nullrhi.log:5069 reads
//     Result={Success} ... Path={NightWithGrandpa.GNNit.Robustness.NaNContract}.
//
//     The one that matters most is still SignalToNits, because it is the only
//     one of the group called during a measurement (GNNitCalibration.cpp:1213):
//     its result becomes LastMeasuredNits with no clamp between. The positive
//     half of its contract — the actual number a NaN must produce — is asserted
//     below rather than inferred from "not NaN".
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathNaNContractTest,
	"NightWithGrandpa.GNNit.Robustness.NaNContract",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathNaNContractTest::RunTest(const FString& Parameters)
{
	const float NaN = std::numeric_limits<float>::quiet_NaN();

	// --- the paths that used to return the NaN straight through -------------
	// ExpectFinite is the weak half of the contract: it says "not NaN", not what
	// the substitute is. The exact values are pinned in the two blocks below.

	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("NitsToPQ(NaN)"), GNNit::NitsToPQ(NaN));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("EV100ToLuminance(NaN)"), GNNit::EV100ToLuminance(NaN));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("NitsFromEVOffset(NaN, 0)"), GNNit::NitsFromEVOffset(NaN, 0.0f));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("NitsFromEVOffset(100, NaN)"), GNNit::NitsFromEVOffset(100.0f, NaN));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("SignalToNits(NaN, LinearAbsoluteNits)"),
		GNNit::SignalToNits(NaN, GNNit::ESignalEncoding::LinearAbsoluteNits, 300.0f));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("SignalToNits(NaN, LinearRelativeToDisplayWhite)"),
		GNNit::SignalToNits(NaN, GNNit::ESignalEncoding::LinearRelativeToDisplayWhite, 300.0f));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("ResolveDisplayPeakNits(NaN, HDR)"),
		GNNit::ResolveDisplayPeakNits(NaN, true));

	// A NaN DISPLAY PEAK on the live path: the sample is fine but the panel
	// report is not, and the bad number propagates into the sample through
	// FMath::Max(1.0f, InDisplayPeakNits).
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("SignalToNits(1.0, Relative, NaN peak)"),
		GNNit::SignalToNits(1.0f, GNNit::ESignalEncoding::LinearRelativeToDisplayWhite, NaN));

	// --- the paths that DO survive a NaN input, pinned so they keep doing so ---
	//
	// ⛔ THE EXPECTATIONS HERE WERE ONCE ALL WRONG, AND ALL WRONG THE SAME WAY.
	// They used to assert that a NaN resolves to the UPPER bound of each range —
	// 10000 nits, 1.0, the +2 EV ceiling, the 400-nit ceiling — which is what a
	// bare FMath::Clamp does, and which this file once described as "the reported
	// defect". Production has since been hardened:
	//
	//     GNNitCalibration.cpp:174  static float SanitizeToDomain(float InValue,
	//                                                        float InFloor,
	//                                                        float InCeiling)
	//     GNNitCalibration.cpp:176      if (!(InValue > InFloor)) { return InFloor; }
	//     GNNitCalibration.cpp:180      return IsFinite(InValue) ? FMath::Min(InValue, InCeiling)
	//                                                              : InCeiling;
	//
	// So the policy now is: NaN (and -Inf, and anything at or below the floor)
	// goes to the FLOOR; +Inf goes to the CEILING. The old expectations were the
	// pre-fix behaviour, which is why they had to be replaced rather than kept:
	//
	//   PQToNits(NaN)                         old expected 10000, now 0.0
	//   SRGBToLinear(NaN)                     old expected 1.0,   now 0.0
	//   LinearToSRGB(NaN)                     old expected 1.0,   now 0.0
	//   ClampExposureBiasEv(NaN)              old expected +2.0,  now -2.0
	//   ClampPaperWhiteNits(NaN,100,400,1000) old expected 400.0, now 100.0
	//
	// The values below are the FLOORS, and the reasons are in production:
	// GNNitCalibration.cpp:174-181 ("It resolves to 0 nits instead, the bottom of
	// the ST.2084 range, which cannot be mistaken for a bright measurement"),
	// :189-193 for SRGBToLinear ("a clamp would have given 1.0, i.e. full-scale
	// white, which is the single most plausible-looking wrong answer this
	// function could produce"), :202-204 for LinearToSRGB, :402-408 for
	// ClampExposureBiasEv, and :422-427 for ClampPaperWhiteNits.
	//
	// The contract is NOT weakened by this change, it is made STRICTER and made
	// true. "A NaN must not silently become the range maximum" is now asserted as
	// "a NaN resolves to the range FLOOR", which pins the specific safe value
	// instead of merely observing the absence of the unsafe one. A regression that
	// put a NaN back at the maximum still fails these; a regression that moved the
	// floor also fails them, which the old assertions could not have caught.
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("PQToNits(NaN) is 0 nits, the floor, NOT the 10000-nit maximum"),
		GNNit::PQToNits(NaN) == 0.0f, GNNit::PQToNits(NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("SRGBToLinear(NaN) is 0.0, linear black, NOT full-scale white"),
		GNNit::SRGBToLinear(NaN) == 0.0f, GNNit::SRGBToLinear(NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("LinearToSRGB(NaN) is 0.0, NOT 1.0 (which is what a real full-scale input produces)"),
		GNNit::LinearToSRGB(NaN) == 0.0f, GNNit::LinearToSRGB(NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("LuminanceToEV100(NaN) is the log2 floor"),
		FMath::IsNearlyEqual(GNNit::LuminanceToEV100(NaN), FMath::Log2(1.0e-4f / 100.0f), 1.0e-4f),
		GNNit::LuminanceToEV100(NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("EVOffsetFromNits(100, NaN) is the log2 floor"),
		FMath::IsNearlyEqual(GNNit::EVOffsetFromNits(100.0f, NaN), FMath::Log2(1.0e-4f / 100.0f), 1.0e-4f),
		GNNit::EVOffsetFromNits(100.0f, NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("ClampExposureBiasEv(NaN) is the -2 EV FLOOR, not the +2 ceiling — "
		"a corrupt float must not buy the maximum boost (GNNitCalibration.cpp:447-453)"),
		GNNit::ClampExposureBiasEv(NaN) == -2.0f, GNNit::ClampExposureBiasEv(NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("ClampPaperWhiteNits(NaN, 100, 400, 1000) is the 100-nit FLOOR, not the 400 ceiling "
		"— a NaN reading must not look like a bright panel (GNNitCalibration.cpp:467-472)"),
		GNNit::ClampPaperWhiteNits(NaN, 100.0f, 400.0f, 1000.0f) == 100.0f,
		GNNit::ClampPaperWhiteNits(NaN, 100.0f, 400.0f, 1000.0f));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("ResolveDisplayPeakNits(NaN, SDR) is 100 nits"),
		GNNit::ResolveDisplayPeakNits(NaN, false) == 100.0f, GNNit::ResolveDisplayPeakNits(NaN, false));

	// ⛔ AND THE INVERSE, WHICH IS THE PART THAT ACTUALLY MATTERS. Every value
	// above is a FLOOR, so a reader could satisfy themselves that "NaN goes low"
	// is all this file claims, and never notice that a +Inf — a real
	// out-of-range reading, not a broken float — still goes HIGH. SanitizeToDomain
	// draws exactly that line at :121 and :125, and without these the two halves
	// could be swapped in either direction without a single failure here.
	//
	// This also pins the asymmetry that SanitizeToDomain exists to express:
	//   !(InValue > InFloor)  -> floor   catches NaN, -Inf, and <= floor
	//   IsFinite(InValue)     -> ceiling catches +Inf
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("and the mirror image: PQToNits(+Inf) is the 10000-nit CEILING, "
		"because an off-the-scale code is a real over-drive and not a broken read-back"),
		GNNit::PQToNits(std::numeric_limits<float>::infinity()) == 10000.0f,
		GNNit::PQToNits(std::numeric_limits<float>::infinity()));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this, TEXT("ClampExposureBiasEv(+Inf) is the +2 EV ceiling, not the floor"),
		GNNit::ClampExposureBiasEv(std::numeric_limits<float>::infinity()) == 2.0f,
		GNNit::ClampExposureBiasEv(std::numeric_limits<float>::infinity()));

	// A NaN PIXEL in the measured region. The read-back buffer is real GPU
	// memory, so this should not happen — but the function's contract is that a
	// bad sample yields a defined reading, and a NaN mean would reach the widget
	// through exactly the same path as a NaN sample in SignalToNits.
	// The accumulator is a double (GNNitCalibration.cpp:416) and Count is
	// incremented unconditionally, so the NaN is divided by a real count and
	// comes straight back out.
	TArray<FLinearColor> Poisoned;
	Poisoned.Emplace(1.0f, 1.0f, 1.0f, 1.0f);
	Poisoned.Emplace(NaN, NaN, NaN, 1.0f);
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("AverageLinearLuminance over a NaN pixel"),
		GNNit::AverageLinearLuminance(Poisoned, FIntRect(0, 0, 2, 1), 2));

	return true;
}

// ===========================================================================
// 19. A NaN MUST NOT SILENTLY BECOME THE RANGE MAXIMUM — GREEN.
//
//     Why this is a separate test from 18: "no NaN comes out" is NOT the whole
//     property, because a bare clamp satisfies it while converting the NaN into
//     the top of its range:
//
//         FMath::Clamp(X, MinValue, MaxValue) = Max(Min(X, MaxValue), MinValue)
//                                             UnrealMathUtility.h:594
//         Min(A, B) = (A < B) ? A : B           GenericPlatformMath.h:971
//         Max(A, B) = (B < A) ? A : B           GenericPlatformMath.h:949
//
//     With X = NaN both comparisons are false, so Min falls through to its
//     SECOND argument and Max falls through to its FIRST: a NaN X becomes the
//     UPPER bound of the range. (This is a behaviour CHANGE from the pre-5.8
//     form, (X<Min)?Min:((X>Max)?Max:X), which returned X and therefore
//     propagated NaN. Any note in this project's history that claims the older
//     Clamp semantics is wrong for 5.8.)
//
//     The consequence is worse than propagation: a NaN is visible and gets
//     reported, while a NaN that has become a range maximum is indistinguishable
//     from a real measurement. The assertions below therefore pin the VALUE, not
//     NaN-ness — and production satisfies them by choosing the floor
//     (SanitizeToDomain, GNNitCalibration.cpp:174-181) rather than by clamping.
//
//     ⛔ RETRACTED: this header used to list "observed, from the shipped source"
//     values of 10000 / 1.0 / +2 EV / 400 nits and to say the failures were
//     asserted on purpose. Those observations were from an earlier revision; the
//     test passes in the current suite
//     (_staging/testrun_w98b_nullrhi.log:5075 NaNNotSilentlyMaximised).
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathNaNIsNotSilentlyMaximisedTest,
	"NightWithGrandpa.GNNit.Robustness.NaNNotSilentlyMaximised",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathNaNIsNotSilentlyMaximisedTest::RunTest(const FString& Parameters)
{
	const float NaN = std::numeric_limits<float>::quiet_NaN();
	const float TopOfPQRange = 10000.0f;
	const float TopOfUnitRange = 1.0f;
	const float TopOfBiasRange = GNNit::MAX_EXPOSURE_BIAS_EV;
	const float TopOfPaperPolicy = 400.0f;

	// PQ: a corrupt signal must not be reported as the top of the mastering
	// range. Production returns 0.0 here, the bottom of the ST.2084 range.
	GNNitMathTestPrivate::ExpectTrueWithValue(*this,
		TEXT("PQToNits(NaN) must not report the 10000-nit mastering maximum"),
		GNNit::PQToNits(NaN) != TopOfPQRange, GNNit::PQToNits(NaN));

	// sRGB both ways. Production returns 0.0 (linear black) in both directions.
	GNNitMathTestPrivate::ExpectTrueWithValue(*this,
		TEXT("SRGBToLinear(NaN) must not report full-scale white"),
		GNNit::SRGBToLinear(NaN) != TopOfUnitRange, GNNit::SRGBToLinear(NaN));
	GNNitMathTestPrivate::ExpectTrueWithValue(*this,
		TEXT("LinearToSRGB(NaN) must not report full-scale white"),
		GNNit::LinearToSRGB(NaN) != TopOfUnitRange, GNNit::LinearToSRGB(NaN));

	// Exposure bias: must not buy the maximum boost. Production returns the -2 EV
	// floor, so one corrupt float cannot buy a two-stop overexposure.
	GNNitMathTestPrivate::ExpectTrueWithValue(*this,
		TEXT("ClampExposureBiasEv(NaN) must not report the maximum exposure boost"),
		GNNit::ClampExposureBiasEv(NaN) != TopOfBiasRange, GNNit::ClampExposureBiasEv(NaN));

	// Paper white: must not report the policy ceiling as though it had been
	// measured. Production returns the 100-nit floor.
	GNNitMathTestPrivate::ExpectTrueWithValue(*this,
		TEXT("ClampPaperWhiteNits(NaN) must not report the top of the policy range"),
		GNNit::ClampPaperWhiteNits(NaN, 100.0f, 400.0f, 1000.0f) != TopOfPaperPolicy,
		GNNit::ClampPaperWhiteNits(NaN, 100.0f, 400.0f, 1000.0f));

	// A NaN MEASUREMENT is the case that must never reach the widget, so assert
	// it directly on the value the widget would store. SignalToNits now resolves
	// the NaN to 0 nits at its own entry (GNNitCalibration.cpp:361-364), so the
	// assertion passes for the right reason rather than because an upstream path
	// happened to propagate a NaN this far.
	GNNitMathTestPrivate::ExpectTrueWithValue(*this,
		TEXT("a NaN measurement must not be stored as a nits value"),
		!FMath::IsNaN(GNNit::SignalToNits(NaN, GNNit::ESignalEncoding::LinearRelativeToDisplayWhite, 100.0f)),
		GNNit::SignalToNits(NaN, GNNit::ESignalEncoding::LinearRelativeToDisplayWhite, 100.0f));

	return true;
}

// ===========================================================================
// 20. +/-INFINITY CONTRACT — GREEN.
//
//     Infinity is the sibling failure and it has an extra twist: an UNGUARDED
//     NitsToPQ turns +Inf into NaN, because the PQ EOTF's numerator and
//     denominator both overflow to infinity and inf/inf is NaN. That is why the
//     cure cannot be "check IsNaN at the end" — the bad value is manufactured
//     inside the curve, so the INPUT has to be sanitised before the arithmetic.
//     SanitizeToDomain does that (GNNitCalibration.cpp:174-181) at the entry of
//     every function in the group (:194, :215, :272, :316, :334-335, :390,
//     :454, :594).
//
//     ⛔ RETRACTED: this header used to carry an "observed, from the shipped
//     source" table (+Inf -> NaN, +Inf escapes as +Inf) and to say the test
//     asserted failures on purpose. That table described an earlier revision;
//     the test passes in the current suite
//     (_staging/testrun_w98b_nullrhi.log:5063 InfContract).
//
//     The asymmetry the test pins is deliberate and still real: a -Inf is a
//     broken read-back and is FLOORED, while a +Inf is a genuine over-range
//     reading and is CEILED — it must not be silently discarded to the bottom
//     either. Either half collapsing into the other is the defect.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathInfContractTest,
	"NightWithGrandpa.GNNit.Robustness.InfContract",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathInfContractTest::RunTest(const FString& Parameters)
{
	const float PosInf = std::numeric_limits<float>::infinity();
	const float NegInf = -std::numeric_limits<float>::infinity();

	// +Inf must not become a NaN. NitsToPQ is the one that does:
	//   L = +Inf/10000 = +Inf;  Lm = powf(+Inf, m1) = +Inf;
	//   num = c1 + c2*(+Inf) = +Inf;  den = 1 + c3*(+Inf) = +Inf;
	//   (+Inf)/(+Inf) = NaN;  powf(NaN, m2) = NaN.
	// Production sanitises the input first, so the value is the 10000-nit ceiling.
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("NitsToPQ(+Inf) must not become NaN"), GNNit::NitsToPQ(PosInf));

	// +Inf must not escape as an infinity either, since an infinite nits value is
	// as unfixable in the menu as a NaN one. Production contains each at the
	// ceiling: the EV range tops out at GNMaxEVLuminanceNits and the display peak
	// at PQ_Peak.
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("LuminanceToEV100(+Inf)"), GNNit::LuminanceToEV100(PosInf));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("EV100ToLuminance(+Inf)"), GNNit::EV100ToLuminance(PosInf));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("NitsFromEVOffset(100, +Inf)"), GNNit::NitsFromEVOffset(100.0f, PosInf));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("EVOffsetFromNits(100, +Inf)"), GNNit::EVOffsetFromNits(100.0f, PosInf));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("ResolveDisplayPeakNits(+Inf, HDR)"), GNNit::ResolveDisplayPeakNits(PosInf, true));
	GNNitMathTestPrivate::ExpectFinite(*this, TEXT("SignalToNits(1.0, Relative, +Inf peak)"),
		GNNit::SignalToNits(1.0f, GNNit::ESignalEncoding::LinearRelativeToDisplayWhite, PosInf));

	// -Inf is the case the source's comment claims to handle, and it does.
	// Asserted so the claim is not taken on trust.
	TestEqual(TEXT("PQToNits(-Inf) is the 0-nit anchor"), GNNit::PQToNits(NegInf), 0.0f, 0.0f);
	TestTrue(TEXT("NitsToPQ(-Inf) is finite"), FMath::IsFinite(GNNit::NitsToPQ(NegInf)));
	TestEqual(TEXT("LuminanceToEV100(-Inf) is the log2 floor, not -inf"),
		GNNit::LuminanceToEV100(NegInf), FMath::Log2(1.0e-4f / 100.0f), 1.0e-4f);
	TestEqual(TEXT("NitsFromEVOffset(-Inf, 0) is 0 nits"), GNNit::NitsFromEVOffset(NegInf, 0.0f), 0.0f, 0.0f);
	TestEqual(TEXT("ClampPaperWhiteNits(-Inf) is the 100-nit floor"),
		GNNit::ClampPaperWhiteNits(NegInf, 100.0f, 400.0f, 1000.0f), 100.0f, 0.0f);
	TestEqual(TEXT("ResolveDisplayPeakNits(-Inf, HDR) is the 100-nit floor"),
		GNNit::ResolveDisplayPeakNits(NegInf, true), 100.0f, 0.0f);

	// The asymmetry is asserted explicitly, and the claim has FLIPPED since this
	// was written: the comment below used to say "the negative half of the
	// comment's claim holds and the positive half does not", and then asserted
	// that a +Inf was NOT floored — i.e. it asserted the surviving bug. It
	// observed !IsFinite(LuminanceToEV100(+Inf)) and that is now false, because
	// production routes through SanitizeToDomain (GNNitCalibration.cpp:174-181),
	// which floors a NaN and a -Inf and ceilings a +Inf.
	//
	// THE ASYMMETRY IS STILL REAL AND STILL WORTH PINNING — it simply now runs
	// the other way, and pinning it this way is the useful form: a -Inf is a
	// broken read-back and must not become the top of the EV range, while a +Inf
	// is a genuine over-range reading and must not be silently discarded to the
	// bottom. Either half collapsing into the other is a defect.
	TestTrue(TEXT("a negative infinity is floored"),
		FMath::IsFinite(GNNit::LuminanceToEV100(NegInf)));
	// FMath has no IsInfinity; the negation of IsFinite is UE's infinity test.
	// ⛔ INVERTED FROM "a positive infinity is NOT floored (the reported defect)".
	// The defect is fixed; the claim now is that the +Inf is contained to the
	// ceiling rather than escaping as an infinity. Asserting the old direction
	// would mean asserting the bug is still present.
	TestTrue(TEXT("a positive infinity is now CEILED rather than escaping as an infinity — the reported "
		"defect this test used to pin is fixed (SanitizeToDomain, GNNitCalibration.cpp:180)"),
		FMath::IsFinite(GNNit::LuminanceToEV100(PosInf)));

	return true;
}

// ===========================================================================
// 21. ClampPeakNits with a NaN paper white — GREEN, and the UB is gone at the
//     source rather than being absorbed downstream.
//
//     An UNGUARDED floor computation
//         static_cast<int32>(FMath::CeilToInt(InPaperWhiteNits))
//     is undefined behaviour in C++ ([conv.fpint]) whenever InPaperWhiteNits is
//     not finite, because NaN is outside int32's range. On MSVC x64 it happened
//     to be harmless — CeilToInt32 is TruncToInt32 plus an increment test
//     (GenericPlatformMath.h:357-362), cvttss2si of NaN yields INT_MIN, and
//     FMath::Max(InMinNits, INT_MIN) absorbed it — but that is luck, not a
//     property, and a different compiler or optimisation level is free to do
//     something else.
//
//     ⛔ RETRACTED: this header used to say the fix "is not applied here". It is
//     applied: ClampPeakNits sanitises BOTH floats before any cast
//     (GNNitCalibration.cpp:526-528), so the conversion never sees a NaN. The
//     test passes in the current suite (_staging/testrun_w98b_nullrhi.log:5057).
//
//     The test still does NOT assert the observable INT_MIN arithmetic — an
//     assertion that depends on undefined behaviour is a test that can start
//     failing for reasons unrelated to the code. What it asserts is the
//     WELL-DEFINED invariant that must hold whatever the conversion does: the
//     peak never comes out below the policy minimum, across three non-finite
//     paper whites and a sweep of requested peaks.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNNitMathClampPeakNaNPaperWhiteTest,
	"NightWithGrandpa.GNNit.Robustness.ClampPeakNaNPaperWhite",
	GNNitMathTestPrivate::GNNitTestFlags)

bool FGNNitMathClampPeakNaNPaperWhiteTest::RunTest(const FString& Parameters)
{
	const float NaN = std::numeric_limits<float>::quiet_NaN();
	const float PosInf = std::numeric_limits<float>::infinity();
	const float NegInf = -std::numeric_limits<float>::infinity();
	const int32 MinPeak = 100;
	const int32 MaxPeak = 4000;

	// The well-defined invariant, across every non-finite paper white and a range
	// of requested peaks. The requested peak is what decides the result, so a
	// NaN paper white must not be able to move the floor off the policy minimum.
	// Grouped in a TArray rather than a braced initialiser list so one loop can
	// sweep every requested peak against all three bad floors.
	const TArray<float> NonFinitePaperWhites{ NaN, PosInf, NegInf };
	for (const float BadPaperWhite : NonFinitePaperWhites)
	{
		for (int32 Requested = -1000; Requested <= 5000; Requested += 421)
		{
			const int32 Out = GNNit::ClampPeakNits(Requested, BadPaperWhite, MinPeak, MaxPeak, 1000.0f);
			TestTrue(
				*FString::Printf(TEXT("peak stays at or above the 100-nit policy minimum (paper %.4g, requested %d -> %d)"),
					BadPaperWhite, Requested, Out),
				Out >= MinPeak);
		}
	}

	// A normal paper white is unaffected by any of this.
	TestEqual(TEXT("a 200-nit paper white still floors the peak at 200"),
		GNNit::ClampPeakNits(1, 200.0f, MinPeak, MaxPeak, 1000.0f), 200);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
