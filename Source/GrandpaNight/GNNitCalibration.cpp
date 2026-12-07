// Night with Grandpa — in-game display calibration screen, implementation.
//
// Read GNNitCalibration.h first: every design decision and every engine
// citation for this feature lives in that header's comment block, and this file
// only implements it. The short version of what is verified here and how:
//
//   HDR detection   UGNGameUserSettings::IsHDRDisplayCapable (GNGameUserSettings.h:771)
//                   -> GRHISupportsHDROutput, assigned in exactly one place,
//                      FD3D12DynamicRHI::SetupDisplayHDRMetaData, from whether the
//                      output advertises DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020
//                      (WindowsD3D12Device.cpp:594), re-read on every display
//                      change (:636). On this machine false for both panels.
//
//                   ⛔ AND NOT UGameUserSettings::SupportsHDRDisplayOutput, which
//                   this file used to gate on. That is
//                       #if PLATFORM_USES_DYNAMIC_HDR_SETTING  return true;
//                       #else                                  return GRHISupportsHDROutput;
//                   (GameUserSettings.cpp:1145-1152), and the macro is 1 on Windows
//                   (HAL/Windows/WindowsPlatform.h:103), so the #else is the console
//                   branch and the DXGI verdict is never read. It answers "yes" on a
//                   machine whose two panels both report no HDR. Derivation:
//                   GNGameUserSettings.h:708-749.
//
//   Project policy  IsHDRAllowed (HDRHelper.h:9) reading r.AllowHDR, which is
//                   ECVF_ReadOnly default 0 (RenderCore.cpp:321-327).
//   Panel ceiling   RHIGetDisplaysInformation (DynamicRHI.h:1336) returning
//                   FDisplayInformation::MaximumLuminanceInNits (HDRHelper.h:44).
//   Read-back       FSlateApplication::TakeHDRScreenshot (SlateApplication.h:1098)
//                   + ConvertPixelDataToSCRGB (HDRHelper.h:37), the same pair
//                   UGameViewportClient::ProcessScreenShots uses at
//                   GameViewportClient.cpp:2408-2409.
//   Persistence     UGameUserSettings::SaveSettings (GameUserSettings.h:311,
//                   GameUserSettings.cpp:672) and the project's own
//                   ApplyHDRSettings (GNGameUserSettings.h:591) for the HDR
//                   fields; the SDR pair is written into [SystemSettings] of
//                   GEngineIni, the engine's own boot-time cvar channel
//                   (SystemSettings.cpp:31, :223).
//
// NOT INVENTED, because it does not exist in 5.8.3: r.GammaMode, r.Tonemapper,
// EGammaMode. See the header.

#include "GNNitCalibration.h"

#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GNGameUserSettings.h"
#include "GNMenuSystem.h"
#include "HAL/IConsoleManager.h"
#include "HDRHelper.h"
#include "Misc/ConfigCacheIni.h"
#include "Slate/SceneViewport.h"

// r.DefaultFeature.AutoExposure.Bias — TAutoConsoleVariable<float>, default 1.0
// (Runtime/Engine/Private/SceneView.cpp:196-199). This project's DefaultEngine.ini
// :259 sets it to 1.0, matching the engine default — and because that entry sits
// in [/Script/Engine.RendererSettings], the engine applies it at
// ECVF_SetByProjectSetting (0x04, LaunchEngineLoop.cpp:2829). That is why the
// writers below use ECVF_SetByGameOverride (0x09) and not ECVF_SetByGameSetting
// (0x03): 0x03 is weaker than 0x04 and every write was refused on this project.
//
// r.HDR.Display.OutputDevice — TAutoConsoleVariable<int32>, RenderCore.cpp:342-356.
// On an SDR display only the three LDR ordinals are offered; see
// EDisplayOutputFormat at Core/Public/GenericPlatform/GenericPlatformMisc.h:472-486
// (0 SDR_sRGB, 1 SDR_Rec709, 2 SDR_ExplicitGammaMapping, 3.. HDR).
static const TCHAR* GNAutoExposureBiasCVar = TEXT("r.DefaultFeature.AutoExposure.Bias");
static const TCHAR* GNOutputDeviceCVar = TEXT("r.HDR.Display.OutputDevice");

/** Highest LDR ordinal of EDisplayOutputFormat, i.e. SDR_ExplicitGammaMapping. */
static constexpr int32 GNMaxLDROutputOrdinal = 2;

/**
 * Persist the SDR calibration pair into the engine's own [SystemSettings] section
 * of GEngineIni. W99/RV11-H4: Apply used to leave the SDR branch unpersisted, so
 * the only reachable branch's calibration was gone on relaunch.
 *
 * WHY THIS CHANNEL. The two values are console variables, not UPROPERTY(config)
 * fields, so UGameUserSettings::SaveConfig cannot carry them. [SystemSettings] is
 * the engine's own cvar persistence channel: FSystemSettings::Initialize reads it
 * from GEngineIni at boot (SystemSettings.cpp:31, :223) and applies each entry at
 * ECVF_SetBySystemSettingsIni (0x05, :80). The writers use 0x09, which still
 * outranks the 0x05 boot value, so a later calibration move is not locked out by
 * what this function saved.
 *
 * Returns false when the write could not be flushed to disk — the verdict is
 * folded into bLastWriteVerified, because "applied" must not claim durability it
 * does not have. GEngineIni is the WRITABLE user engine ini (Saved/Config/...),
 * never the read-only project Config/DefaultEngine.ini.
 */
static bool PersistSDRCalibrationToConfig(float ExposureBiasEv, int32 OutputTransfer)
{
	if (GConfig == nullptr || GEngineIni.IsEmpty())
	{
		return false;
	}

	GConfig->SetFloat(TEXT("SystemSettings"), GNAutoExposureBiasCVar, ExposureBiasEv, GEngineIni);
	GConfig->SetInt(TEXT("SystemSettings"), GNOutputDeviceCVar, OutputTransfer, GEngineIni);

	// Flush(false) keeps the cache entry and writes this file through to disk.
	// Its return value is SaveBranch's success (ConfigCacheIni.h:1395), which is
	// the only signal available that the bytes reached the file.
	return GConfig->Flush(false, GEngineIni);
}

// ---------------------------------------------------------------------------
// GNNit — the pure maths. No UObject, no world, no RHI, no Slate.
//
// WHAT THE WIDGET CALLS, AND WHAT DOES NOT. This namespace is a library, not a
// private helper, and the two halves have different consumers:
//   Called by UGNNitCalibrationWidget — SignalToNits, AverageLinearLuminance,
//     ClampExposureBiasEv, ClampPaperWhiteNits, ClampPeakNits, ClampCalibration,
//     ResolveDisplayPeakNits, NitsFromEVOffset.
//   Deliberately NOT called by the widget — PQToNits, NitsToPQ, SRGBToLinear,
//     LinearToSRGB, LuminanceToEV100, EV100ToLuminance, EVOffsetFromNits. The
//     transfer functions are absent from the measurement path because the sample
//     is already linear when it arrives (see ESignalEncoding, and the two
//     constructors that prove it), and the EV pair is present so the unit tests
//     can pin the round trips the widget's derived values depend on. They are
//     declared and defined, not dead branches: nothing here is unreachable, and
//     every one of them has a consumer outside this translation unit.
// ---------------------------------------------------------------------------

namespace GNNit
{
	// ST.2084 inverse-EOTF constants, quoted from the engine's own
	// ST2084ToLinear (Runtime/RenderCore/Private/RenderCore.cpp:1065-1082), which
	// is `static inline` in a .cpp and not exported. The trailing comment on each
	// is the engine's own rationalisation of where the constant comes from.
	static constexpr float PQ_m1 = 0.1593017578125f;      // = 2610./4096. * .25
	static constexpr float PQ_m2 = 78.84375f;              // = 2523./4096. * 128
	static constexpr float PQ_c1 = 0.8359375f;            // = 2392./4096.*32 - 2413./4096.*32 + 1
	static constexpr float PQ_c2 = 18.8515625f;            // = 2413./4096. * 32
	static constexpr float PQ_c3 = 18.6875f;              // = 2392./4096. * 32
	// The cd/m2 the PQ code range tops out at. The VALUE is GNNit::PQ_MAX_NITS in the
	// header, aliased here so the five constants above stay a single quoted block; the
	// header is where it is documented and where the rest of this file reads it from.
	static constexpr float PQ_Peak = PQ_MAX_NITS;

	/**
	 * The luminance ceiling the EV-offset pair shares, which is deliberately NOT
	 * PQ_Peak. NitsFromEVOffset and EVOffsetFromNits are inverses of each other and the
	 * unit tests round-trip them at a 1000-nit base and +3.5 EV, i.e. 11314 nits, so a
	 * ceiling as low as the mastering range would break the round trip in whichever of
	 * the two clamped first. The ceiling here is set by OVERFLOW and not by realism.
	 *
	 * A quarter of the largest finite float is the point, not a round number: the stops
	 * are derived as Log2 of this and then exponentiated on their own before the
	 * multiply, so a ceiling nearer the top of the type would make Pow(2, MaxStopEV)
	 * itself overflow and hand back the +Inf this whole guard exists to remove. The
	 * value is 40 stops above PQ_Peak, so no real reading is anywhere near it.
	 */
	static constexpr float GNMaxEVLuminanceNits = TNumericLimits<float>::Max() * 0.25f;

