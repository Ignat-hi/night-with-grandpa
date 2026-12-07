// Night with Grandpa — in-game display calibration screen.
//
// WHAT THIS FILE IS
// -----------------
// The UMG *visual tree* of the calibration screen is authored as a Widget Blueprint
// by the main thread; this file is the C++ base class it parents. Everything the
// blueprint needs is a UFUNCTION/UPROPERTY, and everything the blueprint is
// expected to draw is a BlueprintImplementableEvent. Nothing here builds a widget
// tree, so nothing here can silently fight the .uasset.
//
// WHY IT EXTENDS GNGameUserSettings INSTEAD OF REPLACING IT
// ---------------------------------------------------------
// The HDR backend already exists and already persists. UGNGameUserSettings wraps
// the engine's own UGameUserSettings HDR API (GNGameUserSettings.h:538-613) and
// owns the clamp policy, the confirm/revert snapshot and ApplyHDRSettings(). This
// class calls those for every HDR field and declares none of its own. The ONE
// config write it owns is the SDR pair, which the settings class cannot carry:
// both are console variables, not UPROPERTY(config) fields, so ApplyCalibrationAndClose
// persists them into the engine's own [SystemSettings] section of GEngineIni.
// Re-declaring the HDR fields here would shadow the parent's UPROPERTY(config)
// storage and desync persistence — the exact mistake the header at
// GNGameUserSettings.h:544-547 documents.
//
// HARDWARE FACT THAT SHAPES THE WHOLE DESIGN
// -------------------------------------------
// This machine has two 1920x1080 panels and BOTH report HDR unsupported. That is
// not a reason to stub the HDR branch; it is the reason the SDR branch is the
// DEFAULT and the only one that can be verified here. IsHDRAvailable() does a
// real runtime query and answers false on this box, and the display half of it
// is UGNGameUserSettings::IsHDRDisplayCapable (GNGameUserSettings.h:771), i.e.
// GRHISupportsHDROutput — NOT UGNGameUserSettings::IsHDRAvailable, which is the
// engine's SupportsHDRDisplayOutput and returns a hard-coded true on Windows.
// On this box the policy gate is the half that actually returns first, so the
// display query is never reached; both are reported separately all the same:
//   1. the display/RHI gate — GRHISupportsHDROutput, filled by enumerating DXGI
//      outputs and requiring DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020
//      (WindowsD3D12Device.cpp:594), and
//   2. the PROJECT POLICY gate — r.AllowHDR, which is ECVF_ReadOnly and defaults
//      to 0 (RenderCore.cpp:321-327) and is not set anywhere in this project's
//      DefaultEngine.ini, so IsHDRAllowed() (RenderCore.cpp:438-462) is false.
// So "HDR is off" here is a policy decision, not a hardware failure, and the UI
// must be able to say which it was.
//
// WHAT THE PLAN GOT WRONG, RECORDED SO IT IS NOT RE-DERIVED
// ----------------------------------------------------------
// Research/hdr_execution_plan.md is stale and two of its claims are now refuted
// against the installed 5.8.3 source:
//   * §1.3 "r.HDR.DisplayOutputDevice 0=ACES 1000-nit ST.2084 ... 3=sRGB
//     1000-nit ... 6=sRGB gamma 2.2" — WRONG. The cvar value IS the
//     EDisplayOutputFormat ordinal (HDRGetDefaultDisplayOutputFormat(),
//     RenderCore.cpp:477-479) and that enum reads 0=SDR_sRGB, 1=SDR_Rec709,
//     2=SDR_ExplicitGammaMapping, 3=HDR_ACES_1000nit_ST2084 ...
//     (GenericPlatformMisc.h:472-486). Cvar 0 is LDR, not 1000 nits.
//   * §4 "a gamma slider ... r.GammaMode ... r.Tonemapper" — NEITHER CVar EXISTS
//     in UE 5.8.3. A recursive search of Engine/Source finds no registration for
//     either name. The plan's own stated fallback (r.DefaultFeature.AutoExposure
//     .Bias as "SDR brightness") is the only real control, and it is what this
//     class uses. r.DefaultFeature.AutoExposure.Bias is a real
//     TAutoConsoleVariable<float>, default 1.0 (SceneView.cpp:196-199), and this
//     project sets it to 1.0 (Config/DefaultEngine.ini:197).
//   * EGammaMode is referenced in the brief; there is no such type in 5.8.3.
//     The output-transfer choice is the EDisplayOutputFormat enum above.
//
// BUILD.cs
// ---------
// No module was added, deliberately. UUserWidget needs UMG, which is already a
// PublicDependencyModuleName (GrandpaNight.Build.cs:21). Everything else used
// here arrives transitively through the existing "Engine" entry, because
// Engine.Build.cs lists RenderCore, RHI, Slate and SlateCore in its own
// PublicDependencyModuleNames — UBT propagates a public dependency's public
// includes and link libraries to its consumers. So HDRHelper.h (RenderCore) and
// DynamicRHI.h (RHI) and Framework/Application/SlateApplication.h (Slate) are all
// reachable without touching the build file, and an unnecessary module addition
// would be a build-time cost with no benefit.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
// ETextCommit::Type, for the OnTextCommitted handler below. The delegate that
// this binds to already declares it (EditableTextBox.h:34), so the type is part
// of the UMG surface this class uses; the include makes it visible by name.
#include "Types/SlateEnums.h"
#include "GNNitCalibration.generated.h"

class UBorder;
class UButton;
class UEditableTextBox;
class UTextBlock;

// ---------------------------------------------------------------------------
// Pure maths. NO UObject, no engine tick, no world, no RHI.
//
// This is deliberately NOT a UBlueprintFunctionLibrary: those are UObjects, and
// the point of this block is that it can be linked by an automation test and
// exercised without spinning up a world or a renderer. Everything below is a free
// function or a plain struct.
//
// Every constant is quoted from the engine tree this feature was built against
// (5.8.3), because every one of them is the engine's own number and a second copy
// is a second thing to be wrong. The 5.9 migration did not re-derive them; the
// citations that WERE re-read against 5.9 are the screenshot call graph in
// MeasurePatchNits and the cvar priorities in the implementation:
//   SDR_REFERENCE_WHITE_NITS   100   RenderCore.cpp:620 (MaximumLuminanceInNits
//                                       on a display with bHDRSupported false),
//                                       matching the FRenderTarget default at
//                                       UnrealClient.h:83.
//   HDR_REFERENCE_WHITE_NITS   203   the default of r.HDR.PaperWhite
//                                       (RenderCore.cpp:417-422) and the
//                                       FDisplayInformation default at
//                                       HDRHelper.h:46.
//   SCRGB_REFERENCE_WHITE_NITS  80   the divisor the engine itself applies when
//                                       turning a read-back into scRGB
//                                       (RenderCore.cpp:1095) and the
//                                       DXGI rule that a float swapchain carries
//                                       linear data
//                                       (WindowsD3D12Viewport.cpp:431-433).
// ---------------------------------------------------------------------------
namespace GNNit
{
	/** SDR reference white. 1.0 in the SDR output transform means this many nits. */
	inline constexpr float SDR_REFERENCE_WHITE_NITS = 100.0f;

	/** BT.2408 reference white, the engine's HDR paper-white default. */
	inline constexpr float HDR_REFERENCE_WHITE_NITS = 203.0f;

	/** In scRGB, 1.0 is 80 nits, not 203. Confusing these two is a 2.5x error. */
	inline constexpr float SCRGB_REFERENCE_WHITE_NITS = 80.0f;