	/**
	 * Hold a scalar reading inside [InFloor, InCeiling] under the non-finite policy
	 * documented on GNNit::IsFinite. Domain-agnostic on purpose: it is the single place
	 * that policy is expressed, and it is used for nits, for PQ codes and for EV alike,
	 * because a NaN becoming the TOP of an EV range and a NaN becoming the top of a nits
	 * range are the same bug and deserve the same one line.
	 *
	 * The whole test is `!(InValue > InFloor)`, which is true for a NaN (every
	 * comparison against a NaN is false), for a -Inf and for every value at or below the
	 * floor — and all three belong at the floor. What is left is a value above the
	 * floor, of which only a +Inf is not finite, and that one is a real off-the-scale
	 * reading and is held at the ceiling rather than dropped to the floor.
	 *
	 * @param InValue   the reading, any float including NaN and ±Inf.
	 * @param InFloor   the low end of the caller's domain; also the NaN fallback.
	 * @param InCeiling the high end; must be finite and >= InFloor.
	 */
	static float SanitizeToDomain(float InValue, float InFloor, float InCeiling)
	{
		if (!(InValue > InFloor))
		{
			return InFloor;
		}
		return IsFinite(InValue) ? FMath::Min(InValue, InCeiling) : InCeiling;
	}

	float PQToNits(float InPQ)
	{
		// NON-FINITE, and only the NaN half needs handling: a +Inf and a -Inf are
		// already put at 1.0 and 0.0 by the clamp, which is the right answer for both,
		// because a code off the end of the scale is a real over- or under-drive. A NaN
		// is a different animal — a broken read-back, not a drive level — and FMath::
		// Clamp turns it into 1.0, i.e. 10000 nits: the most plausible-looking wrong
		// number available in this file, because 10000 is exactly the order of
		// magnitude r.HDR.PaperWhite and the peak field are written from. It resolves
		// to 0 nits instead, the bottom of the ST.2084 range, which cannot be mistaken
		// for a bright measurement.
		const float Clamped = SanitizeToDomain(InPQ, 0.0f, 1.0f);
		const float Np = FMath::Pow(Clamped, 1.0f / PQ_m2);
		const float Num = FMath::Max(0.0f, Np - PQ_c1);
		const float Den = PQ_c2 - PQ_c3 * Np;
		// Den is positive across the whole clamped range: at Np = 1 it is 0.164,
		// so no divide-by-zero is reachable from a clamped input. No guard needed,
		// and adding one would be dead code.
		return FMath::Pow(Num / Den, 1.0f / PQ_m1) * PQ_Peak;
	}

	float NitsToPQ(float InNits)
	{
		// NON-FINITE, and BOTH halves are needed here because this function had no
		// upper bound at all. A +Inf used to convert into a NaN on its way through the
		// EOTF rather than merely escaping: the numerator and the denominator both
		// overflow to infinity, and inf/inf is NaN, so an infinity became the one thing
		// the downstream guards could not tell from a broken float. The reading is now
		// held inside [0, PQ_Peak] — the range the curve exists to describe, and the
		// point at which NitsToPQ is exactly 1.0 — so a +Inf reports the top code and a
		// NaN reports the bottom-of-range 0 nits, the same answer a negative reading
		// already gave and the reading least like a real one.
		const float ClampedNits = SanitizeToDomain(InNits, 0.0f, PQ_Peak);
		const float L = ClampedNits / PQ_Peak;
		const float Lm = FMath::Pow(L, PQ_m1);
		return FMath::Pow(
			(PQ_c1 + PQ_c2 * Lm) / (1.0f + PQ_c3 * Lm),
			PQ_m2);
	}

	float SRGBToLinear(float InSrgb)
	{
		// ⚠ NOT ON THE WIDGET'S MEASUREMENT PATH, and its absence there is the
		// point: the RHI's 8-bit reader has already applied this exact curve
		// (FLinearColor(FColor), Color.h:838-842), so calling it again on a
		// measured sample would be a double decode. It lives here as half of the
		// transfer-function round trip the unit tests pin, and for callers that
		// hold a genuine sRGB code value rather than a framebuffer sample.
		//
		// NON-FINITE: a NaN resolves to 0.0, i.e. linear black. A clamp would have
		// given 1.0, i.e. full-scale white, which is the single most plausible-looking
		// wrong answer this function could produce — indistinguishable from a decoded
		// 255 — so the substitute is the end of the range that cannot be mistaken for
		// real content. An infinity is still clamped to the end it came from.
		const float C = SanitizeToDomain(InSrgb, 0.0f, 1.0f);
		return (C <= 0.04045f)
			? (C / 12.92f)
			: FMath::Pow((C + 0.055f) / 1.055f, 2.4f);
	}

	float LinearToSRGB(float InLinear)
	{
		// NON-FINITE, as for SRGBToLinear and for the same reason: a NaN resolves to
		// 0.0 rather than to the 1.0 that a bare clamp would hand it, because 1.0 is
		// exactly what a real full-scale input produces.
		const float L = SanitizeToDomain(InLinear, 0.0f, 1.0f);
		return (L <= 0.0031308f)
			? (L * 12.92f)
			: (1.055f * FMath::Pow(L, 1.0f / 2.4f) - 0.055f);
	}

	float LuminanceToEV100(float InNits)
	{
		// EV100 of 0 is 100 nits, which is the same anchor as
		// SDR_REFERENCE_WHITE_NITS. A non-positive input has no EV, so it returns
		// the floor of the representable range rather than -inf, because -inf
		// would poison every later sum.
		//
		// NON-FINITE, and the old Max() was a ONE-SIDED guard rather than a guard at
		// all: Max(A, NaN) is NaN (GenericPlatformMath.h:949), so a NaN came straight
		// through it, and a +Inf passed the Max untouched — which poisons a later sum
		// exactly as thoroughly as the -Inf the comment above was worried about. Both
		// are covered now, a NaN taking the same 1e-4 nit floor and a +Inf taking the
		// shared EV ceiling. The ceiling is the type's limit and NOT a realistic
		// luminance on purpose: this is a pure logarithm, and capping the top at a
		// display-plausible value would make the function non-monotonic over the
		// 1e-3..1e5 nit range the unit tests sweep, i.e. a guard that breaks a property
		// of the function in order to tidy a value that is already obviously absurd.
		// EV100 119 is not something a display can produce.
		return FMath::Log2(SanitizeToDomain(InNits, 1.0e-4f, GNMaxEVLuminanceNits) / SDR_REFERENCE_WHITE_NITS);
	}

	float EV100ToLuminance(float InEV100)
	{
		// NON-FINITE. A NaN EV100 is a broken derivation and resolves to EV100 0 — the
		// 100-nit SDR reference white, which is the one EV100 in this feature that is
		// DEFINED rather than measured, every other value here coming off a display. An
		// infinity is a real "brighter than anything" request and resolves to the top of
		// the ST.2084 mastering range instead, which is the same end an ordinary
		// enormous EV100 is capped at, so the two cases cannot disagree.
		if (FMath::IsNaN(InEV100))
		{
			return SDR_REFERENCE_WHITE_NITS;
		}
		if (!IsFinite(InEV100))
		{
			return PQ_Peak;
		}
		// The cap is on the RESULT rather than on the exponent, and it is there because
		// Pow(2, EV100) overflows to +Inf for a finite but absurd EV100; an infinite
		// nits value in user settings is as unfixable from the menu as a NaN one. Every
		// EV100 this feature uses lies between -2 and +4, nowhere near it.
		return FMath::Min(FMath::Pow(2.0f, InEV100) * SDR_REFERENCE_WHITE_NITS, PQ_Peak);
	}

	float NitsFromEVOffset(float BaseNits, float InEVOffset)
	{
		// NON-FINITE, on BOTH arguments, and the offset half is the subtle one.
		//
		// The BASE is a luminance: a NaN resolves to 0 nits, the same answer a
		// non-positive base already gave, and a +Inf is held at the top of the mastering
		// range, because a base brighter than anything the PQ curve describes has
		// nothing useful to scale from.
		//
		// The OFFSET is a RATIO and has no domain of its own — the only thing that
		// matters is where the result lands — so it is bounded by the stops that keep
		// the result inside the shared EV ceiling. Bounding the offset rather than the
		// result is not a style choice: Base * Pow(2, +Inf) is +Inf, and with a base of
		// zero it is 0 * Inf = NaN, so an unbounded offset manufactures a NaN out of a
		// base the caller sanitised perfectly well. A NaN offset resolves to the
		// DARKEST stop the range allows rather than to 0 EV: 0 EV is the identity, and
		// an identity is invisible, whereas a heavy darkening is a reading the player
		// can see is wrong and re-measure.
		const float Base = SanitizeToDomain(BaseNits, 0.0f, PQ_Peak);
		const float MaxOffsetEV = FMath::Log2(GNMaxEVLuminanceNits / FMath::Max(Base, 1.0f));
		const float Offset = IsFinite(InEVOffset)
			? FMath::Clamp(InEVOffset, -MaxOffsetEV, MaxOffsetEV)
			: (FMath::IsNaN(InEVOffset) ? -MaxOffsetEV : MaxOffsetEV);
		return Base * FMath::Pow(2.0f, Offset);
	}

	float EVOffsetFromNits(float BaseNits, float InNits)
	{
		// NON-FINITE, on both arguments, against the same shared ceiling as
		// NitsFromEVOffset so the pair stays an exact inverse.
		//
		// The old guard was Max(BaseNits, 1e-4) and Max(InNits, 1e-4), and
		// Max(0, NaN) is NaN (GenericPlatformMath.h:949), so BOTH NaNs walked straight
		// through a guard that looked like it covered them. A NaN now takes the same
		// 1e-4 nit floor a non-positive reading takes, which is the reading least like a
		// real one; a +Inf is a real off-the-scale reading and is held at the ceiling.
		const float Base = SanitizeToDomain(BaseNits, 1.0e-4f, GNMaxEVLuminanceNits);
		const float Nits = SanitizeToDomain(InNits, 1.0e-4f, GNMaxEVLuminanceNits);
		return FMath::Log2(Nits / Base);
	}

	float SignalToNits(float InLinearSample, ESignalEncoding InEncoding, float InDisplayPeakNits)
	{
		// The sample is already linear in both cases. See GNNit::ESignalEncoding:
		// an SDR sample was linearised by FLinearColor(FColor) inside the RHI's
		// 8-bit reader (Color.h:838-842), and an HDR sample was linearised by
		// ConvertPixelDataToSCRGB (RenderCore.cpp:1091-1095). So this function
		// applies NO transfer function at all — only the scale that turns a
		// fraction of a known white into nits. That is the whole reason it is
		// short: there is nothing here to get the decode order wrong.
		//
		// NON-FINITE SAMPLE, and this is the LIVE measurement path
		// (:1213): the result becomes LastMeasuredNits and is
		// handed straight to OnMeasuredValue with no clamp in between. It is REJECTED
		// to 0 nits rather than rescaled, because 0 is this codebase's existing
		// "nothing was measured" reading — every consumer tests `> 0.0f` before it
		// trusts a measurement (GNNitCalibrationWidget.inl:604, this file :1391-1392)
		// — and it can never
		// reach user settings, because ClampPaperWhiteNits floors at 100. Rescaling
		// instead would put a confident 100-or-300-nit number on screen for a
		// measurement that never happened. A finite-but-absurd sample is NOT
		// rejected: a sample far above white is a real over-driven signal, and
		// rejecting it would be the guard hiding a legitimate reading.
		if (!IsFinite(InLinearSample))
		{
			return 0.0f;
		}
		const float Linear = FMath::Max(0.0f, InLinearSample);

		switch (InEncoding)
		{
		case ESignalEncoding::LinearAbsoluteNits:
			// Already nits/80 out of scRGB, so this is the reciprocal of the
			// division the engine performs at RenderCore.cpp:1095.
			return Linear * SCRGB_REFERENCE_WHITE_NITS;

		case ESignalEncoding::LinearRelativeToDisplayWhite:
		default:
		{
			// A fraction of whatever the display calls white, and the engine's
			// answer for that is FViewport::GetMaximumLuminanceInNits.
			//
			// NON-FINITE DISPLAY PEAK, which used to leak straight through
			// Max(1, NaN) and Max(1, +Inf) and then through the multiply. It takes the
			// 1-nit floor a 0-nit or negative report already gets, because a report that
			// is not a number is not better information than a report of zero and the
			// floor is what keeps the damage at "one mis-scaled sample" instead of
			// "every sample multiplied by a non-finite number". A +Inf is the one case
			// that reaches the ceiling, because an infinitely bright panel still has a
			// finite nits figure here — this value is what scales every measurement on
			// the branch, and capping it at the largest luminance this namespace models
			// keeps a real measurement real instead of discarding it.
			const float DisplayWhite = SanitizeToDomain(InDisplayPeakNits, 1.0f, PQ_Peak);
			return Linear * DisplayWhite;
		}
		}
	}

	float AverageLinearLuminance(const TArray<FLinearColor>& InPixels, const FIntRect& InRegion, int32 InStridePixels)
	{
		if (InPixels.Num() == 0 || InStridePixels <= 0 || InRegion.IsEmpty())
		{
			return 0.0f;
		}

		const int32 Rows = InPixels.Num() / InStridePixels;

		// FIntRect::Clip is in place and collapses the rect to zero area when there
		// is no overlap (IntRect.h:294-304). FIntRect::Intersect is only a bool
		// overlap test (IntRect.h:324) and would leave the rect unclamped, so it is
		// the wrong function here despite the name.
		FIntRect Clipped = InRegion;
		Clipped.Clip(FIntRect(0, 0, InStridePixels, Rows));
		if (Clipped.IsEmpty())
		{
			return 0.0f;
		}

		double Sum = 0.0;
		int32 Count = 0;
		for (int32 Y = Clipped.Min.Y; Y < Clipped.Max.Y; ++Y)
		{
			const FLinearColor* Row = InPixels.GetData() + (Y * InStridePixels);
			for (int32 X = Clipped.Min.X; X < Clipped.Max.X; ++X)
			{
				// Rec.709 / sRGB luma weights; BT.2408 shares the primaries.
				Sum += 0.2126 * Row[X].R + 0.7152 * Row[X].G + 0.0722 * Row[X].B;
				++Count;
			}
		}

		// NON-FINITE, and the whole reading is REJECTED rather than the bad sample
		// being counted as black. The buffer is GPU memory and a poisoned sample is
		// possible, so the accumulator can come back NaN (a NaN pixel poisons every
		// later addend, since a NaN added to anything is NaN) or +Inf. Averaging a NaN
		// pixel in as a 0 would give (1.0 + 0.0) / 2 = 0.5 — a plausible-looking number
		// derived partly from garbage, which is the exact failure this namespace
		// exists to prevent, and the accumulator is a double so the float would not
		// have been lost on the way in. 0.0 is the reading the two early returns above
		// already give for "we could not measure this region", and every consumer
		// treats a 0-nit result as "not measured" (GNNitCalibrationWidget.inl:604,
		// this file :1391-1392), so the rejection is one the rest of the code
		// already understands.
		const double Mean = Sum / Count;
		return FMath::IsFinite(Mean) ? static_cast<float>(Mean) : 0.0f;
	}

	float ClampExposureBiasEv(float InEV)
	{
		// NON-FINITE, through the one shared mechanism. A NaN resolves to the FLOOR, not
		// to the ceiling a bare FMath::Clamp would hand it: the top of this range is
		// +2 EV, a two-stop over-exposure of the whole scene, and a single corrupt float
		// buying the maximum boost on the cvar path is indistinguishable from the player
		// having asked for it. The floor is the end the player can see is wrong. An
		// infinity is a real out-of-range request and is still clamped to the end it came
		// from, which is this range's own policy rather than a new one.
		return SanitizeToDomain(InEV, MIN_EXPOSURE_BIAS_EV, MAX_EXPOSURE_BIAS_EV);
	}

	float ClampPaperWhiteNits(float InNits, float InMinNits, float InMaxNits, float InDisplayPeakNits)
	{
		// The display's reported ceiling caps the upper bound: a panel that says it
		// tops out at 300 nits must not be handed a 400-nit request even though
		// 400 is inside the policy range. The lower bound is the policy floor, NOT
		// min(floor, ceiling) — the floor is a visibility guarantee and must not be
		// weakened by a badly-reported panel. The two are kept independent on
		// purpose, and the Hi<Lo case is impossible here because the policy's own
		// max is >= its min by construction (GNGameUserSettings.h:743-744).
		//
		// NON-FINITE, and this is the clearest case for why the guard exists at all: a
		// bare FMath::Clamp turns a NaN reading into InMaxNits — 400, the top of the
		// policy range — which is a number the player cannot tell apart from a real
		// measurement of a bright panel, and which then goes into user settings
		// unchanged. A NaN therefore takes the FLOOR, the same 100 nits a too-dim
		// reading takes and the end the player can see is wrong.
		//
		// The BOUNDS are sanitised as well, and that is not paranoia: InMinNits is the
		// NaN fallback, so a non-finite bound would otherwise arrive at the caller as
		// the returned value. A non-finite bound is a caller bug rather than a
		// measurement error, so its fallback is a documented number — the SDR
		// reference white for the floor, the floor itself for the ceiling, 1 nit for a
		// display report — and the value can only come out of the range those
		// sanitised bounds describe.
		const float Floor = SanitizeToDomain(InMinNits, SDR_REFERENCE_WHITE_NITS, PQ_Peak);
		const float PolicyCeiling = SanitizeToDomain(InMaxNits, Floor, PQ_Peak);
		const float DisplayCeiling = SanitizeToDomain(InDisplayPeakNits, 1.0f, PQ_Peak);
		const float Ceiling = FMath::Max(Floor, FMath::Min(PolicyCeiling, DisplayCeiling));
		return SanitizeToDomain(InNits, Floor, Ceiling);
	}