	/**
	 * The top of the ST.2084 mastering range, 10000 cd/m2, and therefore the largest
	 * luminance this namespace has any curve for: PQToNits cannot produce more and
	 * NitsToPQ maps exactly this to code 1.0.
	 *
	 * It is the ceiling every nits-valued function here is held to, and the reason is
	 * not tidiness: "brighter than anything this file can model" is a claim a
	 * calibration screen can make honestly, whereas "brighter than a float" is not, and
	 * an unbounded result is exactly how a bad reading turns into a number nobody can
	 * later recognise as bad. It lives here rather than as a second literal in the .cpp
	 * for the reason the rest of this block gives: one copy of a number, not two.
	 */
	inline constexpr float PQ_MAX_NITS = 10000.0f;

	// -------------------------------------------------------------------------
	// THE NON-FINITE POLICY — one predicate, one set of rules, stated here once.
	// -------------------------------------------------------------------------
	/**
	 * Is InValue a real number, i.e. neither NaN nor an infinity? This is the single
	 * named entry point for the question in this namespace, so that a future edit has
	 * exactly one guard to find. The predicate is FMath::IsFinite
	 * (GenericPlatformMath.h:583), a bit test, so it is true for every finite value
	 * including subnormals and exactly false for both NaN and ±Inf.
	 *
	 * ⚠ WHY A GUARD IS NEEDED AT ALL, WHEN FMath::Clamp LOOKS LIKE ONE. In 5.8
	 *     Clamp(X, Lo, Hi) = Max(Min(X, Hi), Lo)     UnrealMathUtility.h:594
	 *     Min(A, B) = (A < B) ? A : B                 GenericPlatformMath.h:971
	 *     Max(A, B) = (B < A) ? A : B                 GenericPlatformMath.h:949
	 * Every comparison against a NaN is false, so Min falls through to its SECOND
	 * argument and Max to its FIRST, and a NaN therefore becomes the UPPER bound of
	 * whatever range it was clamped into. That is worse than propagating the NaN,
	 * because it is invisible: PQToNits(NaN) reported 10000 nits, ClampExposureBiasEv
	 * (NaN) reported +2 EV, and ClampPaperWhiteNits(NaN) reported the 400-nit policy
	 * ceiling — each of which is a value the player cannot tell apart from a real
	 * measurement. The same shape bites the other way round, so a Max-based floor is no
	 * guard either: Max(0, NaN) is NaN. (This is a CHANGE from the pre-5.8 clamp
	 * implementation, (X<Min)?Min:((X>Max)?Max:X), which returned X and so propagated
	 * NaN; any note in this project's history that assumes the older semantics is
	 * wrong for 5.8.)
	 *
	 * THE TWO CASES ARE NOT THE SAME, and no call site is allowed to conflate them:
	 *   * A NaN carries NO information. It is not a dark reading or a bright one, it is
	 *     a broken one, so every call site substitutes the LOW end of its own domain:
	 *     the reading a player can see is wrong and re-measure, and the end every clamp
	 *     in this file already floors to. A call site must never substitute the TOP of
	 *     a range, because that is precisely the "looks like a real measurement" failure
	 *     this guard exists to remove.
	 *   * An infinity carries information: the measurement is real and merely off the
	 *     end of the scale. It is CLAMPED to the end it arrived from, which is what
	 *     FMath::Clamp already does correctly and what every out-of-range FINITE value
	 *     in this file already gets — 500 nits into a 400-nit policy range has always
	 *     reported 400. A +Inf still reporting the ceiling is therefore honest, not a
	 *     hole: the reading really is brighter than anything this namespace models.
	 *
	 * ⚠ std::numeric_limits is deliberately not used to NAME a non-finite value in this
	 * header or in GNNitCalibration.cpp. TNumericLimits<float> in 5.8.3 declares only
	 * Min(), Max() and Lowest() (Math/NumericLimits.h:247-266) and has NO
	 * QuietNaN() or Infinity(), so TNumericLimits<float>::QuietNaN() does not compile
	 * on this engine version. Nothing on the shipped path has to CONSTRUCT a
	 * non-finite value — it only has to RECOGNISE one — which is why neither file needs
	 * <limits> at all. (The unit test needs it, and uses std::numeric_limits for
	 * exactly this reason.)
	 */
	inline bool IsFinite(float InValue)
	{
		return FMath::IsFinite(InValue);
	}

	/**
	 * How a read-back sample is encoded. Mirrors the branches the engine itself
	 * takes, not a taxonomy invented here.
	 *
	 * ⚠ EVERY ONE OF THESE IS **ALREADY LINEAR** BY THE TIME IT REACHES US, and
	 * that is the single easiest thing to get wrong in this feature:
	 *   * An SDR swapchain is PF_B8G8R8A8, and the RHI's 8-bit-to-FLinearColor
	 *     reader builds each sample as FLinearColor(FColor)
	 *     (RHISurfaceDataConversion.h:518-528), and that constructor is
	 *     `R(sRGBToLinearTable[Color.R])` (Core/Public/Math/Color.h:838-842). The
	 *     sRGB EOTF has therefore ALREADY been applied.
	 *   * An HDR PQ swapchain is decoded by ConvertPixelDataToSCRGB, which is the
	 *     engine's own inverse of the PQ OETF (RenderCore.cpp:1091-1093), and
	 *     divides by 80 to land in scRGB (:1095).
	 * Applying an EOTF a second time would darken every SDR reading by up to a
	 * factor of 12.92 near black, which is exactly the region a black-point
	 * measurement lives in. Nothing in this file decodes an already-decoded
	 * sample, and the enum is named for what the number IS rather than for how it
	 * was stored.
	 */
	enum class ESignalEncoding : uint8
	{
		/**
		 * Linear fraction of the DISPLAY'S OWN white, from an SDR swapchain.
		 * 1.0 means SDR_REFERENCE_WHITE_NITS, and the only thing that scales it
		 * is what the viewport reported for that display.
		 */
		LinearRelativeToDisplayWhite,
		/**
		 * Absolute linear nits already divided out of scRGB: a PQ swapchain read
		 * through ConvertPixelDataToSCRGB arrives as nits/80, so 1.0 means
		 * SCRGB_REFERENCE_WHITE_NITS. ConvertPixelDataToSCRGB has already been
		 * applied; PQToNits() does NOT apply here and exists for callers holding a
		 * raw PQ signal.
		 */
		LinearAbsoluteNits
	};

	/** A calibration result after clamping, with the reasons baked into the values. */
	struct FClampedCalibration
	{
		/** Paper white in nits, floored and ceilinged. */
		float PaperWhiteNits = HDR_REFERENCE_WHITE_NITS;

		/** Peak luminance in nits, >= PaperWhiteNits and <= the display's own ceiling. */
		int32 PeakNits = 1000;

		/** True if either value had to be moved to satisfy a bound. */
		bool bWasClamped = false;
	};

	/**
	 * SMPTE ST.2084 (PQ) signal -> absolute luminance in nits.
	 *
	 * Byte-for-byte the same curve and the same constants as the engine's own
	 * private ST2084ToLinear (RenderCore.cpp:1065-1082), which is `static inline`
	 * in a .cpp and therefore not exported — the constants are re-quoted here
	 * instead of re-derived. Sanity anchors: 0.0 -> 0 nits, 1.0 -> 10000 nits.
	 * The engine's own use divides the result by 80 to get scRGB
	 * (RenderCore.cpp:1095), which is the reciprocal of the mapping applied
	 * above in SignalToNits.
	 */
	GRANDPANIGHT_API float PQToNits(float InPQ);

	/** Absolute luminance in nits -> PQ signal. Exact inverse of PQToNits. */
	GRANDPANIGHT_API float NitsToPQ(float InNits);