	int32 ClampPeakNits(int32 InNits, float InPaperWhiteNits, int32 InMinNits, int32 InMaxNits, float InDisplayPeakNits)
	{
		// ⚠ BOTH FLOATS ARE VALIDATED BEFORE EITHER REACHES AN INTEGER CONVERSION, and
		// that is a correctness fix rather than tidiness. A float-to-integer conversion
		// whose value is outside the destination range is UNDEFINED BEHAVIOUR
		// ([conv.fpint]), and both NaN and ±Inf are outside int32's range, so the
		// CeilToInt and FloorToInt below were UB for every non-finite argument. On
		// MSVC x64 it merely happens to survive: CeilToInt32 is TruncToInt32 plus an
		// increment test (GenericPlatformMath.h:357-362) and cvttss2si of a NaN yields
		// INT_MIN, which the Max then absorbs. That is luck, not a property — a
		// different compiler or optimisation level is free to do something else — and
		// the old code's correctness was resting on it.
		//
		// The two fallbacks are therefore policy numbers, not artefacts of an undefined
		// conversion:
		//   * a non-finite DISPLAY peak is scrubbed exactly as ClampPaperWhiteNits and
		//     SignalToNits scrub it — to the 1-nit floor a 0-nit report already gets — so
		//     one bad input cannot mean three different things inside one namespace. The
		//     ceiling that binds is then the policy maximum InMaxNits, which the Min
		//     below enforces; a peak that low only survives through the paper-white
		//     conflict resolved upward, and that is the existing policy for an
		//     impossible request rather than a new one.
		//   * a non-finite PAPER WHITE means there is no paper white to sit above, so
		//     the floor is the policy minimum InMinNits. "Peak >= paper white" is
		//     vacuously true of a paper white that does not exist, and the useful half
		//     of the invariant — the peak is never below the policy minimum — then
		//     holds because it is stated in policy terms rather than derived from a
		//     float that was never a number.
		//
		// Both are scrubbed to PQ_Peak rather than to "whatever the float said", and the
		// reason is that a FINITE but enormous value is out of int32's range too:
		// [conv.fpint] is undefined for out-of-range values, and a NaN is only the most
		// obvious way to get there. 10000 nits is the top of the ST.2084 mastering
		// range, so a paper white or a panel report above it is not a quantity this
		// project can express and holding it there loses nothing.
		// A peak below paper white is not a peak, so paper white raises the floor. The
		// floor is a CEIL, not a trunc, so a fractional paper white of 200.1 requires a
		// peak of 201 and never a peak of 200 sitting level with it.
		const int32 PaperWhiteFloor = FMath::CeilToInt(SanitizeToDomain(InPaperWhiteNits, 0.0f, PQ_Peak));

		int32 Hi = FMath::Min(InMaxNits, FMath::FloorToInt(SanitizeToDomain(InDisplayPeakNits, 1.0f, PQ_Peak)));
		int32 Lo = FMath::Max(InMinNits, PaperWhiteFloor);
		if (Hi < Lo)
		{
			// Paper white above the display ceiling is the one place this function
			// knowingly prefers one invariant over another: an impossible request
			// resolves upward so the peak is never below the paper white, rather than
			// inverting the two.
			Hi = Lo;
		}
		return FMath::Clamp(InNits, Lo, Hi);
	}

	FClampedCalibration ClampCalibration(
		float InPaperWhiteNits, int32 InPeakNits,
		float InMinPaperWhiteNits, float InMaxPaperWhiteNits,
		int32 InMinPeakNits, int32 InMaxPeakNits,
		float InDisplayPeakNits)
	{
		FClampedCalibration Out;

		const float ClampedPaperWhite = ClampPaperWhiteNits(
			InPaperWhiteNits, InMinPaperWhiteNits, InMaxPaperWhiteNits, InDisplayPeakNits);
		const int32 ClampedPeak = ClampPeakNits(
			InPeakNits, ClampedPaperWhite, InMinPeakNits, InMaxPeakNits, InDisplayPeakNits);

		// Reported against the INPUT rather than only against the clamped pair, so that
		// "a NaN arrived here" and "the value moved" are the same report: both mean the
		// number on screen is a policy fallback rather than something the player
		// measured. IsNearlyEqual against a NaN input is already false — the subtraction
		// is NaN — but leaning on that is leaning on the same NaN comparison semantics
		// that made the bare clamps unsafe, so the non-finite case is stated outright.
		const bool bPaperWhiteWasSubstituted = !IsFinite(InPaperWhiteNits);
		Out.bWasClamped = bPaperWhiteWasSubstituted
			|| !FMath::IsNearlyEqual(ClampedPaperWhite, InPaperWhiteNits)
			|| (ClampedPeak != InPeakNits);
		Out.PaperWhiteNits = ClampedPaperWhite;
		Out.PeakNits = ClampedPeak;
		return Out;
	}

	float ResolveDisplayPeakNits(float InPanelMaxNits, bool bInHDRActive)
	{
		if (!bInHDRActive)
		{
			// SDR has one white and the engine calls it 100 nits
			// (RenderCore.cpp:620). This is the substitution that makes the whole
			// screen usable on a panel that reports no HDR: the measurement stays
			// real, it is just expressed against the SDR reference white instead of
			// an HDR peak. The panel value is not read at all on this branch, so a
			// non-finite one is harmless here.
			return SDR_REFERENCE_WHITE_NITS;
		}

		// HDR: believe the display, but never below the reference white, or a
		// mis-reported 0 would make every measurement zero.
		//
		// NON-FINITE, and it is the same class of report as the 0 the line above names:
		// a panel saying "not a number" or "infinitely bright" has said nothing about
		// how bright it is. A NaN and a -Inf therefore take the same 100-nit floor the
		// negative and zero reports already took — the old Max(100, NaN) returned NaN
		// (GenericPlatformMath.h:949) and handed it straight to SignalToNits, where it
		// multiplied every measurement on the screen — while a +Inf is a real
		// off-the-scale claim and is held at the top of the mastering range. This value
		// scales everything measured against it, so the conservative answer is the one
		// that cannot distort a reading.
		return SanitizeToDomain(InPanelMaxNits, SDR_REFERENCE_WHITE_NITS, PQ_Peak);
	}
}

// ---------------------------------------------------------------------------
// UGNNitCalibrationWidget
// ---------------------------------------------------------------------------

namespace
{
	/** FSlateApplication is not guaranteed to exist in a commandlet or a headless
	 *  test, and TakeHDRScreenshot dereferences it unchecked. */
	bool IsSlateUsable()
	{
		return FSlateApplication::IsInitialized();
	}

	/**
	 * Map FViewport::GetDisplayOutputFormat() onto what the read-back actually
	 * contains, by asking the engine's own conversion function which formats it
	 * decodes. ConvertPixelDataToSCRGB (RenderCore.cpp:1084-1104) transforms ONLY
	 * HDR_ACES_1000nit_ST2084 and HDR_ACES_2000nit_ST2084 and leaves every other
	 * input untouched — that asymmetry is the engine's own statement about what
	 * the buffer holds, so it is used here instead of re-deciding from the enum.
	 * The one inference made is the split between the two linear HDR families,
	 * which ConvertPixelDataToSCRGB does not distinguish: on D3D12 an HDR
	 * swapchain is PF_FloatRGBA carrying linear data under a G10 colorspace
	 * (WindowsD3D12Viewport.cpp:429-433), so those are scRGB-linear, i.e. nits/80.
	 */
	GNNit::ESignalEncoding EncodingFromViewportFormat(EDisplayOutputFormat InFormat, bool& bOutHDRActive)
	{
		switch (InFormat)
		{
		case EDisplayOutputFormat::HDR_ACES_1000nit_ST2084:
		case EDisplayOutputFormat::HDR_ACES_2000nit_ST2084:
		case EDisplayOutputFormat::HDR_ACES_1000nit_ScRGB:
		case EDisplayOutputFormat::HDR_ACES_2000nit_ScRGB:
		case EDisplayOutputFormat::HDR_LinearEXR:
		case EDisplayOutputFormat::HDR_LinearNoToneCurve:
		case EDisplayOutputFormat::HDR_LinearWithToneCurve:
			bOutHDRActive = true;
			return GNNit::ESignalEncoding::LinearAbsoluteNits;

		case EDisplayOutputFormat::SDR_sRGB:
		case EDisplayOutputFormat::SDR_Rec709:
		case EDisplayOutputFormat::SDR_ExplicitGammaMapping:
		default:
			bOutHDRActive = false;
			return GNNit::ESignalEncoding::LinearRelativeToDisplayWhite;
		}
	}
}

EGNCalibStep UGNNitCalibrationWidget::FirstStepOfBranch(bool bInHDR)
{
	return bInHDR ? EGNCalibStep::HDR_SetPaperWhite : EGNCalibStep::SDR_SetBlackPoint;
}

EGNCalibStep UGNNitCalibrationWidget::NextStepInBranch(EGNCalibStep InStep, bool bInHDR)
{
	// The two branches are walked as their own chains so that a branch can never
	// fall through into the other's pages, and so Done is reached from either
	// last page without a special case at the call site.
	if (bInHDR)
	{
		switch (InStep)
		{
		case EGNCalibStep::HDR_SetPaperWhite: return EGNCalibStep::HDR_SetPeakWhite;
		case EGNCalibStep::HDR_SetPeakWhite:   return EGNCalibStep::HDR_Verify;
		default:                               return EGNCalibStep::Done;
		}
	}

	switch (InStep)
	{
	case EGNCalibStep::SDR_SetBlackPoint: return EGNCalibStep::SDR_SetPaperWhite;
	case EGNCalibStep::SDR_SetPaperWhite: return EGNCalibStep::SDR_SetPeakWhite;
	case EGNCalibStep::SDR_SetPeakWhite:  return EGNCalibStep::SDR_Verify;
	default:                               return EGNCalibStep::Done;
	}
}

bool UGNNitCalibrationWidget::IsHDRBlockedByProjectPolicy() const
{
	// r.AllowHDR is ECVF_ReadOnly default 0 (RenderCore.cpp:321-327) and this
	// project never sets it anywhere in DefaultEngine.ini, so IsHDRAllowed() reads
	// false and HDR is off BY CONFIG, not by hardware.
	//
	// The answer is deliberately independent of the display gate. This function
	// answers exactly one question — "did the project switch HDR off?" — so that
	// the UI can say so, and the two gates can then be told apart. Folding the
	// display check in here would make the two indistinguishable, which is the
	// mistake the separate query exists to prevent. Note also that IConsoleManager
	// refuses a read-only write from Exec (ConsoleManager.cpp:3221-3224), so this
	// cannot be fixed at runtime; the only opt-in is an ini line, which is a
	// Config/ change and therefore out of this file's reach by design.
	return !IsHDRAllowed();
}