	/**
	 * sRGB EOTF, 0..1 -> linear 0..1. This is the curve the RHI's 8-bit
	 * read-back path ALREADY applies when it builds a sample
	 * (FLinearColor(FColor), Core/Public/Math/Color.h:838-842), which is why the
	 * widget's measurement path never calls it — doing so would be a double decode
	 * and would darken a black-point reading by up to 12.92x. Exposed as half of
	 * the round-trip pair the unit tests pin, and for callers holding a genuine
	 * sRGB code value rather than a framebuffer sample.
	 */
	GRANDPANIGHT_API float SRGBToLinear(float InSrgb);

	/** Linear 0..1 -> sRGB OETF. The inverse, for the same callers. */
	GRANDPANIGHT_API float LinearToSRGB(float InLinear);

	/**
	 * Luminance in nits -> EV100, i.e. log2(Nits / 100). EV100 0 is 100 nits, so this
	 * is the BT.2408 DISPLAY-referred convention.
	 *
	 * ⚠ CORRECTION — the previous version of this comment said "EV100 is the unit the
	 * exposure system already speaks", and that is wrong by exactly log2(100) = 6.6438560
	 * EV. The engine instantiates the same function twice
	 * (RenderCore/Public/RenderUtils.h:760-769):
	 *
	 *     LuminanceToEV100(LuminanceMax, Luminance) = Log2(Luminance / LuminanceMax)
	 *     // :760-763, the general form
	 *     LuminanceToEV100(Luminance)               = Log2(Luminance)
	 *     // :765-769, "LuminanceMax set to 1 for lighting to be unitless
	 *     //  (1.0cd/m^2 becomes 1.0 at EV100)"
	 *
	 * THIS function is the first form with LuminanceMax = SDR_REFERENCE_WHITE_NITS, so
	 * 100 cd/m2 is EV100 0 and 0.18 cd/m2 — which is photographic MIDDLE-GREY
	 * REFLECTANCE, not a display-referred luminance — is EV100 -9.1178. UE's own
	 * scene-exposure EV100 (FViewTargetExposure::EV100, documented at Scene.h:1991 and
	 * :2012-2016) is the second form, so it puts 100 cd/m2 at EV100 +6.6439. The engine
	 * exposes LuminanceMax as a parameter precisely because both conventions are in use.
	 *
	 * CONSEQUENCE FOR CALLERS. Nothing on the widget's path calls this: the widget writes
	 * r.DefaultFeature.AutoExposure.Bias, which is an EV BIAS and therefore a RATIO, and
	 * a ratio is reference-independent — the log2(100) offset cancels and
	 * NitsFromEVOffset / EVOffsetFromNits are the correct pair for that job. A future
	 * caller who passed this into FViewTargetExposure::EV100 would be 6.64 EV out, which
	 * is why the convention is named here rather than left implicit in the formula.
	 */
	GRANDPANIGHT_API float LuminanceToEV100(float InNits);

	/** EV100 -> luminance in nits. Exact inverse of LuminanceToEV100. */
	GRANDPANIGHT_API float EV100ToLuminance(float InEV100);

	/**
	 * An EV exposure offset applied on top of a base luminance: moving +1 stop
	 * doubles the nits, which is the entire definition of a stop and the reason
	 * this is not a multiply.
	 */
	GRANDPANIGHT_API float NitsFromEVOffset(float BaseNits, float InEVOffset);

	/** Inverse of NitsFromEVOffset. */
	GRANDPANIGHT_API float EVOffsetFromNits(float BaseNits, float InNits);

	/**
	 * A single measured sample -> nits. The sample must already be linear, in
	 * whichever sense ESignalEncoding names; see that enum for why.
	 *
	 * InDisplayPeakNits is only consulted for LinearRelativeToDisplayWhite, where
	 * the signal is a fraction of the display's own white and the engine's answer
	 * for that white is FViewport::GetMaximumLuminanceInNits (SceneViewport.h:288).
	 * For LinearAbsoluteNits the value is a nits figure already and passing a panel
	 * peak in cannot and must not change the result — deliberate, because
	 * otherwise a mis-reported panel maximum would silently rescale every
	 * measurement.
	 *
	 * NON-FINITE, and this is the LIVE measurement path (GNNitCalibration.cpp:1213), so
	 * its result is LastMeasuredNits and OnMeasuredValue with no clamp in between:
	 *   * A non-finite SAMPLE returns 0 nits — REJECTED, not rescaled. 0 is this
	 *     codebase's existing "nothing was measured" reading: every consumer tests
	 *     `> 0.0f` before trusting a measurement (GNNitCalibrationWidget.inl:604,
	 *     GNNitCalibration.cpp:1391-1392), and 0
	 *     can never reach user settings because ClampPaperWhiteNits floors at 100.
	 *     Rescaling would put a confident 100-or-300-nit number on screen for a
	 *     measurement that never happened. A finite-but-absurd sample is NOT rejected:
	 *     a sample far above white is a real over-driven signal.
	 *   * A non-finite DISPLAY PEAK takes the 1-nit floor a 0-nit or a negative report
	 *     already gets, because a report that is not a number is not better information
	 *     than a report of zero, and the floor is what keeps the failure at "one
	 *     mis-scaled sample" rather than "every sample scaled by a non-finite number".
	 *     A +Inf is the exception and is held at the top of the mastering range, because
	 *     an infinitely bright panel still yields a finite nits figure here and this
	 *     value scales every measurement taken against it.
	 */
	GRANDPANIGHT_API float SignalToNits(float InLinearSample, ESignalEncoding InEncoding, float InDisplayPeakNits);

	/**
	 * Mean relative luminance over a region, as a linear fraction of white.
	 *
	 * InStridePixels is the buffer's row length and is a REQUIRED argument rather
	 * than something inferred: a TArray<FLinearColor> carries no width, every
	 * stride guessed from the element count is wrong for a non-square buffer, and
	 * this buffer is a screen.
	 *
	 * Weights are Rec.709 / sRGB luma (BT.2408 shares the primaries), so a patch
	 * that is slightly off-white is not reported as brighter than the white it is
	 * supposed to be. Returns 0 for an empty region or one that does not intersect
	 * the buffer, so a caller that forgets to bounds-check gets a visibly dark
	 * reading rather than a wild one.
	 *
	 * NON-FINITE: one non-finite pixel rejects the WHOLE reading, which also returns
	 * 0, rather than the bad pixel being counted as black. A mean of (1.0 + 0.0)/2 =
	 * 0.5 would be a plausible-looking number derived partly from garbage, which is
	 * the exact failure this namespace exists to prevent; the buffer is GPU memory and
	 * a poisoned sample is possible, but it is not a measurement to be averaged in.
	 */
	GRANDPANIGHT_API float AverageLinearLuminance(
		const TArray<FLinearColor>& InPixels, const FIntRect& InRegion, int32 InStridePixels);