bool UGNNitCalibrationWidget::IsHDRAvailable() const
{
	// Gate 1, display/RHI: UGNGameUserSettings::IsHDRDisplayCapable
	// (GNGameUserSettings.h:771), which is GRHISupportsHDROutput — assigned in
	// exactly one place, FD3D12DynamicRHI::SetupDisplayHDRMetaData, from whether the
	// output advertises DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020
	// (WindowsD3D12Device.cpp:594), re-evaluated on every display change (:636).
	// That is a real per-display query, and on this machine it is false for both
	// panels.
	//
	// ⛔ THIS USED TO CALL UGNGameUserSettings::IsHDRAvailable, which is
	// UGameUserSettings::SupportsHDRDisplayOutput, and that predicate is hard-coded
	// true on Windows:
	//     #if PLATFORM_USES_DYNAMIC_HDR_SETTING  return true;
	//     #else                                  return GRHISupportsHDROutput;
	// (GameUserSettings.cpp:1145-1152) with PLATFORM_USES_DYNAMIC_HDR_SETTING == 1
	// (HAL/Windows/WindowsPlatform.h:103). The #else is the console path, so the DXGI
	// verdict is never consulted and the gate said "yes" on a machine that cannot do
	// HDR. Worse, the failure was not loud: the wizard walked the HDR branch, where
	// PushWorkingHdrValues -> SetHDROutput degrades silently and
	// ApplyHDRSettings persists without flipping the switch, so the screen would
	// have taken a full HDR pass and calibrated nothing. Full derivation and the
	// log line that was hiding behind it: GNGameUserSettings.h:708-749.
	//
	// ⛔ AND IT MUST NOT BE IsHDRActive() / IsUsingSDRFallback() instead. Those ask
	// "is HDR on right now", which is a different question from this site's. The HDR
	// branch's entire purpose is to turn it on — PushWorkingHdrValues calls
	// SetHDROutput(true, PeakToApply) — so gating an ENABLE on the post-enable state
	// makes HDR permanently unrequestable: a player on a real HDR panel with the
	// switch off could never open the HDR calibration at all. That failure mode is
	// named, and is the mirror image of the one just fixed, at
	// GNGameUserSettings.cpp:1996-1999. What this site asks is "can the display do
	// HDR at all", so the raw DXGI verdict is the answer and IsHDRDisplayCapable() is
	// the one predicate that returns it. The settings class keeps an alias for the
	// OTHER question, IsHDROutputCalibrationSupported() (GNGameUserSettings.h:782),
	// which is IsHDRActive() and is therefore deliberately not used here.
	//
	// Gate 2, project policy: r.AllowHDR. Without this second gate the screen
	// would offer an HDR path the project has switched off.
	if (!IsHDRAllowed())
	{
		return false;
	}

	const UGNGameUserSettings* Settings = UGNGameUserSettings::GetGNSettings();
	return (Settings != nullptr) && Settings->IsHDRDisplayCapable();
}

bool UGNNitCalibrationWidget::IsWidgetInLiveWindow() const
{
	if (!IsSlateUsable())
	{
		return false;
	}

	const TSharedPtr<SWidget> Cached = GetCachedWidget();
	if (!Cached.IsValid())
	{
		return false;
	}

	// The non-asserting lookup, and the justification is now the 5.9 call graph
	// rather than a fatal that does not exist here (W99/RV11-L4). The screenshot
	// path is TakeHDRScreenshot (SlateApplication.cpp:4556) -> TakeScreenshotCommon
	// (:4504), which opens with GeneratePathToWidgetUnchecked (:4509) and simply
	// returns false when the widget has no visible path (:4510-4513).
	// GeneratePathToWidgetChecked does exist (:3406), but nothing in this chain
	// calls it — the check(bWasFound) this comment used to cite was a 5.8 call
	// graph and a fatal that cannot happen on this engine.
	//
	// The pre-flight stays for the reason that IS true: it answers "is this widget
	// in a live window" separately from "did the renderer produce a read-back",
	// and it applies the same predicate the engine will apply one call later.
	FWidgetPath UnusedPath;
	return FSlateApplication::Get().GeneratePathToWidgetUnchecked(Cached.ToSharedRef(), UnusedPath);
}

bool UGNNitCalibrationWidget::IsReadBackAvailable() const
{
	return IsWidgetInLiveWindow() && (GetWorld() != nullptr) && (GetWorld()->GetGameViewport() != nullptr);
}

float UGNNitCalibrationWidget::QueryDisplayPeakNitsCeiling() const
{
	// RHIGetDisplaysInformation (DynamicRHI.h:1336) dereferences GDynamicRHI
	// without a null check, so the guard is mandatory, not defensive: it is null
	// before RHI init and after shutdown.
	if (GDynamicRHI == nullptr)
	{
		return GNNit::SDR_REFERENCE_WHITE_NITS;
	}

	FDisplayInformationArray Displays;
	RHIGetDisplaysInformation(Displays);

	// The list is every output of every adapter, in enumeration order, with no
	// marker of which one the player is looking at (it is filled at
	// WindowsD3D12Device.cpp:605-624 and copied wholesale at
	// WindowsD3D12Viewport.cpp:571). The calibration screen may only be a
	// borderless window on a secondary panel, so taking a single entry would be a
	// guess. The maximum over all of them is the only choice that cannot ask a
	// panel for more than it has.
	float MaxNits = 0.0f;
	for (const FDisplayInformation& Display : Displays)
	{
		// A non-finite entry is SKIPPED rather than folded in, and that is not
		// defensive padding: FMath::Max(A, NaN) is NaN (GenericPlatformMath.h:949), so
		// one poisoned entry would make MaxNits NaN, the MaxNits <= 0 test below would
		// not catch it (every comparison against NaN is false), and the NaN would then
		// reach ResolveDisplayPeakNits, SignalToNits and LastMeasuredNits. Skipping is
		// the same degradation this loop already accepts for a display that reports
		// nothing — that entry contributes no information either.
		if (GNNit::IsFinite(Display.MaximumLuminanceInNits))
		{
			MaxNits = FMath::Max(MaxNits, Display.MaximumLuminanceInNits);
		}
	}

	if (MaxNits <= 0.0f)
	{
		return GNNit::SDR_REFERENCE_WHITE_NITS;
	}

	return MaxNits;
}

bool UGNNitCalibrationWidget::WriteCVarFloat(const TCHAR* Name, float Value)
{
	IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name);
	if (Var == nullptr)
	{
		return false;
	}

	// ECVF_SetByGameOverride (0x09) is the engine's own priority for a game
	// setting that must override project- and device-specific values
	// (IConsoleManager.h:173). This file wrote ECVF_SetByGameSetting (0x03) until
	// W99/RV11, and on THIS project that write was refused every single time:
	// r.DefaultFeature.AutoExposure.Bias is set in
	// [/Script/Engine.RendererSettings] (Config/DefaultEngine.ini:259), and
	// LaunchEngineLoop applies that section at ECVF_SetByProjectSetting 0x04
	// (LaunchEngineLoop.cpp:2829) — stronger than 0x03. IConsoleManager refuses the
	// weaker write in CanChange (ConsoleManager.cpp:275-312) and logs the refusal
	// to LogConsoleManager — Verbose when the incumbent is a hand-edited ini
	// (:296), Warning otherwise (:307) — so a normal session never surfaces it.
	// Reading the value back is the only way this class can tell, and it is what
	// bLastWriteVerified reports.
	//
	// This is a PURE write-and-verify: it does not touch bLastWriteVerified, so a
	// caller writing two cvars can AND the two verdicts instead of letting the
	// second one mask a failure in the first.
	Var->Set(Value, ECVF_SetByGameOverride);
	return FMath::IsNearlyEqual(Var->GetFloat(), Value, 1.0e-4f);
}

bool UGNNitCalibrationWidget::WriteCVarInt(const TCHAR* Name, int32 Value)
{
	IConsoleVariable* Var = IConsoleManager::Get().FindConsoleVariable(Name);
	if (Var == nullptr)
	{
		return false;
	}

	// Same priority and read-back rationale as WriteCVarFloat above. The transfer
	// cvar normally sits at constructor priority, but a [SystemSettings] or
	// device-profile entry can hold it, and 0x09 is the only write class that
	// cannot be silently refused by one of those.
	Var->Set(Value, ECVF_SetByGameOverride);
	return (Var->GetInt() == Value);
}