	/**
	 * Exposure-bias bounds for the SDR branch, in EV.
	 *
	 * ⚠ CORRECTION — the previous version of this comment justified the floor with
	 * "at -3 EV a linear 1.0 lands on 0.125, i.e. code 32/255, which is below the
	 * comfortable reading floor ... -2 EV puts it at 0.25 / code 64". Those code values
	 * are wrong: they are the linear value multiplied by 255, i.e. they treat the scene
	 * value as if it were already a display code, and they omit the sRGB OETF. This
	 * file's own header block already establishes that the OETF IS applied — UMG is
	 * composited after the tonemap into the swapchain output texture
	 * (SlateRHIRenderer.cpp:1153-1159), so scene pixels have been through the
	 * tonemapper's transfer function by the time they reach the framebuffer. The codes
	 * the player actually sees are therefore:
	 *
	 *     -2 EV  2^-2 = 0.250  LinearToSRGB -> 0.5370987  code 137/255  (54% of scale)
	 *     -3 EV  2^-3 = 0.125  LinearToSRGB -> 0.3885730  code  99/255  (39% of scale)
	 *     -4 EV  2^-4 = 0.0625 LinearToSRGB -> 0.2773042  code  71/255  (28% of scale)
	 *
	 * Code 99 is mid-grey and plainly readable, so the conclusion the old numbers were
	 * used to draw — "-3 EV is below the reading floor" — does NOT hold, and is
	 * withdrawn. Anyone widening or narrowing this floor must not reason from it.
	 *
	 * WHY THE FLOOR STILL EXISTS, which is a different argument and does not depend on
	 * any code value: r.DefaultFeature.AutoExposure.Bias scales the SCENE only (UMG is
	 * composited after the tonemap and is not touched by it, SlateRHIRenderer.cpp:
	 * 1153-1159), so a very negative bias cannot hide the calibration screen — but it
	 * CAN reduce the game itself to a near-black rectangle that the player has to
	 * cancel their way out of, with no on-screen control left to cancel it with. That
	 * hazard is why the range is bounded below at all.
	 *
	 * WHY -2 AND NOT -3, HONESTLY: it is not derived, and the derivation that used to be
	 * offered here has been withdrawn above. -2 EV is retained because it is the value
	 * the settings class, the confirm/revert snapshot and the widget's default all
	 * already assume, so changing it is a policy decision for this project and not a
	 * correction of a calculation error. Its two concrete properties are recorded rather
	 * than argued: scene white lands at code 137, i.e. unmistakably darker than the
	 * calibration screen's own white patch while still plainly readable, and the range
	 * stays symmetric about the 0 EV engine default, so the player can always find their
	 * way back to where they started. ⚠ UNVERIFIED: whether -3 EV (code 99) is still
	 * comfortable on a DIM SDR panel in a dark room is untested — this machine's two
	 * 1920x1080 panels both report HDR unsupported, and no dim-panel reading-floor
	 * measurement exists in the project. A real one would settle the number; until then
	 * the value is policy, and this comment says so instead of pretending otherwise.
	 *
	 * The ceiling is +2 EV and that one IS derived: one stop already clips anything the
	 * tonemapper was going to roll off, so a wider range would be dead travel on a
	 * slider.
	 */
	inline constexpr float MIN_EXPOSURE_BIAS_EV = -2.0f;
	inline constexpr float MAX_EXPOSURE_BIAS_EV = 2.0f;
	GRANDPANIGHT_API float ClampExposureBiasEv(float InEV);

	/**
	 * Paper white, clamped to the caller's bounds and never above the display's
	 * own ceiling.
	 *
	 * WHY THE FLOOR IS NOT A MATTER OF TASTE. The floor is the SDR reference
	 * white, 100 nits, which is the same number GNGameUserSettings already uses
	 * (MinPaperWhiteNits, GNGameUserSettings.h:743). Below it, the game's white
	 * is dimmer than the white of every ordinary SDR window the OS compositor
	 * draws beside it, so dragging the game's paper white under 100 makes the
	 * game look broken rather than dim. That is the "can the player still see
	 * anything" bound, and it is inherited from the existing policy instead of
	 * being re-invented at a different number.
	 *
	 * NON-FINITE: a NaN value resolves to the FLOOR, never to the ceiling. This is the
	 * clearest case in the file for why the guard exists — a bare FMath::Clamp turns a
	 * NaN reading into InMaxNits (400, the top of the policy range), which is
	 * indistinguishable from a real measurement of a bright panel. The bounds
	 * themselves are sanitised too, so a non-finite bound cannot become the returned
	 * number, and an out-of-range value or an infinity is still CLAMPED to the
	 * effective ceiling: an infinitely bright request capping at 400 is a clamp doing
	 * its job, not a guard hiding anything.
	 */
	GRANDPANIGHT_API float ClampPaperWhiteNits(float InNits, float InMinNits, float InMaxNits, float InDisplayPeakNits);

	/**
	 * Peak luminance. Bounded above by the display's own reported maximum, so the
	 * screen can never ask a panel for luminance it has said it does not have,
	 * and floored at PaperWhiteNits so the "peak" step has something to show
	 * above "paper white" — a peak at or below paper white is not a peak. That
	 * invariant holds for every possible argument: where paper white and the
	 * display ceiling conflict, paper white wins and the result deliberately
	 * exceeds the ceiling rather than inverting the two.
	 *
	 * TWO SOURCES CAN LIFT THE RESULT ABOVE THE DISPLAY CEILING, and both are
	 * policy winning over a report, not a clamp failing (W99/RV11-L1). The first
	 * is the one above: paper white conflict. The second is the caller's own
	 * minimum, InMinNits — on this project UGNGameUserSettings::MinPeakNits is
	 * 1000, so a panel that reports, say, 400 nits gets a returned peak of 1000
	 * even when paper white is 100. That is deliberate: the settings class's own
	 * SetPeakNits clamps into the same [Min, Max] range on the way in
	 * (GNGameUserSettings.cpp:1558-1566), so returning a number below the floor
	 * would describe a value the product cannot store. The floor is a policy
	 * guarantee ("a peak page always exists above paper white"), and the reported
	 * display maximum is information, not a veto. The earlier version of this
	 * comment named only the paper-white case, which is why the floor case read
	 * as a bug.
	 *
	 * NON-FINITE, and this is where a float-to-integer conversion was UNDEFINED
	 * BEHAVIOUR ([conv.fpint]): both floats reach a CeilToInt/FloorToInt, and both NaN
	 * and ±Inf — and a merely very large finite value — are outside int32's range. On
	 * MSVC x64 it merely happens to survive as INT_MIN (GenericPlatformMath.h:357-362)
	 * and be absorbed by the Max, which is luck rather than a property. Both are now
	 * scrubbed first, and to the same numbers ClampPaperWhiteNits and SignalToNits
	 * scrub the same bad input to, so one corrupt float cannot mean three different
	 * things inside one namespace:
	 *   * a non-finite DISPLAY peak takes the 1-nit floor a 0-nit report already gets;
	 *   * a non-finite PAPER WHITE takes 0, i.e. there is no paper white to sit above,
	 *     so the floor is the policy minimum InMinNits and the result is always >=
	 *     InMinNits.
	 * Both conversions are additionally capped at the top of the ST.2084 mastering
	 * range, which is as much luminance as this project can express.
	 */
	GRANDPANIGHT_API int32 ClampPeakNits(int32 InNits, float InPaperWhiteNits, int32 InMinNits, int32 InMaxNits, float InDisplayPeakNits);

	/**
	 * Clamp a whole pair, reporting whether anything moved. bWasClamped is also true
	 * when a non-finite input was replaced by a policy fallback, so the UI can say the
	 * number on screen is not something the player measured.
	 */
	GRANDPANIGHT_API FClampedCalibration ClampCalibration(
		float InPaperWhiteNits, int32 InPeakNits,
		float InMinPaperWhiteNits, float InMaxPaperWhiteNits,
		int32 InMinPeakNits, int32 InMaxPeakNits,
		float InDisplayPeakNits);