void UGNNitCalibrationWidget::BeginCalibration()
{
	if (bCalibrationActive)
	{
		return;
	}

	DisplayPeakNitsCeiling = QueryDisplayPeakNitsCeiling();
	bUsingHDRBranch = IsHDRAvailable();
	CurrentStep = FirstStepOfBranch(bUsingHDRBranch);
	bCalibrationActive = true;
	bLastMeasurementManual = false;
	bLastWriteVerified = true;
	LastMeasuredNits = 0.0f;
	MeasuredBlackNits = 0.0f;
	MeasuredPaperWhiteNits = 0.0f;
	MeasuredPeakNits = 0.0f;

	UGNGameUserSettings* Settings = UGNGameUserSettings::GetGNSettings();

	// ── SDR snapshot ──
	// The settings class does not own these two cvars, so the snapshot has to
	// live here or Cancel cannot restore them. Reading them first and writing
	// them back on Cancel is what makes Cancel exact rather than approximate.
	SavedExposureBiasEv = 0.0f;
	if (const IConsoleVariable* BiasVar = IConsoleManager::Get().FindConsoleVariable(GNAutoExposureBiasCVar))
	{
		SavedExposureBiasEv = BiasVar->GetFloat();
	}
	WorkingExposureBiasEv = SavedExposureBiasEv;

	SavedOutputTransfer = 0;
	if (const IConsoleVariable* FormatVar = IConsoleManager::Get().FindConsoleVariable(GNOutputDeviceCVar))
	{
		SavedOutputTransfer = FormatVar->GetInt();
	}
	WorkingOutputTransfer = SavedOutputTransfer;

	// ── HDR snapshot ──
	// Owned by the settings class, which is the only place that can restore it
	// exactly (it holds the five HDR fields, GNGameUserSettings.h:732-737). One
	// snapshot, one owner.
	//
	// INVARIANT CARRIED FORWARD: bUsingHDRBranch is only ever set from
	// IsHDRAvailable(), which returns true only when GetGNSettings() was non-null.
	// So "HDR branch" implies "settings object exists" for the whole session, and
	// the apply path's `bUsingHDRBranch && Settings != nullptr` test is not
	// silently choosing a branch — it is re-stating the invariant. Nothing in this
	// class can null the engine's settings singleton, which is created at init and
	// owned by UEngine.
	if (Settings != nullptr)
	{
		if (bUsingHDRBranch)
		{
			Settings->BeginHDROutputCalibration();
		}

		// Both branches seed the working values from the persisted HDR fields. On
		// the HDR branch that is the pre-session state the snapshot also holds. On
		// the SDR branch it is the right thing to show a player who calibrated on
		// an HDR panel and has since moved to this one: the values are still loaded
		// from config and still re-applied on every settings apply, so hiding them
		// would be a lie about what the game is carrying.
		WorkingPaperWhiteNits = Settings->GetPaperWhiteNits();
		WorkingPeakNits = Settings->GetPeakNits();
	}
	else
	{
		// No settings object, which by the invariant above means the SDR branch.
		// The engine's own paper-white and peak defaults, used only so the getters
		// have a defined value; nothing is ever written to a null settings object.
		// The peak bound is the settings class's getter and not a second copy of the
		// number, for the reason PushWorkingHdrValues gives below (:909-913): a
		// duplicated limit is a second policy free to disagree with the first, and
		// this was the last hardcoded nits value left in the file.
		WorkingPaperWhiteNits = GNNit::HDR_REFERENCE_WHITE_NITS;
		WorkingPeakNits = UGNGameUserSettings::GetMinPeakNits();
	}

	// The screen's own update, and it happens EXACTLY ONCE, before either event.
	// This class's four BlueprintImplementableEvents have no _Implementation on
	// this build (UHT emits none for a BIE), so relying on one of them is exactly
	// how this screen came to advance its state machine correctly while displaying
	// nothing. Both events still fire, for a future WBP — and the display is
	// already current when they do, which is what putting the one refresh ahead of
	// them buys.
	//
	// ⛔ THIS USED TO BE TWO CALLS: one inside the SDR `else` and one
	// unconditionally below it. On the SDR branch — the branch every machine
	// without an HDR-capable panel takes, which is this project's only measured
	// case — BeginCalibration rebuilt the whole label/button state twice per call.
	// The duplicate was invisible because a refresh is idempotent; deleting the
	// copy keeps both branches on one path and keeps the refresh ahead of the
	// events, rather than moving either property.
	RefreshDisplay();

	if (bUsingHDRBranch)
	{
		PushWorkingHdrValues();
	}
	else
	{
		OnSDRFallbackNotice();
	}

	OnStepChanged(CurrentStep, FText::GetEmpty());
}

bool UGNNitCalibrationWidget::EnsureSessionStarted()
{
	if (bCalibrationActive)
	{
		return true;
	}

	// W99/RV11-M6: a FINISHED session stays finished. Calling BeginCalibration
	// here after Apply or Cancel re-entered the wizard from the Done screen: on SDR
	// it reset CurrentStep to page 1 and discarded the reported result, and on HDR
	// it called BeginHDROutputCalibration again, taking a new pre-session snapshot
	// of the post-apply state so Cancel could no longer restore the original.
	// Restarting is the menu's job when it opens a fresh widget, not a side effect
	// of a slider tick.
	if (CurrentStep == EGNCalibStep::Done)
	{
		return false;
	}

	BeginCalibration();
	return bCalibrationActive;
}

void UGNNitCalibrationWidget::PushWorkingHdrValues()
{
	UGNGameUserSettings* Settings = UGNGameUserSettings::GetGNSettings();
	if (Settings == nullptr)
	{
		return;
	}

	// The clamp policy is the settings class's, not this file's: it already owns
	// MinPaperWhiteNits / MaxPaperWhiteNits / MinPeakNits / MaxPeakNits
	// (GNGameUserSettings.h:741-744) and its setters clamp on the way in
	// (GNGameUserSettings.cpp:1558-1566). Re-deriving those numbers here would be
	// a second policy that could disagree with the first.
	const GNNit::FClampedCalibration Clamped = GNNit::ClampCalibration(
		WorkingPaperWhiteNits, WorkingPeakNits,
		UGNGameUserSettings::GetMinPaperWhiteNits(), UGNGameUserSettings::GetMaxPaperWhiteNits(),
		UGNGameUserSettings::GetMinPeakNits(), UGNGameUserSettings::GetMaxPeakNits(),
		DisplayPeakNitsCeiling);

	WorkingPaperWhiteNits = Clamped.PaperWhiteNits;
	WorkingPeakNits = Clamped.PeakNits;

	// Field writes only; no apply. UGameUserSettings::SetHDRPaperWhiteNits and
	// SetMaximumHDRDisplayNits are plain assignments
	// (GameUserSettings.cpp:1197-1225).
	Settings->SetPaperWhiteNits(WorkingPaperWhiteNits);
	Settings->SetPeakNits(WorkingPeakNits);

	// SetHDROutput is the one that makes the change visible THIS frame: it calls
	// EnableHDRDisplayOutput, which writes r.HDR.EnableHDROutput
	// (GameUserSettings.cpp:1154-1156, :1161-1181), and the console-variable sink
	// then copies the fields into r.HDR.PaperWhite and the UI luminance cvars
	// (UnrealEngine.cpp:1105-1120). Without this the sliders would move a number
	// and nothing would change on screen.
	Settings->SetHDROutput(true, WorkingPeakNits);

	// ⚠ The read-back here is a FIELD read-back, and it is deliberately not
	// Settings->DidLastApplyTakeEffect(). That function reports the verdict of the
	// last ApplyGraphicsSettings() run over the graphics cvar map
	// (GNGameUserSettings.h:527); a field write does not run that pass, so
	// reading it after a slider move would report a verdict about a different set
	// of cvars entirely — a stale "all good" for a write that may have lost. The
	// fields are what this session actually changed, so they are what is checked.
	bLastWriteVerified = FMath::IsNearlyEqual(Settings->GetPaperWhiteNits(), WorkingPaperWhiteNits, 1.0e-3f)
		&& (Settings->GetPeakNits() == WorkingPeakNits);
}

void UGNNitCalibrationWidget::SetWorkingExposureBiasEv(float InEV)
{
	if (!EnsureSessionStarted())
	{
		return;
	}

	WorkingExposureBiasEv = GNNit::ClampExposureBiasEv(InEV);
	bLastWriteVerified = WriteCVarFloat(GNAutoExposureBiasCVar, WorkingExposureBiasEv);
}

void UGNNitCalibrationWidget::SetWorkingOutputTransfer(int32 InLDROrdinal)
{
	if (!EnsureSessionStarted())
	{
		return;
	}

	// Only the LDR ordinals. r.HDR.Display.OutputDevice's HDR values are refused
	// here on purpose: on a display with no HDR they select an output encoding the
	// swapchain cannot use, and offering them would be a switch that appears to
	// work and does nothing.
	WorkingOutputTransfer = FMath::Clamp(InLDROrdinal, 0, GNMaxLDROutputOrdinal);
	bLastWriteVerified = WriteCVarInt(GNOutputDeviceCVar, WorkingOutputTransfer);
}

void UGNNitCalibrationWidget::SetWorkingPaperWhiteNits(float InNits)
{
	if (!EnsureSessionStarted())
	{
		return;
	}

	// W99/RV11-L5: the nits assignment lives INSIDE the HDR branch. On SDR the
	// argument is an EV offset, and writing it here polluted a nits-named field
	// that GetWorkingPaperWhiteNits() exposes and that Cancel does not restore.
	if (bUsingHDRBranch)
	{
		WorkingPaperWhiteNits = InNits;
		PushWorkingHdrValues();
		return;
	}

	// On SDR the paper-white page reuses the exposure control, because the engine
	// exposes exactly one. That is stated in the page's own docs rather than
	// hidden behind a second fake slider. The value arriving here is an EV offset
	// on the SDR branch, which is why the parameter is reused for it rather than
	// pretending to be nits.
	WorkingExposureBiasEv = GNNit::ClampExposureBiasEv(InNits);
	bLastWriteVerified = WriteCVarFloat(GNAutoExposureBiasCVar, WorkingExposureBiasEv);
}

void UGNNitCalibrationWidget::SetWorkingPeakNits(int32 InNits)
{
	if (!EnsureSessionStarted())
	{
		return;
	}

	WorkingPeakNits = InNits;

	if (bUsingHDRBranch)
	{
		PushWorkingHdrValues();
	}
}

bool UGNNitCalibrationWidget::MeasurePatchNits(FVector2D LocalCenterPx, FVector2D LocalHalfExtentPx)
{
	if (!EnsureSessionStarted())
	{
		return false;
	}

	if (!IsReadBackAvailable())
	{
		return false;
	}

	TSharedPtr<SWidget> Cached = GetCachedWidget();
	if (!Cached.IsValid())
	{
		return false;
	}

	// The sample rect, in this widget's pixels, which is what
	// FSlateApplication::TakeScreenshotCommon offsets against the widget's own
	// absolute position (SlateApplication.cpp:4521-4524, UE 5.9).
	const FVector2D HalfExtent(
		FMath::Max(1.0, FMath::Abs(LocalHalfExtentPx.X)),
		FMath::Max(1.0, FMath::Abs(LocalHalfExtentPx.Y)));

	FIntRect SampleRect;
	SampleRect.Min = FIntPoint(
		FMath::FloorToInt(LocalCenterPx.X - HalfExtent.X),
		FMath::FloorToInt(LocalCenterPx.Y - HalfExtent.Y));
	SampleRect.Max = FIntPoint(
		FMath::CeilToInt(LocalCenterPx.X + HalfExtent.X),
		FMath::CeilToInt(LocalCenterPx.Y + HalfExtent.Y));
	SampleRect.Max.X = FMath::Max(SampleRect.Max.X, SampleRect.Min.X + 1);
	SampleRect.Max.Y = FMath::Max(SampleRect.Max.Y, SampleRect.Min.Y + 1);

	TArray<FLinearColor> Pixels;
	FIntVector OutSize = FIntVector::ZeroValue;

	// SlateApplication.h:1098, implemented at SlateApplication.cpp:4556. Returns
	// false — never asserts — when the widget has no visible window path, the rect
	// is empty, or the renderer did not produce a read-back this draw (the
	// out-size / data-count test at SlateApplication.cpp:4579). All three are
	// normal conditions, not errors, and all three mean "no measurement", which is
	// what false means.
	if (!FSlateApplication::Get().TakeHDRScreenshot(Cached.ToSharedRef(), SampleRect, Pixels, OutSize))
	{
		return false;
	}

	if (OutSize.X <= 0 || OutSize.Y <= 0 || Pixels.Num() < OutSize.X * OutSize.Y)
	{
		return false;
	}

	// W99/RV11-M2: the returned buffer is CROP-LOCAL. TakeScreenshotCommon
	// offsets the rect to window pixels and reports the crop's own size as OutSize
	// (SlateApplication.cpp:4521-4524, :4576-4578), so the data starts at column 0
	// / row 0 of the crop and has no absolute coordinate left in it. The old code built a
	// Region from SampleRect and clipped it against (0,0,OutSize) — leaving
	// Region.Min equal to the REQUEST's nonzero origin — then indexed the crop with
	// it, so the mean came from a window shifted down/right of the requested patch.
	// With a uniform patch the bug is invisible (every pixel is the same); with a
	// ramp or a vignette it averages the wrong pixels. The whole crop IS the
	// requested region after clipping, so the correct mean is over all of it.
	const float MeanLinear = GNNit::AverageLinearLuminance(
		Pixels, FIntRect(0, 0, OutSize.X, OutSize.Y), OutSize.X);

	// The format is read ONCE, before the conversion, and the same value drives
	// both the engine's transform and the encoding decision — two independent reads
	// of a cached field could in principle disagree if a resize landed between
	// them, and then the sample would be scaled by the wrong white.
	bool bHDRActive = false;
	const UWorld* World = GetWorld();
	const UGameViewportClient* ViewportClient = (World != nullptr) ? World->GetGameViewport() : nullptr;
	const bool bHaveViewport = (ViewportClient != nullptr) && (ViewportClient->Viewport != nullptr);
	const EDisplayOutputFormat ViewportFormat = bHaveViewport
		? ViewportClient->Viewport->GetDisplayOutputFormat()
		: EDisplayOutputFormat::SDR_sRGB;

	const GNNit::ESignalEncoding Encoding = EncodingFromViewportFormat(ViewportFormat, bHDRActive);

	// The engine's own transform, applied exactly where UGameViewportClient
	// applies it (GameViewportClient.cpp:2409 and :2446). Only the two ST2084
	// formats are decoded by it (RenderCore.cpp:1086-1104); every other input
	// passes through untouched, which is why the encoding above is derived from
	// the same decision rather than from the enum alone.
	TArray<FLinearColor> Converted;
	Converted.Add(FLinearColor(MeanLinear, MeanLinear, MeanLinear, 1.0f));
	ConvertPixelDataToSCRGB(Converted, ViewportFormat);
	const float LinearSample = Converted[0].R;

	// The panel ceiling is re-read here rather than reusing the value sampled at
	// BeginCalibration: the player may have moved the window to the other monitor
	// between the two, and a stale ceiling is a wrong measurement.
	const float PanelPeak = QueryDisplayPeakNitsCeiling();
	DisplayPeakNitsCeiling = PanelPeak;
	const float ReferenceWhite = GNNit::ResolveDisplayPeakNits(PanelPeak, bHDRActive);

	// ⚠ NO transfer function is applied to LinearSample here. On SDR it was
	// linearised by FLinearColor(FColor) inside the RHI's 8-bit reader
	// (RHISurfaceDataConversion.h:518-528 -> Color.h:838-842); on HDR it was
	// linearised by ConvertPixelDataToSCRGB just above. A second SRGBToLinear
	// would darken the black-point reading by up to 12.92x, which is the one
	// number on this screen that must not be wrong.
	LastMeasuredNits = GNNit::SignalToNits(LinearSample, Encoding, ReferenceWhite);
	bLastMeasurementManual = false;

	RefreshDisplay();
	OnMeasuredValue(LastMeasuredNits);
	return true;
}

void UGNNitCalibrationWidget::SubmitManualNits(float Nits)
{
	if (!EnsureSessionStarted())
	{
		return;
	}

	// Clamped against the same policy the measured path uses, so a typed number
	// and a measured number cannot land in different ranges.
	LastMeasuredNits = GNNit::ClampPaperWhiteNits(
		Nits,
		UGNGameUserSettings::GetMinPaperWhiteNits(),
		UGNGameUserSettings::GetMaxPaperWhiteNits(),
		FMath::Max(DisplayPeakNitsCeiling, GNNit::SDR_REFERENCE_WHITE_NITS));
	bLastMeasurementManual = true;

	RefreshDisplay();
	OnMeasuredValue(LastMeasuredNits);
}

void UGNNitCalibrationWidget::AdvanceToNextStep()
{
	if (!EnsureSessionStarted())
	{
		return;
	}

	if (CurrentStep == EGNCalibStep::Done)
	{
		return;
	}

	// File the current page's reading under the right name before turning. A page
	// with no reading stores zero rather than the last page's number, so a skipped
	// page can never inherit a stale measurement.
	switch (CurrentStep)
	{
	case EGNCalibStep::SDR_SetBlackPoint:
		MeasuredBlackNits = LastMeasuredNits;
		break;
	case EGNCalibStep::SDR_SetPaperWhite:
	case EGNCalibStep::HDR_SetPaperWhite:
		MeasuredPaperWhiteNits = LastMeasuredNits;
		break;
	case EGNCalibStep::SDR_SetPeakWhite:
	case EGNCalibStep::HDR_SetPeakWhite:
		MeasuredPeakNits = LastMeasuredNits;
		break;
	default:
		// Verify pages record nothing; they report.
		break;
	}

	// W99/RV11-M1: the guarantee above was aspirational until this line existed.
	// LastMeasuredNits survived the page turn, so the NEXT page (which has not
	// measured anything yet) filed the PREVIOUS page's number under its own name:
	// one black-point reading of 2 nits became the paper white, then the peak.
	// Clearing it here — AFTER the switch has filed it — is what makes "a skipped
	// page stores zero" true. The manual marker is cleared with it: the number it
	// described is no longer on this page.
	LastMeasuredNits = 0.0f;
	bLastMeasurementManual = false;

	// Deliberately no apply, Done or not. Reaching the end of the wizard is not
	// consent to keep the values; that is the whole reason Apply is a separate
	// press, and skipping it here is what lets a player walk the whole flow and
	// then change their mind with Cancel still restoring exactly.
	CurrentStep = NextStepInBranch(CurrentStep, bUsingHDRBranch);
	RefreshDisplay();
	OnStepChanged(CurrentStep, FText::GetEmpty());
}

void UGNNitCalibrationWidget::CommitSDRValues()
{
	// Both cvars are already live — each setter wrote it on the way in — so this
	// only has to re-assert the final pair and record whether the writes held.
	// The two verdicts are AND-ed, so a rejected exposure write cannot be masked
	// by an accepted transfer write.
	const bool bBiasHeld = WriteCVarFloat(GNAutoExposureBiasCVar, WorkingExposureBiasEv);
	const bool bTransferHeld = WriteCVarInt(GNOutputDeviceCVar, WorkingOutputTransfer);
	bLastWriteVerified = bBiasHeld && bTransferHeld;
}