	/**
	 * The luminance ceiling to measure against, given what the RHI reported for
	 * the attached displays. On SDR this resolves to SDR_REFERENCE_WHITE_NITS,
	 * which is what makes the SDR branch work on a panel that reports no HDR:
	 * the read-back is still real, it is simply expressed against 100 nits.
	 *
	 * NON-FINITE: on the HDR branch a NaN or negative panel report resolves to the
	 * SDR reference white, the same fallback a 0-nit report already gets, because a
	 * panel saying "not a number" has said nothing about how bright it is and this
	 * value scales every measurement taken against it. A +Inf is a real off-the-scale
	 * claim and is held at the top of the mastering range. The old
	 * FMath::Max(SDR_REFERENCE_WHITE_NITS, InPanelMaxNits) returned NaN, because
	 * Max(A, NaN) is NaN (GenericPlatformMath.h:949).
	 */
	GRANDPANIGHT_API float ResolveDisplayPeakNits(float InPanelMaxNits, bool bInHDRActive);
}

/** The calibration screen's own buttons, so their labels are read from
 *  UMETA(DisplayName) like every other label in this project rather than typed
 *  into a format string. Same rule the menu followed (GNMenuWidget.h).
 *
 *  UseTyped is not one of the four buttons the C++ tree builds: the measured
 *  layout ends at y = 712 of 720 (GNNitCalibrationWidget.inl:334), so a fifth
 *  button would clip the screen, and the typed value is submitted by
 *  HandleManualTextCommitted on Enter instead. The member is kept as the
 *  WBP-facing name for a host that has the vertical room and wants a button. */
UENUM(BlueprintType)
enum class EGNCalibButton : uint8
{
	Measure		UMETA(DisplayName = "Measure"),
	Next			UMETA(DisplayName = "Next"),
	Apply		UMETA(DisplayName = "Apply"),
	Cancel		UMETA(DisplayName = "Cancel"),
	UseTyped	UMETA(DisplayName = "Use Typed Value")
};

/** Which page of the calibration the player is on. SDR is deliberately first. */
UENUM(BlueprintType)
enum class EGNCalibStep : uint8
{
	/**
	 * SDR: the darkest the scene is allowed to get. Real control:
	 * r.DefaultFeature.AutoExposure.Bias, in EV (SceneView.cpp:196-199).
	 */
	SDR_SetBlackPoint		UMETA(DisplayName = "SDR 1/4 — Scene Level (black point)"),

	/**
	 * SDR: how bright the game's white reads against the room. Same engine
	 * control as above, judged against the white patch rather than the black
	 * one, because on SDR the engine exposes ONE exposure control and inventing a
	 * second would be a fake slider. The measured nits are what this step records.
	 */
	SDR_SetPaperWhite		UMETA(DisplayName = "SDR 2/4 — Paper White"),

	/**
	 * SDR: the highlight transfer, i.e. how the top of the range rolls off before
	 * it clips. Real control: r.HDR.Display.OutputDevice, restricted to the three
	 * LDR ordinals (RenderCore.cpp:342-356, GenericPlatformMisc.h:472-486).
	 */
	SDR_SetPeakWhite		UMETA(DisplayName = "SDR 3/4 — Highlight Transfer"),

	/** SDR: read the ramp back and report black, paper white and clipping. */
	SDR_Verify				UMETA(DisplayName = "SDR 4/4 — Verify"),

	/** HDR: paper white, through UGNGameUserSettings::SetPaperWhiteNits. */
	HDR_SetPaperWhite		UMETA(DisplayName = "HDR 1/3 — Paper White"),

	/** HDR: peak luminance, through UGNGameUserSettings::SetPeakNits. */
	HDR_SetPeakWhite		UMETA(DisplayName = "HDR 2/3 — Peak Brightness"),

	/** HDR: read the patch back through the HDR output format and report nits. */
	HDR_Verify				UMETA(DisplayName = "HDR 3/3 — Verify"),

	/** No page. The screen is closed or waiting on Apply / Cancel. */
	Done					UMETA(DisplayName = "Done")
};

/**
 * The calibration screen's C++ half.
 *
 * Lifecycle, in the order the four public entry points are meant to be called:
 *   BeginCalibration()          pick the branch, snapshot everything, show step 1
 *   SetWorking*()               the UMG sliders call these; they apply live
 *   MeasurePatchNits()          the UMG calls this with the patch's position
 *   AdvanceToNextStep()         record what the current step measured, turn the page
 *   ApplyCalibrationAndClose()  commit, persist, fire OnApplied
 *   CancelCalibration()         restore the snapshot EXACTLY, fire nothing
 *
 * Cancel is the one that must never be wrong. An HDR swapchain change can
 * black-flash, so the revert path has to exist and be exact, which is why the HDR
 * snapshot lives in UGNGameUserSettings (BeginHDROutputCalibration /
 * RevertHDROutputCalibration, GNGameUserSettings.h:593-600) and the SDR snapshot
 * lives here — the settings class does not own those two cvars, so nothing else
 * would restore them.
 */