void UGNNitCalibrationWidget::ApplyCalibrationAndClose()
{
	// W99/RV11-L3: the button is only enabled at Done, but this function is
	// BlueprintCallable and used to check only that a session was active. A
	// mid-wizard call applied working values while the Measured* fields were still
	// empty and reported derived defaults as a calibration. The contract is now
	// structural rather than a property of one button.
	if (!bCalibrationActive || CurrentStep != EGNCalibStep::Done)
	{
		return;
	}

	UGNGameUserSettings* Settings = UGNGameUserSettings::GetGNSettings();

	// The value that is about to be applied, clamped one last time by the same
	// policy that clamped it on the way in. The floor on paper white is the
	// "can the player still see anything" bound, and it is the existing policy's
	// number (UGNGameUserSettings::MinPaperWhiteNits = 100, GNGameUserSettings.h:1974), not a new
	// one invented here.
	float PaperWhiteToApply = WorkingPaperWhiteNits;
	int32 PeakToApply = WorkingPeakNits;

	if (bUsingHDRBranch && Settings != nullptr)
	{
		const GNNit::FClampedCalibration Clamped = GNNit::ClampCalibration(
			PaperWhiteToApply, PeakToApply,
			UGNGameUserSettings::GetMinPaperWhiteNits(), UGNGameUserSettings::GetMaxPaperWhiteNits(),
			UGNGameUserSettings::GetMinPeakNits(), UGNGameUserSettings::GetMaxPeakNits(),
			DisplayPeakNitsCeiling);

		PaperWhiteToApply = Clamped.PaperWhiteNits;
		PeakToApply = Clamped.PeakNits;

		// The existing path, in its own order: fields first, then the one-shot
		// swapchain switch, then persist. ApplyHDRSettings is the project's own
		// function (GNGameUserSettings.h:591, .cpp:1577-1601) and it already
		// clamps, already handles "display has no HDR" by persisting without
		// flipping the switch, and already calls SaveConfig() at the end. This file
		// declares none of those fields itself; its only config write is the SDR
		// pair, below.
		Settings->SetHDROutput(true, PeakToApply);
		Settings->ApplyHDRSettings();

		// SaveSettings (GameUserSettings.h:311, .cpp:672) is the public persist
		// call and it routes to SaveConfig(CPF_Config, *GGameUserSettingsIni).
		// ApplyHDRSettings already called SaveConfig, so this is belt-and-braces
		// for the case where the settings object went away between the two — cheap,
		// and it means "applied" never lies about durability.
		Settings->SaveSettings();
	}
	else
	{
		// SDR branch. The exposure bias and the output transfer ARE the
		// calibration, so committing them is writing them once more at their final
		// values and reading them back.
		CommitSDRValues();

		// W99/RV11-H4: and then PERSIST them, which nothing did before. The two are
		// console variables, so ApplyHDRSettings/SaveSettings below cannot carry
		// them; [SystemSettings] is the engine's own boot-time cvar channel. The
		// flush verdict is AND-ed in, so "applied" does not claim durability that
		// did not happen.
		//
		// ⛔ Only with a world. An automation test constructs this widget with
		// GetTransientPackage(), and writing the DEVELOPER's real Saved/Config
		// Engine.ini from a test process would leave a calibration behind on the
		// machine that ran the suite. No world means no persistence, and the live
		// write's verdict stands alone.
		if (GetWorld() != nullptr)
		{
			const bool bPersisted = PersistSDRCalibrationToConfig(
				WorkingExposureBiasEv, WorkingOutputTransfer);
			bLastWriteVerified = bLastWriteVerified && bPersisted;
		}

		// ⚠ What goes into OnApplied here is NOT WorkingPaperWhiteNits. On the SDR
		// branch that field still holds whatever HDR paper white was loaded from
		// config, which is neither what the player calibrated nor meaningful on a
		// display with no HDR — reporting it would be a number on screen that
		// describes nothing. What is reported is the SDR pair, measured against the
		// 100-nit SDR reference white, with a bias-derived value as the fallback
		// for pages the player advanced without measuring. The derivation is the
		// tested helper's, not a fudge: one stop of exposure IS a doubling of
		// luminance (GNNit::NitsFromEVOffset).
		const float DerivedPaperWhiteNits = GNNit::NitsFromEVOffset(
			GNNit::SDR_REFERENCE_WHITE_NITS, WorkingExposureBiasEv);

		PaperWhiteToApply = (MeasuredPaperWhiteNits > 0.0f) ? MeasuredPaperWhiteNits : DerivedPaperWhiteNits;
		PeakToApply = (MeasuredPeakNits > 0.0f)
			? FMath::RoundToInt(MeasuredPeakNits)
			: FMath::RoundToInt(DerivedPaperWhiteNits);

		if (Settings != nullptr)
		{
			// Persist whatever HDR fields are already in config. Not a change to
			// them — a player who calibrated on an HDR panel and is now on SDR
			// keeps their values instead of losing them to a SaveSettings() that
			// never ran.
			Settings->ApplyHDRSettings();
			Settings->SaveSettings();
		}
	}

	// Release the HDR snapshot. The only API the settings class offers for that is
	// RevertHDROutputCalibration, which restores the PRE-SESSION values and clears
	// its open flag (GNGameUserSettings.cpp:1637). So it is called, and then the
	// committed pair is pushed straight back on top. Two EnableHDRDisplayOutput
	// calls land in the same frame, before any present, and the swapchain is only
	// reconfigured at present time — so nothing is ever displayed in the reverted
	// state and no black-flash is possible from this pair. The alternative,
	// leaving the session open, would mean a later Cancel reverted a calibration
	// the player had already committed, which is worse than either.
	//
	// ⛔ W99/RV11-H3: the pair is TWO values and only one of them was pushed.
	// Revert restores the pre-session PAPER WHITE as well as the peak, and
	// SetHDROutput writes the peak and the enable flag only — so Apply persisted
	// the old paper white while OnApplied reported the calibrated one. Both fields
	// are now written before the persist.
	if (Settings != nullptr && bUsingHDRBranch)
	{
		Settings->RevertHDROutputCalibration();
		Settings->SetPaperWhiteNits(PaperWhiteToApply);
		Settings->SetHDROutput(true, PeakToApply);
		Settings->ApplyHDRSettings();
	}

	bCalibrationActive = false;
	CurrentStep = EGNCalibStep::Done;

	OnApplied(PaperWhiteToApply, static_cast<float>(PeakToApply));
	RefreshDisplay();
	OnStepChanged(CurrentStep, FText::GetEmpty());

	// W99/RV11-H5: CLOSE. Both contracts say "close", and neither function did
	// anything but refresh the display, so the Done page stayed up with every
	// control inert — and the only exit, Esc, also closed the settings page behind
	// it. NotifyClosed() removes us and, when a menu owns the screen, runs the
	// menu's own CloseNitsCalibration so its CalibrationWidget pointer is cleared
	// and the settings page's input mode is restored. That call is safe HERE and
	// only here because bCalibrationActive is already false and CurrentStep is
	// Done: the menu's nested CancelCalibration hits its !bCalibrationActive guard
	// and returns before restoring anything, and the menu never calls Apply
	// itself, so this frame cannot be re-entered from inside the menu's close.
	NotifyClosed();
}

void UGNNitCalibrationWidget::NotifyClosed()
{
	// See the header: safe only from ApplyCalibrationAndClose and HandleCancel.
	// The menu's own close path dereferences its CalibrationWidget pointer on the
	// statement after CancelCalibration returns, so calling back into it FROM
	// CancelCalibration would null that pointer and crash the outer frame.
	if (UGNMenuSystem* const Menu = UGNMenuSystem::GetMenuSystem(this))
	{
		if (Menu->IsNitsCalibrationOpen())
		{
			Menu->CloseNitsCalibration();
			return;
		}
	}

	// No menu owns this widget (automation fixture, or a bare WBP host): closing
	// the screen is still ours to do.
	RemoveFromParent();
}

void UGNNitCalibrationWidget::CancelCalibration()
{
	if (!bCalibrationActive)
	{
		return;
	}

	UGNGameUserSettings* Settings = UGNGameUserSettings::GetGNSettings();

	// HDR first, through the owner of the snapshot. RevertHDROutputCalibration
	// restores all five HDR fields and re-applies (GNGameUserSettings.cpp:1618-1638)
	// — including the output-enable flag, so the swapchain goes back to whatever
	// it was before the session. That matters because a colorspace change
	// black-flashes, and a cancel that left the swapchain in a different state
	// than the one the player started from would be a visible bug, not a nitpick.
	if (Settings != nullptr && bUsingHDRBranch)
	{
		Settings->RevertHDROutputCalibration();
	}

	// SDR, from the snapshot taken in BeginCalibration. Written even on the HDR
	// branch: the two cvars are live and global, and a session that touched them
	// must put them back whatever branch it ran. The verdict is reported but
	// nothing is acted on — a Cancel that cannot restore is a bug worth seeing,
	// not a reason to leave the player in a half-reverted state.
	const bool bBiasRestored = WriteCVarFloat(GNAutoExposureBiasCVar, SavedExposureBiasEv);
	const bool bTransferRestored = WriteCVarInt(GNOutputDeviceCVar, SavedOutputTransfer);
	bLastWriteVerified = bBiasRestored && bTransferRestored;

	WorkingExposureBiasEv = SavedExposureBiasEv;
	WorkingOutputTransfer = SavedOutputTransfer;

	// No apply, no persist, no OnApplied. Cancel restores the previous values
	// exactly and says nothing about a result, because there is no result.
	bCalibrationActive = false;
	CurrentStep = EGNCalibStep::Done;

	RefreshDisplay();
	OnStepChanged(CurrentStep, FText::GetEmpty());

	// W99/RV11-H5: see ApplyCalibrationAndClose. Cancel is the other half of the
	// same contract — restore AND close. ⛔ The menu reaches this function from
	// CloseNitsCalibration, which nulls its CalibrationWidget pointer on the next
	// statement, so the menu close CANNOT be called from in here (NotifyClosed is
	// deliberately not used here for that reason). The player's Cancel button goes
	// through HandleCancel, which calls NotifyClosed after this returns; and a
	// menu-initiated close already clears the pointer itself.
	RemoveFromParent();
}

// The visual tree lives in its own file and is compiled in here, so the state
// machine and its presentation stay one translation unit and the appendix can
// reach the class's protected members without widening them.
#include "GNNitCalibrationWidget.inl"