UCLASS(Blueprintable)
class GRANDPANIGHT_API UGNNitCalibrationWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	// --- required surface ---------------------------------------------------

	/**
	 * Start the session. Chooses the branch, snapshots every value it is about
	 * change, and fires OnStepChanged (plus OnSDRFallbackNotice on the SDR
	 * branch). Safe to call twice: the second call is a no-op.
	 */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void BeginCalibration();

	/**
	 * Finish the current page. Takes the current step's measurement, stores it,
	 * and turns to the next page of the same branch. From the branch's last page
	 * this goes to Done without applying anything — applying is a separate,
	 * deliberate press of ApplyCalibrationAndClose().
	 */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void AdvanceToNextStep();

	/** Restore every snapshotted value exactly and close. Applies nothing new.
	 *  "Close" is RemoveFromParent() on this widget in this function. The built
	 *  tree's Cancel button routes through HandleCancel, which additionally calls
	 *  NotifyClosed() so the owning menu clears its CalibrationWidget pointer; that
	 *  call cannot live HERE because the menu reaches this function from its own
	 *  CloseNitsCalibration (see NotifyClosed). Before W99/RV11 the screen stayed up
	 *  with every control inert, and the only exit was Esc, which also closed the
	 *  settings page behind it (RV11-H5). */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void CancelCalibration();

	/** Commit the measured values, persist them, fire OnApplied, close.
	 *
	 *  Persist means, on the HDR branch, the settings class's own SaveConfig path,
	 *  and on the SDR branch the engine's [SystemSettings] section of GEngineIni —
	 *  the section FSystemSettings::Initialize reads at boot (SystemSettings.cpp:31,
	 *  :223). Nothing persisted the SDR pair before W99/RV11 (RV11-H4), because
	 *  SaveConfig cannot write a bare cvar that is not one of its UPROPERTY(config)
	 *  fields. Also refuses to run from any page but Done (RV11-L3).
	 *
	 *  Close is NotifyClosed(): RemoveFromParent(), or the owning menu's own
	 *  CloseNitsCalibration when a UGNMenuSystem owns this widget, which also clears
	 *  the menu's pointer and restores its input mode (RV11-H5). */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void ApplyCalibrationAndClose();

	UFUNCTION(BlueprintPure, Category = "Calibration")
	EGNCalibStep GetCurrentStep() const { return CurrentStep; }

	/**
	 * Real runtime HDR detection. True only when BOTH gates pass:
	 *   - the attached display can actually do HDR, which is
	 *     UGNGameUserSettings::IsHDRDisplayCapable (GNGameUserSettings.h:771) and
	 *     nothing else — it resolves to GRHISupportsHDROutput, the raw DXGI
	 *     verdict (GNGameUserSettings.cpp:2004-2011), and
	 *   - the project permits HDR (IsHDRAllowed, HDRHelper.h:9). On this box that
	 *     is false: r.AllowHDR is ECVF_ReadOnly with default 0
	 *     (RenderCore.cpp:321-327) and this project never sets it.
	 * IsHDRBlockedByProjectPolicy() separates the two so the UI can say which.
	 *
	 * ⚠ THE DISPLAY GATE IS NOT IsHDRAvailable(), AND THIS FUNCTION'S NAME SAYS
	 * NOTHING ABOUT THAT. UGNGameUserSettings::IsHDRAvailable
	 * (GNGameUserSettings.h:706) is UGameUserSettings::SupportsHDRDisplayOutput
	 * (GameUserSettings.h:387), whose entire body is
	 *     #if PLATFORM_USES_DYNAMIC_HDR_SETTING  return true;
	 *     #else                                  return GRHISupportsHDROutput;
	 * (GameUserSettings.cpp:1145-1152) with PLATFORM_USES_DYNAMIC_HDR_SETTING
	 * defined to 1 on Windows (HAL/Windows/WindowsPlatform.h:103), not 0. The
	 * #else is the console path, where the platform owns the setting, so on this
	 * target the DXGI verdict is never consulted and the predicate is a constant
	 * true — "yes" on a box that cannot do HDR. Gating on it silently walks the
	 * HDR branch and calibrates nothing. Full derivation and the log line that
	 * hid it: GNGameUserSettings.h:708-749.
	 *
	 * It is equally deliberately NOT IsHDRActive() / IsHDROutputCalibrationSupported
	 * (GNGameUserSettings.h:782), which ask whether HDR is ON RIGHT NOW. This
	 * branch exists to turn it on, so gating an enable on the post-enable state
	 * makes HDR permanently unrequestable on a real panel with the switch off.
	 *
	 * The name of this function is kept anyway, because it is a BlueprintPure and
	 * a UMG binding to it by name would break on a rename. Read the gates, not
	 * the name.
	 */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool IsHDRAvailable() const;

	/**
	 * True when the PROJECT has HDR switched off in configuration, whatever the
	 * display can do. That is `!IsHDRAllowed()` (HDRHelper.h:9), and on this
	 * project it is true, because r.AllowHDR is ECVF_ReadOnly with default 0
	 * (RenderCore.cpp:321-327) and is not set anywhere in DefaultEngine.ini.
	 *
	 * It is a separate query from IsHDRAvailable() because the two gates need
	 * different copy and different fixes: "your panel reports no HDR" is
	 * unfixable in settings, while "the game has HDR compiled out" is one ini
	 * line away. Folding the display check in here would make the two
	 * indistinguishable, which is the whole reason the query is separate.
	 */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool IsHDRBlockedByProjectPolicy() const;

	/**
	 * False when the framebuffer read-back is not currently possible — Slate not
	 * up, or this widget not yet in a live window. When false, the screen must
	 * fall back to SubmitManualNits() and the UI has to say the number is typed
	 * rather than measured. A read-back that cannot be trusted is worse than no
	 * read-back, so this never guesses.
	 */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool IsReadBackAvailable() const;

	// --- BlueprintImplementableEvent hooks ---------------------------------

	/**
	 * A page turned. The blueprint swaps the patch and the instruction text.
	 *
	 * ⚠ Instruction is passed EMPTY and that is deliberate, not a stub. The
	 * project's rule is that the UI lane owns every player-facing string: see
	 * UGNGameUserSettings::IsAAModeResolutionDriven (GNGameUserSettings.h:355-362),
	 * which declines to supply copy for exactly this reason — "every menu string
	 * in this project is still [DRAFT] and unapproved (UI_SPEC.md §2), so writing
	 * English prose into the C++ lane would be inventing copy that the UI lane
	 * owns". A step enum and its DisplayName are enough for the blueprint to pick
	 * the right localized row out of the string table.
	 */
	UFUNCTION(BlueprintImplementableEvent, Category = "Calibration")
	void OnStepChanged(EGNCalibStep NewStep, const FText& Instruction);

	/** A measurement landed. Only ever fires for a REAL read-back or an explicit
	 *  SubmitManualNits — never for a value the widget assumed. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Calibration")
	void OnMeasuredValue(float Nits);

	/** Committed. The two numbers are what was actually written and persisted. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Calibration")
	void OnApplied(float PaperWhiteNits, float PeakNits);

	/**
	 * The SDR branch was chosen. The blueprint uses this to explain WHY — a panel
	 * that reports no HDR, a project that has HDR switched off, or both — because
	 * "HDR is off" without a reason is the kind of silence players read as a bug.
	 */
	UFUNCTION(BlueprintImplementableEvent, Category = "Calibration")
	void OnSDRFallbackNotice();

	// --- live controls the UMG sliders drive -------------------------------
	// Each applies immediately, because a calibration the player cannot see
	// change is not a calibration. Each is also what Cancel has to undo, which is
	// why the pre-session value is snapshotted in BeginCalibration().

	/** SDR pages 1 and 2. EV offset on the scene, clamped to [-2, +2]. */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void SetWorkingExposureBiasEv(float InEV);

	/** SDR page 3. LDR ordinal of r.HDR.Display.OutputDevice: 0 sRGB, 1 Rec.709,
	 *  2 explicit gamma. HDR ordinals are refused on an SDR display — offering
	 *  them would be offering a switch that cannot do anything. */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void SetWorkingOutputTransfer(int32 InLDROrdinal);

	/**
	 * HDR pages 1 and 2, pushed live through the settings class.
	 *
	 * On the SDR branch the paper-white page reuses the exposure control, so the
	 * argument is an EV OFFSET, not nits — and this function must not write it into
	 * WorkingPaperWhiteNits (W99/RV11-L5). That field is a nits value seeded from
	 * the persisted HDR configuration and read by GetWorkingPaperWhiteNits(); an EV
	 * offset stored there is a number a WBP slider can display as luminance, and it
	 * is not restored by Cancel either. On SDR the assignment is skipped and only
	 * WorkingExposureBiasEv moves.
	 */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void SetWorkingPaperWhiteNits(float InNits);

	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void SetWorkingPeakNits(int32 InNits);

	// --- measurement --------------------------------------------------------

	/**
	 * Read the centre of the white patch back off the framebuffer and convert it
	 * to nits. Coordinates are in THIS WIDGET's pixels, matching the widget-local
	 * rect that FSlateApplication's screenshot path expects — TakeScreenshotCommon
	 * offsets the rect by this widget's absolute position minus the window's own
	 * (SlateApplication.cpp:4521-4524, UE 5.9). Fires OnMeasuredValue on success.
	 *
	 * The chain, every link re-read against the installed UE 5.9 tree:
	 *   FSlateApplication::TakeHDRScreenshot(Widget, InnerWidgetArea, OutColorData,
	 *   OutSize) — SlateApplication.h:1098, implemented SlateApplication.cpp:4556.
	 *   It reads the Slate OUTPUT texture, which is the swapchain itself (it is
	 *   given Present access at SlateRHIRenderer.cpp:1172) AFTER the UI has been
	 *   composited into it (SlateRHIRenderer.cpp:1153-1159). So the number is the
	 *   signal the display is actually being sent, patch included, which is the
	 *   only version of this measurement that is worth anything.
	 *   The read is RHICmdList.ReadSurfaceData(..., RCM_MinMax) into a
	 *   TArray<FLinearColor> (SlateRHIRenderer.cpp:1200). Both formats the D3D12
	 *   swapchain can be are readable by that path: PF_B8G8R8A8 on SDR
	 *   (RHISurfaceDataConversion.h:795) and PF_FloatRGBA on HDR
	 *   (:805, and PF_FloatRGBA is the format D3D12 gives an HDR swapchain —
     *   WindowsD3D12Viewport.cpp:429). PF_PLATFORM_HDR_0 is NOT in that table
	 *   and falls through to checkf(0) at RHISurfaceDataConversion.h:914, so
	 *   this is safe on D3D12 only because D3D12 does not use that format.
	 *   ConvertPixelDataToSCRGB then applies exactly the transform the engine
	 *   applies to its own HDR screenshots (HDRHelper.h:37, RenderCore.cpp:1084;
	 *   called at GameViewportClient.cpp:2446 and :2409). Its branches — only the
	 *   two ST2084 formats are decoded, everything else passes through untouched —
	 *   are the engine's own statement of what the read-back contains, so this
	 *   class defers to it rather than re-deciding from the format enum.
	 *   Finally the linear value is scaled by 80 for HDR (scRGB reference white,
	 *   RenderCore.cpp:1095) or by the viewport's own reported white for SDR
	 *   (FViewport::GetMaximumLuminanceInNits, SceneViewport.h:288, which is 100
	 *   on an SDR display — RenderCore.cpp:620).
	 *
	 * ⚠ The sample that comes out of this chain is ALREADY LINEAR in both cases and
	 * is not decoded again; see GNNit::ESignalEncoding for the two constructors
	 * that prove it (Color.h:838-842 and RenderCore.cpp:1091-1095).
	 *
	 * There is no check() and no ensure() on this path, and the earlier version of
	 * this paragraph claimed one that does not exist (W99/RV11-L4). It said
	 * TakeHDRScreenshot calls GeneratePathToWidgetChecked, whose check(bWasFound)
	 * would be fatal, and that the pre-flight makes it unreachable. In UE 5.9 the
	 * screenshot path is TakeHDRScreenshot (SlateApplication.cpp:4556) ->
	 * TakeScreenshotCommon (:4504), which opens with the NON-asserting
	 * GeneratePathToWidgetUnchecked (:4509) and simply returns false when the
	 * widget has no visible path (:4510-4513). GeneratePathToWidgetChecked does
	 * exist (:3406), but nothing in this chain calls it.
	 *
	 * The pre-flight below is kept for the reason that IS true: it answers "is
	 * this widget in a live window" separately from "did the renderer produce a
	 * read-back", and it applies exactly the predicate the engine will apply one
	 * call later. It is a diagnostic split, not fatal-avoidance.
	 *
	 * @return false when no measurement was taken; the caller must then use
	 *         SubmitManualNits() and say so on screen.
	 */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	bool MeasurePatchNits(FVector2D LocalCenterPx, FVector2D LocalHalfExtentPx);

	/**
	 * Manual entry, for when IsReadBackAvailable() is false. Marked as manual in
	 * the UI and recorded as such, so a typed number is never presented as a
	 * measurement.
	 */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void SubmitManualNits(float Nits);

	/** True when the last number came from the player rather than the GPU. */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool IsLastMeasurementManual() const { return bLastMeasurementManual; }

	// --- read-only state for the UI ----------------------------------------

	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool IsCalibrationActive() const { return bCalibrationActive; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool IsUsingHDRBranch() const { return bUsingHDRBranch; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetWorkingExposureBiasEv() const { return WorkingExposureBiasEv; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	int32 GetWorkingOutputTransfer() const { return WorkingOutputTransfer; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetWorkingPaperWhiteNits() const { return WorkingPaperWhiteNits; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	int32 GetWorkingPeakNits() const { return WorkingPeakNits; }

	/** The ceiling the clamp policy will not exceed, from the attached display. */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetDisplayPeakNitsCeiling() const { return DisplayPeakNitsCeiling; }

	/** Last number the read-back or the player produced, in nits. */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetLastMeasuredNits() const { return LastMeasuredNits; }

	// What each page filed, in nits; 0 means that page was skipped. These exist
	// because MeasuredBlackNits had no reader at all — the verify page showed
	// LastMeasuredNits like every other page, so the one page that exists to
	// report the three readings reported none of them (W99/RV11-M4). The verify
	// page in the built tree reads all three through these.

	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetMeasuredBlackNits() const { return MeasuredBlackNits; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetMeasuredPaperWhiteNits() const { return MeasuredPaperWhiteNits; }

	UFUNCTION(BlueprintPure, Category = "Calibration")
	float GetMeasuredPeakNits() const { return MeasuredPeakNits; }

	/**
	 * True when a cvar write did not survive its own read-back. The settings class
	 * reports the same class of thing for its own cvars through
	 * DidLastApplyTakeEffect(); this is the SDR branch's equivalent.
	 *
	 * The writers use ECVF_SetByGameOverride (0x09, IConsoleManager.h:173). They
	 * used ECVF_SetByGameSetting (0x03) until W99/RV11, and on THIS project that
	 * write was refused 100% of the time: r.DefaultFeature.AutoExposure.Bias is
	 * set in [/Script/Engine.RendererSettings] (Config/DefaultEngine.ini:259),
	 * which LaunchEngineLoop applies at ECVF_SetByProjectSetting 0x04
	 * (LaunchEngineLoop.cpp:2829) — stronger than 0x03, so CanChange rejected it
	 * (ConsoleManager.cpp:275-312). The refusal is logged to LogConsoleManager
	 * (Verbose for a hand-edited ini incumbent at :296, Warning otherwise at
	 * :307) and never reaches the player. The read-back is what this class acts
	 * on, and the built tree now renders the verdict instead of recording it
	 * silently (W99/RV11-M5).
	 */
	UFUNCTION(BlueprintPure, Category = "Calibration")
	bool DidLastWriteTakeEffect() const { return bLastWriteVerified; }

	// --- the visual tree, built in C++ --------------------------------------
	//
	// This class used to be a finished state machine with NOTHING to show: four
	// BlueprintImplementableEvents that no Blueprint implemented, and a state
	// machine that advanced correctly while the screen stayed blank. That is the
	// same failure the menu had - a healthy model and no pixels - and it is
	// fixed the same way, by building the tree here in C++ rather than waiting
	// for a Widget Blueprint this project cannot author.
	//
	// Two traps, both learned the hard way in GNMenuWidget:
	//   1. Build in Initialize(), NEVER in NativeConstruct(). RebuildWidget reads
	//      WidgetTree->RootWidget and only calls Initialize when !bInitialized.
	//   2. Self-heal a missing WidgetTree rather than returning on it, because
	//      every NewObject path (tests, editor utilities) arrives with none and
	//      a silent return is a blank screen that reports success.
	//
	// THE PATCH MUST CARRY NO TEXT. MeasurePatchNits samples the centre of this
	// widget's framebuffer, so anything drawn in the middle of the patch -
	// including a number, a label, or an outline - lands inside the sample and
	// corrupts the reading it exists to take. That is why the patch is a plain
	// block and every other element is laid out around it.

	/** Ensures the tree exists and returns whether it does. Public, and not a
	 *  wrapper for Initialize, which is protected on UUserWidget. */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	bool EnsureTree();

	/** How many widgets the tree actually built. 0 means the screen would be
	 *  blank, which is the failure this whole section exists to prevent. */
	UFUNCTION(BlueprintCallable, Category = "Calibration")
	int32 GetBuiltWidgetCount() const;

	// --- the buttons, in C++ rather than in a graph -------------------------
	// Declared as an enum so their labels are read from UMETA(DisplayName) the
	// same way every other label in this project is, instead of being retyped
	// into a format string. The menu did the same; see GNMenuWidget.h.

	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void HandleMeasure();

	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void HandleNext();

	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void HandleCancel();

	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void HandleApply();

	UFUNCTION(BlueprintCallable, Category = "Calibration")
	void HandleManualSubmit();

	/**
	 * The committed-text handler the built tree binds to UEditableTextBox::
	 * OnTextCommitted (EditableTextBox.h:34, :146). Without it the typed fallback
	 * was dead UI: the box accepted a number and nothing consumed it, because
	 * HandleManualSubmit had no caller and there is no "Use Typed Value" button in
	 * this layout (W99/RV11-M3). Fires on Enter and on focus loss; OnCleared is
	 * ignored. Parses and submits through the same clamp the measured path uses.
	 */
	UFUNCTION()
	void HandleManualTextCommitted(const FText& InText, ETextCommit::Type CommitMethod);

	/** C++ side of the four hooks above.
	 *
	 *  These are NOT `Func_Implementation` overrides. That was the first
	 *  attempt and it cannot work here: UHT emits no virtual `_Implementation`
	 *  for a BlueprintImplementableEvent, and
	 *  `E:\GNight\Intermediate\Build\Win64\UnrealEditor\Inc\GrandpaNight\UHT\GNNitCalibration.generated.h`
	 *  contains no `_Implementation` and not one of the four event names, so
	 *  declaring them with `override` fails C3668 "did not override any base
	 *  class methods".
	 *
	 *  So the display is refreshed at the state-transition sites themselves,
	 *  which is where the refresh belongs anyway, and the BlueprintImplementableEvent
	 *  is still fired for a future WBP to react to. A hook that fires into
	 *  nothing is what left this screen blank while the class reported the right
	 *  step; the fix is to stop depending on the hook, not to redefine it. */
	void RefreshDisplay();

protected:
	virtual bool Initialize() override;

	/** Builds the tree. Named apart from Initialize because EnsureTree and the
	 *  self-heal both reach it. */
	void BuildWidgetTree();

	/** Branch selection + snapshots + step 1. Split out so both the explicit
	 *  Begin and the first Measure can reach it.
	 *
	 *  Returns false — and does NOT start anything — when this session has already
	 *  finished (Done after Apply or Cancel). Without that refusal every working
	 *  setter silently re-entered calibration from the Done screen: on SDR it reset
	 *  CurrentStep to page 1 and discarded the reported result, and on HDR it took
	 *  a NEW pre-session snapshot of the post-apply state, so Cancel could no
	 *  longer return to the original session (W99/RV11-M6). A finished session is
	 *  restarted only by BeginCalibration(), which the menu calls when it opens a
	 *  fresh widget. */
	bool EnsureSessionStarted();

	/** Push the working HDR values into the settings class and force the cvar
	 *  sink to run, so the change is visible this frame. */
	void PushWorkingHdrValues();

	/** Write the SDR working values once more at their final values and verify by
	 *  read-back. PERSISTENCE is not here: it is ApplyCalibrationAndClose's, which
	 *  writes the pair into [SystemSettings] (W99/RV11-H4). */
	void CommitSDRValues();

	/** The luminance ceiling from the attached displays, in nits. */
	float QueryDisplayPeakNitsCeiling() const;

	/** True when this widget is reachable in a live Slate window — the same
	 *  predicate TakeScreenshotCommon applies with GeneratePathToWidgetUnchecked
	 *  (SlateApplication.cpp:4509). It does NOT guard a fatal: there is no checked
	 *  lookup on the 5.9 screenshot path (W99/RV11-L4). It splits "not in a
	 *  window" from "no read-back produced", which are different refusals. */
	bool IsWidgetInLiveWindow() const;

	/** Set a cvar at ECVF_SetByGameOverride (0x09) and read it back. 0x09 is the
	 *  only class that outranks both this project's RendererSettings entry (0x04)
	 *  and a device profile (0x07); see WriteCVarFloat's definition. */
	bool WriteCVarFloat(const TCHAR* Name, float Value);
	bool WriteCVarInt(const TCHAR* Name, int32 Value);

	/**
	 * Close this screen as far as the host menu is concerned (W99/RV11-H5).
	 *
	 * When a UGNMenuSystem owns this widget it calls the menu's own public
	 * CloseNitsCalibration(), which drops the widget AND clears the menu's
	 * CalibrationWidget pointer and re-applies its input mode. Self-removing alone
	 * would leave that pointer stale, and OpenNitsCalibration refuses a second open
	 * on a non-null pointer — the calibration row would be a dead no-op for the rest
	 * of the menu session.
	 *
	 * ⛔ CALL THIS ONLY FROM ApplyCalibrationAndClose AND HandleCancel. The menu
	 * itself closes through CloseNitsCalibration -> CancelCalibration, and it
	 * dereferences its own CalibrationWidget pointer on the statement AFTER that
	 * call — so a nested CloseNitsCalibration from inside CancelCalibration would
	 * null the pointer and crash the outer frame. Neither Apply nor our own Cancel
	 * button is ever reached from the menu, which is what makes this call safe.
	 *
	 * With no menu (automation, a bare WBP host) it falls back to
	 * RemoveFromParent(), so the widget still closes.
	 */
	void NotifyClosed();

	// --- step table ---------------------------------------------------------
	// The page order is data, not control flow: two branches that differ, one
	// advance function.
	static EGNCalibStep FirstStepOfBranch(bool bInHDR);
	static EGNCalibStep NextStepInBranch(EGNCalibStep InStep, bool bInHDR);

	// --- session state (all transient; nothing here is a UPROPERTY) ---------
	EGNCalibStep CurrentStep = EGNCalibStep::SDR_SetBlackPoint;
	bool bCalibrationActive = false;
	bool bUsingHDRBranch = false;
	bool bLastMeasurementManual = false;
	bool bLastWriteVerified = true;

	/** Display ceiling, sampled at BeginCalibration and on every measurement. */
	float DisplayPeakNitsCeiling = GNNit::SDR_REFERENCE_WHITE_NITS;

	// SDR working + snapshot.
	float WorkingExposureBiasEv = 0.0f;
	float SavedExposureBiasEv = 0.0f;
	int32 WorkingOutputTransfer = 0;
	int32 SavedOutputTransfer = 0;

	// HDR working values. The SNAPSHOT is not here on purpose: it belongs to
	// UGNGameUserSettings (BeginHDROutputCalibration), so there is exactly one
	// copy and Cancel cannot restore the wrong one.
	float WorkingPaperWhiteNits = GNNit::HDR_REFERENCE_WHITE_NITS;
	int32 WorkingPeakNits = 1000;

	// What the pages actually measured, and what gets applied.
	float MeasuredBlackNits = 0.0f;
	float MeasuredPaperWhiteNits = 0.0f;
	float MeasuredPeakNits = 0.0f;
	float LastMeasuredNits = 0.0f;

	// --- the tree -----------------------------------------------------------
	// UPROPERTY because these are UObjects the garbage collector does not know
	// are referenced otherwise. Patch is deliberately a Border rather than a
	// TextBlock-containing widget: see the note above about not drawing over it.
	UPROPERTY(Transient) TObjectPtr<UBorder> Patch;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> StepText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ValueText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> NoticeText;
	UPROPERTY(Transient) TObjectPtr<UEditableTextBox> ManualEntry;
	UPROPERTY(Transient) TObjectPtr<UButton> MeasureButton;
	UPROPERTY(Transient) TObjectPtr<UButton> NextButton;
	UPROPERTY(Transient) TObjectPtr<UButton> ApplyButton;
	UPROPERTY(Transient) TObjectPtr<UButton> CancelButton;
	bool bTreeBuilt = false;
};
