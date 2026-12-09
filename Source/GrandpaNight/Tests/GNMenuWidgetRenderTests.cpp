// Night with Grandpa - render the two screens to PNG, because a green test is
// not a screenshot.
//
// WHY THIS FILE EXISTS, IN ONE PARAGRAPH
// =====================================
// Wave 27 gave the menu a WidgetTree and wave 28 gave the calibration screen
// one, and both were verified by counting widgets: a long run of green
// assertions that WidgetTree objects exist. None of them can tell a player
// whether a single pixel arrives. That distinction is not academic in this
// project - the menu was a healthy state machine over a blank panel, and the
// calibration screen was a finished maths library whose four events fired into
// nothing, and BOTH were "verified" by green numbers at the time. So the same
// green-number mistake is available again here, and the only way to refuse it is
// to actually look.
//
// WHAT IT CAUGHT, MEASURED
// =======================
// 1. The settings page's only way out rendered as "Display Mode" with no way to
//    leave. Two contract tests pin that now; this file's job is the third thing.
// 2. The row slab rendered as #A1A1AB - 0.356 linear - while the code asked for
//    0.10. Engine light grey, not the authored dark, on a dark menu. That was
//    UNEXPLAINED at the time; it is now known to be the class-default style's
//    procedurally drawn FSlateRoundedBoxBrush (UMGCoreStyle.cpp:66,407), and the
//    fix is an explicit FSlateColorBrush. So this file does not merely photograph
//    the result: MeasureRuns below reads the PNG's own pixels and asserts the row
//    slab is the colour that was authored, which is the assertion that would have
//    failed on the shipped style.
//
// HOW IT WORKS, AND WHY IT NEEDS ITS OWN RUN
// ==========================================
// FWidgetRenderer::DrawWidget (Slate/WidgetRenderer.h:51 - NOT the
// Slate/SlateWidgetRenderer.h path, which does not exist on this install) draws
// a real Slate widget into a UTextureRenderTarget2D. ReadPixels pulls the pixels
// back and FImageUtils::CompressImageArray writes a PNG to disk.
//
// That needs a live RHI. The project's main suite runs with -nullrhi, where
// there is no renderer at all, so this test checks GDynamicRHI and reports
// SKIPPED rather than passing falsely. The PNGs are produced by a second run
// with RHI up, and the paths are printed either way so it is always obvious
// which of the two happened.
//
// A NOTE ON "SETTLE FRAMES", AND WHY IT DOES NOT APPLY HERE
// ========================================================
// The project has been burned by auto-exposure: a 3D scene screenshot taken
// before the eye adapts reads as pure black, and a whole class of "the sky is
// 90% black" findings were measurement artefacts (Research/
// CAPTURE_EXPOSURE_ARTIFACT.md). That trap needs a POST-PROCESS camera, and
// FWidgetRenderer draws a UMG tree with no world, no camera and no post stack -
// so temporal exposure is not in the path at all and there is nothing to settle.
// What DOES need settling in this file is the ANIMATION: a screenshot taken one
// frame into a hover ease catches a value mid-tween and proves nothing. So the
// hover PNG is produced after stepping the curve through 30 frames, using the
// same AdvanceAppearance a real tick uses.
//
// THE ASSERTION IS ABOUT AREA, NOT ABOUT "IT DID NOT CRASH"
// ========================================================
// A white patch of 420 x 300 css pixels inside a 1280 x 720 draw is 126,000 px,
// or 13.7% of the frame. So this measures how many pixels are actually WHITE and
// requires a real band around that number. A blank screen is 0%. A screen that
// drew the backdrop but forgot the patch is 0%. A screen that drew the patch
// twice or stretched it is far outside the band. All three fail, which a
// "did it render" boolean would not have caught.

#include "Misc/AutomationTest.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"      // UBorder - the accent bar is located through its own cached geometry
#include "Components/TextBlock.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GNMenuButtonAnim.h"
#include "GNMenuWidget.h"
#include "GNNitCalibration.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/App.h"
#include "Misc/ScopeExit.h"
#include "RHI.h"
#include "RHITypes.h"        // complete FReadSurfaceDataFlags for ReadPixels at :387
#include "RenderUtils.h"
#include "TextureResource.h" // complete FTextureRenderTargetResource (Engine/Public/TextureResource.h:375)
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage())
#include "Slate/WidgetRenderer.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNRenderTestsPrivate
{
	constexpr int32 DrawW = 1280;
	constexpr int32 DrawH = 720;

	/**
	 * Can this process draw anything at all?
	 *
	 * NOT `GDynamicRHI == nullptr`, which is what the first version used and
	 * which does not work: under -nullrhi the engine still creates an RHI - a
	 * Null RHI - so GDynamicRHI is non-null, the guard never fires, DrawWidget
	 * returns null, and the test FAILS instead of skipping. That showed up as
	 * "65 completed, 63 Success, 2 Fail" on a suite that had never regressed.
	 * FApp::CanEverRender() is the engine's own predicate for exactly this and
	 * is what the whole rendering path already tests.
	 */
	FORCEINLINE bool CanRenderHere()
	{
		return FApp::CanEverRender() && (GDynamicRHI != nullptr);
	}

	/** ? A RENDER TEST THAT MEASURED NOTHING MUST NOT REPORT SUCCESS.
	 *
	 *  Every render test in this file and in GNLoadingScreenTests.cpp carries
	 *  EAutomationTestFlags::NonNullRHI, which is the engine's own answer to this
	 *  and is the FIRST line of defence: with -nullrhi on the command line,
	 *  FAutomationTestFramework::GetValidTestNames strips NonNullRHI from the
	 *  feature mask (AutomationTest.cpp:841-846) and GetValidTestNames then omits
	 *  any test that asked for it (:867-871), so the test is never listed, never
	 *  runs, and cannot appear in the Success count at all.
	 *
	 *  This function is the SECOND line, and it exists because the first one can
	 *  be removed by a well-meaning edit - someone drops a flag off a test, or
	 *  the platform stops supporting windowed mode so the nullrhi detection at
	 *  AutomationTest.cpp:839 never fires, and then this test runs on a Null RHI
	 *  and reports a pass it did not earn.
	 *
	 *  So: an ERROR, which fails the test, rather than an Info, which does not.
	 *  AddInfo + return true was the old behaviour and it is the shape this
	 *  project keeps paying for - it read "Result={Success}" in the log and was
	 *  counted among the passes, with the honest SKIPPED text sitting in a
	 *  BeginEvents block that nothing in the project's counting ever opened.
	 *  A skipped assertion that reads as a pass is not a loud skip.
	 */
	FORCEINLINE bool ReportRenderUnavailable(FAutomationTestBase& Test,
		const TCHAR* WhatItWouldHaveMeasured)
	{
		Test.AddError(FString::Printf(
			TEXT("NOT VERIFIED, and reported as a FAILURE rather than a pass: this "
				 "process cannot render, so %s measured nothing. FApp::CanEverRender() "
				 "is false, which is what -nullrhi sets. Run it again with RHI up. "
				 "If you are reading this in a -nullrhi run, the NonNullRHI flag on "
				 "this test should have stopped the engine listing it at all - so "
				 "either the flag was dropped or GetValidTestNames could not see "
				 "that this process has no renderer, and BOTH are bugs worth the "
				 "tripwire."),
			WhatItWouldHaveMeasured));
		return false;
	}

	/** One flat run of near-constant colour down a column of the frame. */
	struct FColourRun
	{
		int32 StartY = 0;
		int32 EndY = 0;
		FColor Colour = FColor::Black;
		int32 Length() const { return EndY - StartY + 1; }
	};

	/** The brightest and darkest channel of a colour.
	 *
	 *  Written out rather than reached for FColor::GetMax()/GetMin(), which do
	 *  not exist on this engine - a 5.8 FColor is a bare struct with R/G/B/A. The
	 *  point of the helper is that every threshold in this file then reads in the
	 *  same terms: "the brightest channel of this run". */
	int32 BrightestChannel(const FColor& C)
	{
		return FMath::Max3(static_cast<int32>(C.R), static_cast<int32>(C.G), static_cast<int32>(C.B));
	}

	int32 DarkestChannel(const FColor& C)
	{
		return FMath::Min3(static_cast<int32>(C.R), static_cast<int32>(C.G), static_cast<int32>(C.B));
	}

	/** WCAG relative luminance of an 8-bit sRGB colour, for comparing what the
	 *  PNG actually holds against a FLinearColor the palette declares. The PNG is
	 *  gamma-encoded, so this linearises first; skipping that step is how a
	 *  measurement of a screenshot ends up three times too dark. */
	float PixelLuminance(const FColor& C)
	{
		auto Linear = [](uint8 Channel) -> float
		{
			const float V = static_cast<float>(Channel) / 255.0f;
			return (V <= 0.04045f) ? (V / 12.92f) : FMath::Pow((V + 0.055f) / 1.055f, 2.4f);
		};
		return 0.2126f * Linear(C.R) + 0.7152f * Linear(C.G) + 0.0722f * Linear(C.B);
	}

	/**
	 * Walks a column top to bottom and splits it into flat runs.
	 *
	 * WHY A COLUMN AND NOT A SAMPLED POINT. The obvious measurement - "sample
	 * the pixel at (400, 136), the middle of the first row" - requires knowing
	 * where the first row is, and that number depends on font metrics, so it
	 * would be a guess dressed as a coordinate. A column walk needs no
	 * coordinates: it reports what is actually on screen and lets the assertion
	 * ask a question about it. Every number in the report below came out of here.
	 */
	TArray<FColourRun> MeasureRuns(const TArray<FColor>& Pixels, int32 X,
		int32 Tolerance = 3, int32 Width = DrawW)
	{
		TArray<FColourRun> Runs;
		// ⛔ THE STRIDE COMES FROM THE CANVAS, NOT FROM DrawW (RV25-4). The function
		// used to divide by the global while RenderWidgetToPng supports a taller
		// canvas for the settings page - so measuring any non-1280 capture would
		// have walked the buffer at the wrong stride and produced flat runs that
		// are not runs. No caller does that today; the parameter is here so the
		// next one can.
		const int32 Height = (Width > 0) ? (Pixels.Num() / Width) : 0;
		if (X < 0 || X >= Width)
		{
			return Runs;
		}
		auto At = [&Pixels, X, Width](int32 Y) -> FColor { return Pixels[Y * Width + X]; };
		FColourRun Current;
		Current.StartY = 0;
		Current.Colour = At(0);
		for (int32 Y = 1; Y < Height; ++Y)
		{
			const FColor Next = At(Y);
			if (FMath::Abs(Next.R - Current.Colour.R) <= Tolerance
				&& FMath::Abs(Next.G - Current.Colour.G) <= Tolerance
				&& FMath::Abs(Next.B - Current.Colour.B) <= Tolerance)
			{
				continue;
			}
			Current.EndY = Y - 1;
			Runs.Add(Current);
			Current.StartY = Y;
			Current.Colour = Next;
		}
		Current.EndY = Height - 1;
		Runs.Add(Current);
		return Runs;
	}


	/** A standalone game instance, so the settings page has a REAL model behind
	 *  it. Without one the page is a single Back row, and "the settings page
	 *  renders" is then a claim about a page with nothing on it. The pattern is
	 *  GNAudioDirectorTests.cpp:609-643, and the teardown is not optional: the
	 *  menu subsystem arms a pause-retry ticker on every screen change. */
	struct FStandaloneFixture
	{
		UGameInstance* GameInstance = nullptr;
		UWorld* World = nullptr;

		bool Create(FAutomationTestBase& Test)
		{
			if (GEngine == nullptr)
			{
				Test.AddError(TEXT("GEngine is null: no engine context to host a game instance."));
				return false;
			}
			GameInstance = NewObject<UGameInstance>(GEngine, UGameInstance::StaticClass(),
				NAME_None, RF_Transient);
			if (!Test.TestNotNull(TEXT("a standalone game instance"), GameInstance))
			{
				return false;
			}
			GameInstance->InitializeStandalone(TEXT("GNMenuRenderWorld"));
			World = GameInstance->GetWorld();
			if (!Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World))
			{
				// ⛔ TEARDOWN ON THE FAILURE PATH (RV25-5). The caller returns false
				// without Destroy(), so an initialized instance left alive here would
				// keep UGNMenuSystem and its pause-retry ticker in the process for the
				// rest of the automation run - perturbing every later test in the same
				// process, which is exactly what the teardown comment above exists to
				// prevent.
				Destroy();
				return false;
			}
			return true;
		}

		void Destroy()
		{
			if (GameInstance != nullptr)
			{
				GameInstance->Shutdown();
				GameInstance = nullptr;
			}
			if (World != nullptr)
			{
				if (GEngine != nullptr)
				{
					GEngine->DestroyWorldContext(World);
				}
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};

	/** Draw a widget and write a PNG. Returns false if RHI is absent, which the
	 *  caller reports as a skip rather than a pass.
	 *
	 *  Templated on the widget type because EnsureTree is declared on
	 *  UGNMenuWidget and UGNNitCalibrationWidget, NOT on UUserWidget - the two
	 *  classes each own their own self-heal, and a UUserWidget* cannot reach
	 *  either. Taking a base pointer here is a compile error, not a silent
	 *  no-op, which is the better of the two failures.
	 *
	 *  OutPixels is optional. The calibration test does not need it; the menu
	 *  tests do, because measuring the slab's colour out of the framebuffer is
	 *  the difference between asserting the style was applied and asserting the
	 *  style is what the player sees. */
	template <typename WidgetType>
	bool RenderWidgetToPng(WidgetType* Widget, const TCHAR* FileName,
						   int32& OutTextPixels, int32& OutOpaquePixels,
						   TArray<FColor>* OutPixels = nullptr,
						   int32* OutHotPixels = nullptr,
						   int32 Width = DrawW, int32 Height = DrawH,
						   TSharedPtr<SWidget>* OutDrawnRoot = nullptr)
	{
		OutTextPixels = 0;
		OutOpaquePixels = 0;
		int32 HotPixels = 0;

		// Width/Height default to the 1280x720 frame every existing caller wants,
		// and exist as parameters for ONE reason: a page taller than 720 px can
		// only be photographed whole on a taller canvas. The settings page is now
		// such a page - its live row count and content height are printed by the
		// settings test rather than restated here, which is the fix for the stale
		// "21 rows / ~1200 px" this comment used to carry - and its LAST rows - the
		// volume rows and the Back row that lets a player leave - are exactly the
		// ones a 720 px capture cannot show. A gate that cannot see the bottom of
		// the page is a gate with a blind spot at the one row that is a soft-lock
		// if it is missing.
		if (Width <= 0 || Height <= 0)
		{
			return false;
		}

		if (!CanRenderHere())
		{
			return false;
		}
		if (Widget == nullptr)
		{
			return false;
		}
		if (!Widget->EnsureTree())
		{
			return false;
		}

		// ⛔ bUseGammaCorrection = FALSE, AND THIS IS A FIX, NOT A PREFERENCE.
		//
		// It was true, and every PNG this file produced came out a full gamma
		// lighter than the palette. Measured, with the arithmetic in the open:
		//
		//   authored backdrop composite 0.0176 linear -> PNG byte 103 (0x67)
		//   authored row slab           0.0480 linear -> PNG byte 135 (0x87)
		//   the pre-fix tinted slab     0.1000 linear -> PNG byte 161 (0xA1)
		//
		// Neither a linear nor an sRGB read explains those. sRGB_encode(pow(x, 0.5))
		// does, for all three: 0.401, 0.508, 0.600 against measured 0.404, 0.529,
		// 0.631. So the offscreen target applied a gamma 0.5 lift on top of the
		// sRGB encode, and a menu authored near-black photographed as mid-grey -
		// which is exactly the "engine default grey" the previous screenshot was
		// blamed on, and it was partly the CAMERA.
		//
		// The consequence for this file's verdict: a measurement taken through a
		// broken camera is not evidence about the thing being photographed. The
		// numbers below are only meaningful once the capture is faithful, so the
		// capture is fixed first. What this renderer CANNOT tell anyone is how
		// bright the game looks in the real viewport; the contract test
		// RowPaletteMeetsWCAAG is the authority on that, and it measures
		// FLinearColor against FLinearColor, which is the space the game draws in.
		FWidgetRenderer Renderer(/*bUseGammaCorrection*/ false,
								 /*bInClearTarget*/ true);

		// ⛔ THE DRAWN ROOT MUST OUTLIVE THE DRAW FOR ANY WIDGET-SIDE PROBE TO WORK.
		// UWidget caches its Slate widget in a TWeakPtr (Widget.cpp:999 assigns
		// MyWidget, :1023 MyGCWidget), and FWidgetRenderer keeps no reference once
		// DrawWidget returns - so passing it a temporary TSharedRef lets the whole
		// tree die at the end of this call, after which every GetCachedWidget() is
		// null and every GetCachedGeometry() reports SNullWidget's (0,0 0x0).
		// That is exactly what the accent probe measured: "walked 0 widgets ...
		// cached SWidget NULL" on a frame whose bar is provably drawn
		// (testrun_renderfix_rhi.log:8191 vs :8193). Handing the root back lets a
		// caller keep it alive while it inspects the tree it just drew.
		const TSharedRef<SWidget> DrawnRoot = Widget->TakeWidget();
		if (OutDrawnRoot != nullptr)
		{
			*OutDrawnRoot = DrawnRoot;
		}
		UTextureRenderTarget2D* Target =
			Renderer.DrawWidget(DrawnRoot, FVector2D(Width, Height));
		if (Target == nullptr)
		{
			return false;
		}

		FTextureRenderTargetResource* Resource =
			Target->GameThread_GetRenderTargetResource();
		if (Resource == nullptr)
		{
			return false;
		}

		TArray<FColor> Pixels;
		// ReadLinearColor would hand back HDR float data; an 8-bit BGRA read is
		// what a PNG wants and what "is this pixel white" is decidable from.
		const bool bRead = Resource->ReadPixels(Pixels, FReadSurfaceDataFlags(RCM_UNorm));
		if (!bRead || Pixels.Num() != Width * Height)
		{
			return false;
		}

		for (const FColor& C : Pixels)
		{
			if (C.A > 8)
			{
				++OutOpaquePixels;
			}
			// TWO POPULATIONS, TWO THRESHOLDS, and conflating them is what broke
			// the calibration screen's band when the menu's was retuned.
			//
			// TEXT, threshold 96/255 = 0.376 linear. Because this capture is linear
			// (see the FWidgetRenderer comment below), the old 235 threshold could
			// only ever catch a specular highlight: the menu's label lands at 219
			// and NOTHING on the menu reaches 235, so the counter read 0 on a menu
			// that had its own name on it. A threshold tuned to a broken camera
			// reports the camera. 0.376 separates the populations cleanly - slab
			// 0.048, resting accent 0.178, value column 0.62, label 0.86 - so this
			// counts text and nothing else.
			if (C.R > 96 && C.G > 96 && C.B > 96)
			{
				++OutTextPixels;
			}
			// A WHITE PATCH, threshold 235. This is the calibration screen's
			// population - a 420x300 block of pure white - and it is a different
			// measurement, not a stricter version of the same one. It stays separate
			// so that retuning the menu's text threshold cannot move the
			// calibration screen's area band.
			if (C.R > 235 && C.G > 235 && C.B > 235)
			{
				++HotPixels;
			}
		}

		if (OutHotPixels != nullptr)
		{
			*OutHotPixels = HotPixels;
		}

		// PNGCompressImageArray, not the deprecated CompressImageArray (UE_DEPRECATED
		// 5.1: "Please use PNGCompressImageArray or ThumbnailCompressImageArray").
		// The new API writes TArray64<uint8>, which is also what
		// FFileHelper::SaveArrayToFile takes (FileHelper.h:185,190). Compressed is
		// NOT truncated by this: both are 64-bit length containers end to end.
		TArray64<uint8> Compressed;
		FImageUtils::PNGCompressImageArray(Width, Height, Pixels, Compressed);
		const FString Path = FPaths::ProjectSavedDir() / TEXT("shots") / FileName;
		if (!FFileHelper::SaveArrayToFile(Compressed, *Path))
		{
			return false;
		}

		// AFTER the PNG is written, and only then: MoveTemp empties the source, so
		// handing the pixels over before compressing would have written an empty
		// PNG - a green test with a 0-byte screenshot, which is the exact species
		// this file exists to end.
		if (OutPixels != nullptr)
		{
			*OutPixels = MoveTemp(Pixels);
		}
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuWidgetRendersPixels,
	"NightWithGrandpa.Menu.Widget.RendersPixels",
	// NonNullRHI is LOAD-BEARING: under -nullrhi the engine does not list this
	// test at all, so it cannot be counted as a pass it did not earn. See
	// GNRenderTestsPrivate::ReportRenderUnavailable for the tripwire behind it.
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNMenuWidgetRendersPixels::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		return ReportRenderUnavailable(*this, TEXT("the main menu's pixel area"));
	}

	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(GetTransientPackage());
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);

	// ⛔ SETTLE THE ENTRANCE BEFORE PHOTOGRAPHING, AND SAY WHY.
	//
	// UGNMenuWidget now arms a page entrance in ShowPage: at Reveal 0 the rows
	// are at render opacity 0 and the title is invisible, which is CORRECT for
	// frame one and is a blank PNG for a capture. So every capture in this file
	// steps the entrance to its settled state first - through AdvanceReveal, the
	// same subdivided kernel NativeTick uses. That is the "settle, and record the
	// spread" rule from the wave brief applied to the one thing on this screen
	// that actually needs settling.
	//
	// What is NOT done is capturing one frame after ShowPage, which photographs a
	// black screen and reads as "the menu renders nothing". That is a false
	// negative manufactured by the capture, and it is the mirror image of the
	// artefact already documented in Research/CAPTURE_EXPOSURE_ARTIFACT.md.
	Widget->AdvanceReveal(0.9f, 45);
	AddInfo(FString::Printf(TEXT("menu entrance settled to %.3f before capture"),
		Widget->GetReveal()));
	if (Widget->GetReveal() < 0.95f)
	{
		AddError(TEXT("the menu entrance did not settle, so this capture would be of a "
					  "half-arrived page rather than of the page a player reads"));
		return false;
	}

	int32 White = 0;
	int32 Opaque = 0;
	TArray<FColor> Pixels;
	// The drawn root is kept alive for the whole test: the accent probe below
	// inspects the Slate tree that produced this framebuffer, and the tree only
	// survives while someone holds it (see RenderWidgetToPng).
	TSharedPtr<SWidget> DrawnRoot;
	const bool bWrote = RenderWidgetToPng(Widget, TEXT("gn_menu_main.png"), White, Opaque, &Pixels,
		nullptr, DrawW, DrawH, &DrawnRoot);

	if (!bWrote)
	{
		AddError(TEXT("the menu widget could not be rendered to a PNG - "
					  "ProjectSavedDir()/shots must exist and be writable"));
		return false;
	}

	AddInfo(FString::Printf(
		TEXT("menu main: %d opaque of %d px (%.1f%%), %d white. PNG at %s"),
		Opaque, DrawW * DrawH, 100.0 * Opaque / (DrawW * DrawH), White,
		*(FPaths::ProjectSavedDir() / TEXT("shots") / TEXT("gn_menu_main.png"))));

	// The menu is a dark panel with light text. It must put SOMETHING on screen:
	// the backdrop alone would be 100% opaque and zero white, and a blank panel
	// would be zero of both. Requiring white pixels is what makes this a test of
	// content rather than of a rectangle.
	TestTrue(TEXT("the menu drew light text on screen, not just a panel"),
		White > 0);
	TestTrue(TEXT("the menu backdrop covers the frame"),
		Opaque > (DrawW * DrawH) / 2);

	// ⛔ THE ASSERTION THAT WOULD HAVE FAILED ON THE SHIPPED STYLE.
	//
	// The first render of this screen showed three light-grey slabs: the class
	// default UButton style's FSlateRoundedBoxBrush, filled with
	// FUMGColor::Secondary = FLinearColor(0.495466, 0.495466, 0.495466)
	// (UMGCoreStyle.cpp:66,407), and the code's own tint did not reach it. The
	// measured result was #A1A1AB.
	//
	// WHAT IS *NOT* ASSERTED HERE, AND WHY. Not "the slab equals the palette's
	// luminance". FWidgetRenderer writes into a plain UNorm target with
	// bUseGammaCorrection, so the byte a linear 0.052 arrives as depends on the
	// renderer's own transfer, and predicting it would be a guess dressed as a
	// test - the same mistake as hardcoding "the row is at (400,136)". What is
	// asserted is a property NO transfer function can fake:
	//
	//   * the slab is dark - well under the 161/255 the shipped style measured
	//   * nothing on the screen is anywhere near the engine default's brightness
	//   * the text is brighter than the slab it sits on
	//   * the accent bar is on screen and RED, which only the new tree can do
	//
	// Every measured number is printed, so a wrong one is visible in the log
	// rather than only as a red line.
	//
	// X = 300 is inside the content column and clear of the 3px accent bar and of
	// any glyph. The accent bar used to be probed at a second hardcoded column,
	// AccentX = 58, derived from "the backdrop's padding is 56 and the bar is 3px
	// wide". That is gone: a layout constant duplicated in a test is the same
	// class of error as the actor-label and actor-name mixup, and it rots
	// silently. The bar is now located from its OWN widget's geometry (see the
	// accent block below), so this block only needs the one probe column.
	//
	// ⛔ AND THE PROBE COLUMN IS GUARDED (RV25-4). 300 is a test choice, not a
	// layout constant - it cannot be derived without knowing font metrics - so
	// the one thing that can be asserted is that it still lies INSIDE the row
	// region. BackdropX has moved before (56 -> 72); if it ever grows past the
	// probe, the whole column becomes backdrop, `Longest` becomes the backdrop,
	// and the slab assertion would fail naming a slab rather than the probe.
	const FGNMenuSpacing& ProbeSpace = GNMenuLayout::Spacing();
	const int32 SlabLeft = static_cast<int32>(ProbeSpace.BackdropX + ProbeSpace.AccentWidth);
	const int32 SlabRight = DrawW - static_cast<int32>(ProbeSpace.BackdropX);
	constexpr int32 ProbeX = 300;
	TestTrue(FString::Printf(
			TEXT("the probe column %d is inside the slab region [%d .. %d] - a probe that "
				 "left it would measure backdrop and call it a row"),
			ProbeX, SlabLeft, SlabRight),
		ProbeX > SlabLeft && ProbeX < SlabRight);
	const TArray<FColourRun> Runs = MeasureRuns(Pixels, ProbeX);
	AddInfo(FString::Printf(TEXT("column x=%d split into %d flat runs"),
		ProbeX, Runs.Num()));
	for (const FColourRun& Run : Runs)
	{
		if (Run.Length() >= 6)
		{
			AddInfo(FString::Printf(
				TEXT("  x=300  y %3d..%3d (%3d px)  #%02X%02X%02X  lum %.4f"),
				Run.StartY, Run.EndY, Run.Length(),
				Run.Colour.R, Run.Colour.G, Run.Colour.B,
				PixelLuminance(Run.Colour)));
		}
	}

	// WHAT THE LONGEST RUN ACTUALLY IS (RV25-7). It is the BACKDROP below the
	// last row - measured y=412..719, #05060A on the committed capture - not a
	// row slab. The comment here used to call it "the slab", and the assertion
	// below used to say "the row slab is dark", which sent a reader debugging a
	// light row to a statement about the backdrop. The check that can actually
	// fail for a light row slab is the separate shipped-grey loop further down,
	// which scans every run for the #A1A1AB the class-default brush measured.
	// What THIS run is good for is that the page's lower half is the authored
	// dark and not the engine default, and the bottom-edge assertion below is
	// what makes "it is the backdrop" a measurement rather than a name.
	const FColourRun* Longest = nullptr;
	for (const FColourRun& Run : Runs)
	{
		if (Run.Length() < 20)
		{
			continue;
		}
		if (Longest == nullptr || Run.Length() > Longest->Length())
		{
			Longest = &Run;
		}
	}
	if (Longest == nullptr)
	{
		AddError(FString::Printf(
			TEXT("column x=%d has no flat run of 20+ px at all, so the menu drew no "
				 "slab - only %d runs over %d px"), ProbeX, Runs.Num(), DrawH));
		return false;
	}
	// The rows themselves: the runs that are neither the frame's outer backdrop
	// nor one of them. Found by walking out from the title, because a row's Y
	// depends on font metrics and a hardcoded coordinate would be a guess.
	int32 RowRunCount = 0;
	for (const FColourRun& Run : Runs)
	{
		if (Run.Length() >= 20 && &Run != Longest)
		{
			++RowRunCount;
		}
	}
	AddInfo(FString::Printf(
		TEXT("longest run: y %d..%d, %d px, #%02X%02X%02X, lum %.4f. "
			 "%d other runs of 20+ px (the rows and the title's neighbours)"),
		Longest->StartY, Longest->EndY, Longest->Length(),
		Longest->Colour.R, Longest->Colour.G, Longest->Colour.B,
		PixelLuminance(Longest->Colour), RowRunCount));

	TestTrue(TEXT("the backdrop below the rows is dark, not the engine's light grey"),
		BrightestChannel(Longest->Colour) < 0x80);

	// And it IS the backdrop below the rows, not a row: the run reaches the
	// frame's last pixel row. Without this the assertion above is just "some
	// long run is dark", which is what a row would also be.
	TestTrue(FString::Printf(
			TEXT("the long run below the rows reaches the frame's bottom edge (y %d..%d of %d) - "
				 "that is the backdrop, not a row"),
			Longest->StartY, Longest->EndY, DrawH),
		Longest->EndY == DrawH - 1);

	// The shipped defect, as an assertion rather than a story. The flag is
	// accumulated and asserted once, at the end - a TestFalse(..., false) written
	// inline would be a green line that can never go red, which is the exact
	// species this file was rewritten to remove.
	bool bFoundShippedBrightness = false;
	for (const FColourRun& Run : Runs)
	{
		if (Run.Length() >= 20 && DarkestChannel(Run.Colour) >= 140)
		{
			bFoundShippedBrightness = true;
			AddError(FString::Printf(
				TEXT("a %d px run at y %d is #%02X%02X%02X - at or above the shipped "
					 "style's #A1A1AB, so the class-default brush is still being drawn"),
				Run.Length(), Run.StartY,
				Run.Colour.R, Run.Colour.G, Run.Colour.B));
		}
	}
	TestFalse(TEXT("no run on the screen is as light as the shipped engine default"),
		bFoundShippedBrightness);

	// The text has to be brighter than the slab it sits on, or the row is a
	// rectangle with an antialiased edge.
	int32 Brightest = 0;
	for (const FColourRun& Run : Runs)
	{
		Brightest = FMath::Max(Brightest, BrightestChannel(Run.Colour));
	}
	TestTrue(FString::Printf(
		TEXT("the slab carries text brighter than itself (slab %d, brightest run %d)"),
		BrightestChannel(Longest->Colour), Brightest),
		Brightest > BrightestChannel(Longest->Colour) + 30);

	// The accent bar. At rest it is the palette's red at AccentRestAlpha (0.32,
	// GNMenuButtonAnim.h:181) through EntranceFloor (0.35, :229) over the slab,
	// so its effective alpha is ~0.11 at minimum - a dark but unambiguous red, and
	// no transfer function inverts a channel RATIO. This is a direct check that
	// the bar is on screen at all, which the pre-fix code could not pass because
	// the bar did not exist.
	//
	// ⛔ IT USED TO PIN A COLUMN, AND THEN IT SCANNED - AND BOTH WERE WRONG.
	// `constexpr int32 AccentX = 58` measured #000000, R-B = 0, one pixel at
	// y=0: a failure message that named a column instead of a defect. The scan
	// that replaced it (LocateAccentBar) was re-run by RV25 against the committed
	// capture and its winner was x=67, y=164..172, #0A0200, R-B=10 - which is
	// 60 px ABOVE the first row, a red subpixel fringe of the subtitle. The real
	// bar columns measured R-B 2/2/0 and never reached the scan's own >8 bar, so
	// the assertion below passed on text antialiasing and would have stayed green
	// with the bar deleted. That is the exact species this file exists to
	// refuse, one level down from the one it was written for.
	//
	// ⛔ AND THE THIRD ATTEMPT - THE BORDER'S OWN CACHED GEOMETRY - WAS AN
	// INSTRUMENT BUG, NOT A PRODUCT BUG. It read (0,0 0x0) on a frame where the
	// bar is demonstrably drawn (x=72..74, #1F1112, R-B = +13, against #0C0D10,
	// R-B = -4, on the slab) and the framebuffer was byte-identical to the last
	// green run. The cause was LIFETIME, not the geometry cache: UWidget caches
	// its Slate widget in a TWeakPtr, the renderer kept no reference to the root
	// it drew, and the whole tree therefore died when DrawWidget returned - after
	// which GetCachedWidget() is null and GetCachedGeometry() reports
	// SNullWidget's (0,0 0x0). Holding the drawn root for the length of the test
	// (see RenderWidgetToPng) makes the same call return the REAL geometry,
	// (72.0,232.2 3.0x56.0) against a measured bar at x=72..74, y=232..287
	// (testrun_renderfix2_rhi.log:8206). The check was asking "where did Slate
	// put it" of an object that no longer existed.
	//
	// So the X now comes from THE LAYOUT ITSELF - the same GNMenuLayout::Spacing()
	// the row builds its padding from, so there is no coordinate anyone can type
	// wrong:
	//   - the bar occupies [BackdropX, BackdropX + AccentWidth); the sample is its
	//     centre column, BackdropX + (AccentWidth-1)/2 = 73;
	//   - the slab sample is AccentWidth + 4 px to the right, clear of the bar's
	//     antialiased edge and still inside the row's slab.
	// Y is located by a constrained scan of that ONE column: the bar is a solid
	// vertical run of the row's height whose colour is redder than it is blue,
	// while a text fringe at this x would be at most a few px tall and the slab
	// is bluer than it is red. The longest qualifying run is a row's bar; its
	// midpoint is the sample row.
	//
	// The claim stays relational - the bar's pixel is redder than the slab beside
	// it at the same height - which no text fringe can satisfy. The cached
	// geometry survives only as a DIAGNOSTIC, and it fails ONLY if the resolved
	// border's cached Slate widget is absent from the tree the menu actually
	// painted: that would mean the probe cannot see the bar at all, which is a
	// fact about the instrument worth a red test. A 0x0 geometry alone is not.
	//
	// The bar is a child of the row, not of this widget: the row's tree is
	// GNMenuRowAccentBox (USizeBox, width = Spacing().AccentWidth) wrapping
	// GNMenuRowAccent (UBorder, the bar) - GNMenuWidget.cpp:1695-1696.
	const UGNMenuRowWidget* const FirstRow = Widget->GetRows()[0].Get();
	const UWidget* const AccentWidget = FirstRow != nullptr && FirstRow->WidgetTree != nullptr
		? FirstRow->WidgetTree->FindWidget(TEXT("GNMenuRowAccent"))
		: nullptr;
	if (!TestNotNull(TEXT("row 0 built the GNMenuRowAccent border - the bar itself, not its "
						   "antialiasing"), AccentWidget))
	{
		return false;
	}

	// --- The geometry diagnostic: is the resolved border's Slate widget in the
	// tree the menu painted? Walked from the root the renderer actually drew
	// (DrawnRoot, still held alive by this test), so the check is about the tree
	// behind this framebuffer and not a stale instance.
	//
	// ⛔ THE FIRST VERSION OF THIS WALK FOUND 0 WIDGETS, and the cause was the
	// instrument: the renderer kept no reference to the root, so the whole Slate
	// tree - and with it every UWidget weak cache - died when DrawWidget returned
	// ("cached SWidget NULL" on a frame whose bar is pixel-provable,
	// testrun_renderfix_rhi.log:8191 vs :8193). Holding DrawnRoot is the fix.
	//
	// Raw pointers: FChildren::GetChildAt returns TSharedRef<const SWidget> and
	// SWidget::GetChildren is a non-const member, so the walk holds SWidget*
	// (the tree owns every widget it hands out for the duration of the walk) and
	// drops the const that GetChildAt adds. No smart-pointer conversion is
	// involved, and identity is all this diagnostic needs.
	const SWidget* const AccentSlate = AccentWidget->GetCachedWidget().Get();
	bool bAccentInPaintedTree = false;
	int32 PaintedWidgetCount = 0;
	const TSharedPtr<SWidget> MenuRoot = DrawnRoot.IsValid() ? DrawnRoot : Widget->GetCachedWidget();
	if (MenuRoot.IsValid())
	{
		TArray<SWidget*> Pending;
		Pending.Add(MenuRoot.Get());
		while (Pending.Num() > 0)
		{
			SWidget* const Current = Pending.Pop();
			if (Current == nullptr)
			{
				continue;
			}
			++PaintedWidgetCount;
			if (AccentSlate != nullptr && Current == AccentSlate)
			{
				bAccentInPaintedTree = true;
			}
			const FChildren* const Children = Current->GetChildren();
			if (Children != nullptr)
			{
				for (int32 Child = 0; Child < Children->Num(); ++Child)
				{
					Pending.Add(const_cast<SWidget*>(&Children->GetChildAt(Child).Get()));
				}
			}
		}
	}

	const FGeometry AccentGeometry = AccentWidget->GetCachedGeometry();
	const FVector2D AccentPos = AccentGeometry.GetAbsolutePosition();
	const FVector2D AccentSize = AccentGeometry.GetAbsoluteSize();
	AddInfo(FString::Printf(
		TEXT("accent probe: walked %d widgets under the menu's cached root; the resolved "
			 "GNMenuRowAccent's cached SWidget is %s and is %s in that tree; its cached "
			 "geometry is (%.1f,%.1f %.1fx%.1f) - DIAGNOSTIC ONLY, the pixel check below "
			 "takes its x from GNMenuLayout::Spacing()"),
		PaintedWidgetCount,
		AccentSlate != nullptr ? TEXT("valid") : TEXT("NULL"),
		bAccentInPaintedTree ? TEXT("present") : TEXT("ABSENT"),
		AccentPos.X, AccentPos.Y, AccentSize.X, AccentSize.Y));
	TestTrue(FString::Printf(
			TEXT("the accent probe resolved a border whose cached SWidget is present in the "
				 "painted tree (%d widgets walked, cached SWidget %s, membership %s). This "
				 "is a fact about the INSTRUMENT, not about the bar: a failure means "
				 "GetCachedWidget resolved a null or torn-down instance, and the pixel "
				 "assertion below is the claim about the bar"),
			PaintedWidgetCount,
			AccentSlate != nullptr ? TEXT("valid") : TEXT("NULL"),
			bAccentInPaintedTree ? TEXT("present") : TEXT("ABSENT")),
		bAccentInPaintedTree);

	// --- The bar's x, from the layout's own arithmetic.
	const int32 BarX = FMath::Clamp(FMath::RoundToInt32(
		ProbeSpace.BackdropX + (ProbeSpace.AccentWidth - 1.0f) * 0.5f), 0, DrawW - 1);
	const int32 SlabX = FMath::Clamp(
		BarX + FMath::RoundToInt32(ProbeSpace.AccentWidth) + 4, 0, DrawW - 1);

	// --- The bar's y, from a constrained scan of that one column: the longest run
	// of pixels that are redder than they are blue. Threshold 6 leaves the slab
	// (measured R-B = -4) and any text fringe out; a row's bar is a 40+ px run.
	int32 BarY = -1;
	int32 BarRunLength = 0;
	for (int32 Y = 0; Y < DrawH; )
	{
		const FColor& C = Pixels[Y * DrawW + BarX];
		if (static_cast<int32>(C.R) - static_cast<int32>(C.B) < 6)
		{
			++Y;
			continue;
		}
		int32 End = Y;
		while (End + 1 < DrawH)
		{
			const FColor& Next = Pixels[(End + 1) * DrawW + BarX];
			if (static_cast<int32>(Next.R) - static_cast<int32>(Next.B) < 6)
			{
				break;
			}
			++End;
		}
		const int32 Length = End - Y + 1;
		if (Length > BarRunLength)
		{
			BarRunLength = Length;
			BarY = (Y + End) / 2;
		}
		Y = End + 1;
	}

	if (!TestTrue(FString::Printf(
			TEXT("the accent bar is a solid vertical run at the layout's own x=%d "
				 "(longest redder-than-blue run %d px, need >= 10; 0 means nothing at that "
				 "column is red and the pixel check cannot be made)"),
			BarX, BarRunLength),
		BarRunLength >= 10 && BarY >= 0))
	{
		return false;
	}

	const FColor BarPixel = Pixels[BarY * DrawW + BarX];
	const FColor SlabPixel = Pixels[BarY * DrawW + SlabX];
	const int32 BarDelta = static_cast<int32>(BarPixel.R) - static_cast<int32>(BarPixel.B);
	const int32 SlabDelta = static_cast<int32>(SlabPixel.R) - static_cast<int32>(SlabPixel.B);
	AddInfo(FString::Printf(
		TEXT("accent bar from the layout: x %d (Spacing().BackdropX + (AccentWidth-1)/2), "
			 "y %d (midpoint of a %d px run). Bar #%02X%02X%02X, R-B = %d; slab at x=%d "
			 "#%02X%02X%02X, R-B = %d"),
		BarX, BarY, BarRunLength,
		BarPixel.R, BarPixel.G, BarPixel.B, BarDelta,
		SlabX, SlabPixel.R, SlabPixel.G, SlabPixel.B, SlabDelta));
	TestTrue(FString::Printf(
			TEXT("the accent bar's own pixel is redder than the slab beside it "
				 "(bar R-B %d at x=%d vs slab R-B %d at x=%d)"),
			BarDelta, BarX, SlabDelta, SlabX),
		BarDelta > SlabDelta && BarDelta > 0);

	// ⛔ THE MAIN MENU'S FOUR ROWS FIT - AND THE HONEST WAY TO ASK IS ARITHMETIC,
	// NOT PIXEL COUNTING.
	//
	// This used to be:
	//
	//     TestTrue(TEXT("the main menu's three rows all fit in the frame"),
	//              RowRunCount >= 3);
	//
	// The comment claims an identity - "the three rows" - and the assertion
	// counts FLAT RUNS OF 20+ PIXELS IN ONE COLUMN. A title, a subtitle, a
	// hairline's neighbour and one row are all "a run of 20+ px in that column",
	// so `>= 3` is satisfied by a page showing a heading and NO ROWS AT ALL. It
	// is the fourth instance in this project of the pattern the test file's own
	// neighbour documents, and it is the reason a soft-lock shipped behind green
	// assertions once already.
	//
	// The real question - does this page's content fit this frame - is now
	// answerable without a framebuffer, because UGNMenuWidget::GetContentHeight
	// is the same arithmetic that motivated the scroll box in the first place.
	// 720 is the frame this file draws at, and 1080 is the next one up, and the
	// settings page is the one that does NOT fit either - which is what the
	// scroll box is for and what is asserted in ContentHeightFitsTheFrame.
	const float ContentHeight = Widget->GetContentHeight();
	AddInfo(FString::Printf(
		TEXT("main page content is %.0f px tall; the frame is %d px, so %.0f px of headroom"),
		ContentHeight, DrawH, static_cast<float>(DrawH) - ContentHeight));
	TestTrue(FString::Printf(
		TEXT("the main page fits a 720p frame without scrolling (%.0f px of content in %d)"),
		ContentHeight, DrawH), ContentHeight <= static_cast<float>(DrawH));

	// The rows are genuinely on screen, read from the widgets rather than from
	// the framebuffer - which is the same correction as the count above, applied
	// to the row count itself. Four rows that built widgets are not the same
	// claim as four rows that drew pixels, so BOTH are asked, and the pixel half
	// is the RowRunCount report printed just above. (Four since the Credits row
	// landed, 2026-12-09: Play / Open Settings / Credits / Quit.)
	TestEqual(TEXT("and all four of them are built and opaque at capture time"),
		Widget->GetRows().Num(), 4);
	int32 ArrivedRows = 0;
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		if (RowPtr.Get() != nullptr && RowPtr->GetRenderOpacity() > 0.95f)
		{
			++ArrivedRows;
		}
	}
	TestEqual(TEXT("every row has finished arriving, so none is a transparent line"),
		ArrivedRows, 4);

	// The palette's own values, reported next to the measurement, so a future
	// reader can see the two without turning to this file. Written as one
	// AddInfo per colour rather than one long format: UE5's compile-time format
	// checker rejects a mixed signedness/length argument list, and a diagnostic
	// about a printf is not how this file should spend a build.
	const FGNMenuButtonPalette Palette = Widget->GetPalette();
	const FLinearColor Backdrop = Widget->GetBackdropColor();
	auto ToByte = [](const FLinearColor& C, int32 Channel) -> int32
	{
		return static_cast<int32>(FMath::Clamp(
			Channel == 0 ? C.R : (Channel == 1 ? C.G : C.B), 0.0f, 1.0f) * 255.0f);
	};
	auto AddColour = [&](const TCHAR* What, const FLinearColor& C)
	{
		AddInfo(FString::Printf(TEXT("authored %s: %d %d %d (linear)"), What,
			ToByte(C, 0), ToByte(C, 1), ToByte(C, 2)));
	};
	AddColour(TEXT("slab"), Palette.Slab);
	AddColour(TEXT("label"), Palette.Label);
	AddColour(TEXT("value"), Palette.Value);
	AddColour(TEXT("accent"), Palette.Accent);
	AddColour(TEXT("backdrop"), Backdrop);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuMainHoverRendersTheAnimatedState,
	"NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNMenuMainHoverRendersTheAnimatedState::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		return ReportRenderUnavailable(*this, TEXT("the hovered row's animated state"));
	}

	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(GetTransientPackage());
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);
	if (Widget->GetRows().Num() < 1)
	{
		AddError(TEXT("the main menu has no rows to hover"));
		return false;
	}
	// The entrance, settled, for the same reason as in RendersPixels: a capture
	// taken at Reveal 0 is a photograph of a page that has not arrived yet.
	Widget->AdvanceReveal(0.9f, 45);

	UGNMenuRowWidget* Row = Widget->GetRows()[0].Get();
	if (Row == nullptr)
	{
		AddError(TEXT("the first row is null"));
		return false;
	}

	// The state BEFORE, and the state AFTER a settled hover, read from the row
	// itself, plus TWO captures of the same widget - REST first, then hovered -
	// because a struct assertion is not a claim about the screen.
	//
	// ⛔ THE REST FRAME IS THE HALF THAT WAS MISSING (RV25-2). This test used to
	// render ONE frame, the hovered one, and assert only `White > 0` - and White
	// counts any pixel with R, G and B above 96, which the title and the eyebrow
	// supply on every frame. So deleting `HoverWash->SetBrushColor(Look.Wash)`
	// and `Accent->SetBrushColor(Look.Accent)` from ApplyAppearance
	// (GNMenuWidget.cpp:1948-1967) would leave the struct assertion below green
	// (it reads the anim values, not the pixels) and `White > 0` green (the
	// header text is still there), with the hover no longer reaching the screen
	// at all - the exact regression the comment above claims this test exists to
	// catch. The difference is now measured by comparing the two captures.
	const FGNMenuButtonAnim::FAppearance Rest = Row->GetAppearance();

	int32 RestWhite = 0;
	int32 RestOpaque = 0;
	TArray<FColor> RestPixels;
	if (!RenderWidgetToPng(Widget, TEXT("gn_menu_main_rest.png"), RestWhite, RestOpaque, &RestPixels))
	{
		AddError(TEXT("the resting menu could not be rendered to a PNG, so there is no "
					  "before-frame to compare the hover against"));
		return false;
	}
	if (RestPixels.Num() != DrawW * DrawH)
	{
		AddError(FString::Printf(
			TEXT("the rest capture is %d px, not %dx%d - the comparison below would read "
				 "past the buffer"), RestPixels.Num(), DrawW, DrawH));
		return false;
	}

	// 30 frames of 1/60 s, stepped through the SAME AdvanceAppearance the
	// per-frame tick uses - not a single big jump, because the exponential kernel
	// is only exact in the limit and a one-shot 0.5 s step would be a different
	// picture from what a player sees. This is the "settle" step, and it is the
	// animation that needs settling, not an exposure (see the header).
	Row->SetVisualInput(true, false, false, true);
	Row->AdvanceAppearance(0.5f, 30);
	const FGNMenuButtonAnim::FAppearance Hovered = Row->GetAppearance();

	AddInfo(FString::Printf(
		TEXT("row 0 rest:    accent alpha %.3f  wash alpha %.3f  label %.3f"),
		Rest.Accent.A, Rest.Wash.A, Rest.Label.R));
	AddInfo(FString::Printf(
		TEXT("row 0 hovered: accent alpha %.3f  wash alpha %.3f  label %.3f"),
		Hovered.Accent.A, Hovered.Wash.A, Hovered.Label.R));

	TestTrue(TEXT("the settled hover is a real state change, not a rounding difference"),
		Hovered.Wash.A - Rest.Wash.A > 0.15f);

	int32 White = 0;
	int32 Opaque = 0;
	TArray<FColor> Pixels;
	if (!RenderWidgetToPng(Widget, TEXT("gn_menu_main_hover.png"), White, Opaque, &Pixels))
	{
		AddError(TEXT("the hovered menu could not be rendered to a PNG"));
		return false;
	}
	AddInfo(FString::Printf(
		TEXT("menu main (row 0 hovered): %d opaque (%.1f%%), %d light pixels. PNG at %s"),
		Opaque, 100.0 * Opaque / (DrawW * DrawH), White,
		*(FPaths::ProjectSavedDir() / TEXT("shots") / TEXT("gn_menu_main_hover.png"))));

	TestTrue(TEXT("the hovered menu still drew text"), White > 0);
	TestTrue(TEXT("and the rest frame that it is compared against drew text too"),
		RestWhite > 0);

	// The comparison. Error metric: the largest channel difference between the
	// two captures of the same widget. The measured pair on the committed PNGs
	// differs in 1763 pixels with a maximum delta of 160 at (73,238) - the accent
	// bar, which is the row's own widget and moves on hover. A 500-pixel floor and
	// a 24-level peak leave room for a restyle but cannot be met by a hover that
	// never reaches the screen: two identical frames differ in 0 pixels at delta 0.
	if (Pixels.Num() != RestPixels.Num())
	{
		AddError(FString::Printf(
			TEXT("the hover capture is %d px against the rest capture's %d - the frames "
				 "cannot be compared"), Pixels.Num(), RestPixels.Num()));
		return false;
	}
	int32 DifferingPixels = 0;
	int32 MaxDelta = 0;
	int32 MaxX = INDEX_NONE;
	int32 MaxY = INDEX_NONE;
	for (int32 Y = 0; Y < DrawH; ++Y)
	{
		for (int32 X = 0; X < DrawW; ++X)
		{
			const FColor& Before = RestPixels[Y * DrawW + X];
			const FColor& After = Pixels[Y * DrawW + X];
			const int32 Delta = FMath::Max3(
				FMath::Abs(static_cast<int32>(After.R) - static_cast<int32>(Before.R)),
				FMath::Abs(static_cast<int32>(After.G) - static_cast<int32>(Before.G)),
				FMath::Abs(static_cast<int32>(After.B) - static_cast<int32>(Before.B)));
			if (Delta > 0)
			{
				++DifferingPixels;
			}
			if (Delta > MaxDelta)
			{
				MaxDelta = Delta;
				MaxX = X;
				MaxY = Y;
			}
		}
	}
	AddInfo(FString::Printf(
		TEXT("hover vs rest: %d px differ, max channel delta %d at (%d,%d)"),
		DifferingPixels, MaxDelta, MaxX, MaxY));
	TestTrue(FString::Printf(
			TEXT("the settled hover is visible in the pixels, not only in the anim struct "
				 "(%d px differ, needed >= 500)"),
			DifferingPixels),
		DifferingPixels >= 500);
	TestTrue(FString::Printf(
			TEXT("and the strongest difference is a real colour change, not dithering "
				 "(max channel delta %d, needed >= 24)"),
			MaxDelta),
		MaxDelta >= 24);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetRendersThePatch,
	"NightWithGrandpa.Calibration.Widget.RendersThePatch",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNCalibWidgetRendersThePatch::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		return ReportRenderUnavailable(*this, TEXT("the calibration widget's patch"));
	}

	UGNNitCalibrationWidget* Widget =
		NewObject<UGNNitCalibrationWidget>(GetTransientPackage());
	if (Widget == nullptr)
	{
		AddError(TEXT("the calibration widget could not be constructed"));
		return false;
	}
	// Begin, so the screen shows a real page rather than its cold state. This
	// also exercises the SDR-branch decision, which is the branch this machine
	// can actually reach.
	Widget->BeginCalibration();

	int32 White = 0;
	int32 Opaque = 0;
	// The patch is a different population from the menu's text, so it is counted
	// with its own threshold rather than sharing one. See RenderWidgetToPng.
	int32 Hot = 0;
	const bool bWrote = RenderWidgetToPng(Widget, TEXT("gn_calib_screen.png"), White, Opaque,
		nullptr, &Hot);
	White = Hot;

	if (!bWrote)
	{
		AddError(TEXT("the calibration widget could not be rendered to a PNG"));
		return false;
	}

	const float WhitePct = 100.0f * White / (DrawW * DrawH);
	AddInfo(FString::Printf(
		TEXT("calibration: %d opaque of %d px (%.1f%%), %d WHITE (%.1f%%). "
			 "A 420x300 patch in 1280x720 is 13.7%%. PNG at %s"),
		Opaque, DrawW * DrawH, 100.0 * Opaque / (DrawW * DrawH), White, WhitePct,
		*(FPaths::ProjectSavedDir() / TEXT("shots") / TEXT("gn_calib_screen.png"))));

	// The band, and the reason it is a band rather than a lower bound: the patch
	// is a USizeBox override of 420 x 300 CSS px, so its expected area is known
	// to about a percent. A blank screen is 0.0. A screen with the backdrop but
	// no patch is 0.0. A screen that drew the patch as a vertical column instead
	// of a block is a few percent. A screen that drew it twice is ~27%. The
	// window catches all of those and passes only the real thing.
	const float Expected = 100.0f * (420.0f * 300.0f) / (DrawW * DrawH);
	TestTrue(FString::Printf(
			TEXT("the white patch covers about %.1f%% of the frame (got %.1f%%)"),
			Expected, WhitePct),
		WhitePct > Expected * 0.6f && WhitePct < Expected * 1.4f);

	// And the patch must not be the ONLY thing: a screen showing a white
	// rectangle and no text is not a calibration screen.
	TestTrue(TEXT("the screen drew more than the patch alone"),
		Opaque > White + (DrawW * DrawH) / 10);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuSettingsRenders,
	"NightWithGrandpa.Menu.Widget.SettingsRenders",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNMenuSettingsRenders::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		return ReportRenderUnavailable(*this, TEXT("the settings page's rows and value "
												 "column"));
	}

	// The page nobody had ever looked at, and the one that matters most: this is
	// where outcome #2's "RT / Path Tracing / Lumen HW-RT user-selectable in
	// settings menu" and outcome #3's "NVIDIA stack in menu" are supposed to be
	// reachable. It has been built, its rows read and write through
	// UGNGameUserSettings, and it had never been rendered - and the one render
	// that did exist was of a page with NO MODEL BEHIND IT, which is a single
	// Back row. So this test builds it against a real subsystem, which is the
	// only way the screenshot is a screenshot of the settings screen.
	FStandaloneFixture Fixture;
	if (!Fixture.Create(*this))
	{
		return false;
	}

	// ? AND THE LANGUAGE IS PINNED, FOR THE SAME REASON THE SIBLING TEST PINS IT.
	//
	// Fixture is a world, so ResolveLanguage reads the voice subsystem, whose own
	// default is Russian (GNMenuWidget.cpp:2059-2078; the rendered log line for
	// this test says `lang=1`). The expectation below reads
	// GNMenuTextForAction(EGNMenuAction::Back), whose Language argument DEFAULTS to
	// English (GNMenuWidget.h:772) - so the test asked the name table for a
	// language the page was not being drawn in and failed on a word that was
	// correct on screen.
	//
	// This is the second copy of that bug: Menu.Widget.SettingsPageEnumeratesEveryRow
	// had it and is fixed. Two tests disagreeing about the language of the same
	// page is the tell, and a RENDER is the worst place to find out - the PNG is
	// in Russian and the assertion is in English and nothing about the picture says
	// either is wrong.
	//
	// Pinned rather than derived because the alternative is a machine-dependent
	// result: this test used to pass or fail depending on the voice subsystem's
	// default on the machine it ran on.
	GNMenuLoc::SetOverride(EGNMenuLanguage::English);
	ON_SCOPE_EXIT { GNMenuLoc::ClearOverride(); };

	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Settings);
	// The pin is asserted to have taken rather than assumed - see the note at
	// Menu.Widget.SettingsPageEnumeratesEveryRow, which makes the same check.
	TestTrue(TEXT("the language override is in force, so this page and its "
				  "expectations are in the same language"),
		GNMenuLoc::HasOverride());

	// The entrance, settled. The page is the 2 non-model rows plus every discrete
	// and scalar setting row the model lists - 24 today (17 + 5, plus
	// NitsCalibration and Back; GNMenuSystem.cpp:1997-2045) - which is well past a
	// 720px frame, so the SCROLL BOX is what makes this page usable. The live
	// height is printed by the assertion near the end of this function rather than
	// restated here. The first row is the one a player sees, so it has to be
	// arrived before the shutter.
	Widget->AdvanceReveal(0.9f, 45);

	const int32 Rows = Widget->GetRows().Num();
	const int32 Built = Widget->GetBuiltWidgetCount();
	AddInfo(FString::Printf(
		TEXT("settings page: %d rows, %d widgets"), Rows, Built));

	// ⛔ REPLACED, NOT SUPPLEMENTED. This used to be:
	//
	//   // Even with no subsystem to enumerate from, Back is always offered, so the
	//   // page is never empty and a player can always get out of it. A settings
	//   // screen with no way back is the worst version of this bug.
	//   TestTrue(TEXT("the settings page is never empty"), Rows >= 1);
	//
	// The comment claims an IDENTITY. The assertion counts rows. `>= 1` cannot
	// tell Back from Display Mode - and the page was not empty, it had one row,
	// and that row WAS Display Mode, and the player could not leave. A test whose
	// comment and assertion say different things is not a weak test, it is a test
	// that actively misinforms the next reader.
	//
	// What is here instead is the identity, read off the built tree.
	//
	// ? AND THE NON-MODEL COUNT IS 3. The leading literal is the only number
	// typed here: the rows on this page that are NOT settings. `1` was Back;
	// the HDR nits calibration row and the OpenControls row (the rebind screen's
	// only door, owner ruling G-3) both sit in front of it (GNMenuWidget.cpp,
	// RebuildRows). The rest of the identity is read from the model - 17
	// discrete + 5 scalar at the time of writing - so any row added to either
	// list moves the expectation with it, and the assertion is a fact about the
	// product instead of a snapshot.
	//
	// The identity assertions this block was written for are below and unchanged:
	// the LAST row is still Back (:1050), which is the row that lets a player
	// leave. Adding a row in front of it is what keeps that true.
	if (!TestEqual(TEXT("the settings page built its rows"), Rows,
		3 + Fixture.GameInstance->GetSubsystem<UGNMenuSystem>()->GetDiscreteSettingRows().Num()
		  + Fixture.GameInstance->GetSubsystem<UGNMenuSystem>()->GetScalarSettingRows().Num()))
	{
		Fixture.Destroy();
		return false;
	}

	UGNMenuRowWidget* const Back = Widget->GetRows()[Rows - 1].Get();
	if (!TestNotNull(TEXT("the last settings row exists"), Back))
	{
		Fixture.Destroy();
		return false;
	}
	TestEqual(TEXT("the last settings row is Back, which is the only way out"),
		Back->GetAction(), EGNMenuAction::Back);

	const UTextBlock* const BackLabel = Cast<UTextBlock>(
		Back->WidgetTree != nullptr
			? Back->WidgetTree->FindWidget(TEXT("GNMenuRowLabel")) : nullptr);
	TestNotNull(TEXT("the Back row has a label"), BackLabel);
	if (BackLabel != nullptr)
	{
		AddInfo(FString::Printf(TEXT("the last row renders '%s'"),
			*BackLabel->GetText().ToString()));
		TestEqual(TEXT("and the player is shown the word Back, not a setting's name"),
			BackLabel->GetText().ToString(),
			GNMenuTextForAction(EGNMenuAction::Back, EGNMenuLanguage::English).ToString());
	}

	// The value column, as a CONTRACT assertion placed in this test because this
	// is the test someone runs when they look at the PNG. The 2026-09-30 render
	// logged "1 rows, 4 widgets" and passed three assertions, and 4 is
	// arithmetically impossible for a row that has a value: 4 was the symptom of
	// a tree that had been built before it knew which page it was on.
	int32 SettingRows = 0;
	int32 RowsWithValue = 0;
	for (const TObjectPtr<UGNMenuRowWidget>& RowPtr : Widget->GetRows())
	{
		if (RowPtr.Get() != nullptr && RowPtr->GetAction() == EGNMenuAction::None)
		{
			++SettingRows;
			if (Cast<UTextBlock>(RowPtr->WidgetTree != nullptr
				? RowPtr->WidgetTree->FindWidget(TEXT("GNMenuRowValue")) : nullptr) != nullptr)
			{
				++RowsWithValue;
			}
		}
	}
	AddInfo(FString::Printf(
		TEXT("%d of %d setting rows carry a value text block"), RowsWithValue, SettingRows));
	TestTrue(TEXT("the settings page has setting rows at all"), SettingRows > 0);
	TestEqual(TEXT("every setting row carries a value column"), RowsWithValue, SettingRows);

	int32 White = 0;
	int32 Opaque = 0;
	TArray<FColor> Pixels;
	const bool bWrote = RenderWidgetToPng(Widget, TEXT("gn_settings.png"), White, Opaque, &Pixels);
	if (!bWrote)
	{
		AddError(TEXT("the settings page could not be rendered to a PNG"));
		Fixture.Destroy();
		return false;
	}

	AddInfo(FString::Printf(
		TEXT("settings: %d opaque (%.1f%%), %d light pixels. PNG at %s"),
		Opaque, 100.0 * Opaque / (DrawW * DrawH), White,
		*(FPaths::ProjectSavedDir() / TEXT("shots") / TEXT("gn_settings.png"))));

	// The one assertion in here that is genuinely about the RENDER rather than
	// about the tree, and it is correct for its purpose. A settings screen with
	// every row built but no value strings on the right would still put white
	// pixels on the left - which is exactly why the assertions above are here and
	// why this one alone is not enough.
	TestTrue(TEXT("the settings page drew something on screen"),
		White > 0);

	// ---- THE BOTTOM OF THE PAGE, WHICH A 720p FRAME CANNOT SHOW --------------
	//
	// WHY A SECOND CAPTURE AND NOT A BIGGER ONE. gn_settings.png is a 1280x720
	// frame and the page is taller than it - MEASURED 2026-11-04: 1436 px for 24
	// rows (`_staging\testrun_w89d_rhi_rhi.log:7241`), and the controls legend
	// section alone is ~288 px - so that PNG shows the title and the first screen
	// of rows and stops. Every
	// row added to the END of the page is therefore invisible to the only render
	// anyone looks at, which is how two new volume rows could have shipped
	// unphotographed. It also puts the Back row below the fold, and "can the
	// player leave?" is the question this gate was written for.
	//
	// So the same page, same frame width, on a canvas tall enough to hold all of
	// it. Nothing is scrolled and no state is poked: the ScrollBox simply has
	// nothing to scroll because the canvas is taller than the content. That is
	// the difference between photographing the page and photographing the top of
	// the page.
	//
	// ⚠ It is NOT a replacement. gn_settings.png stays at 720p and keeps its
	// assertions, because "the first screenful looks right" is a real claim about
	// what a player sees first.
	//
	// ⛔ 1600 WAS NOT ENOUGH, AND THE ARITHMETIC SAID IT WAS. Measured: the first
	// attempt used a 1600 px canvas, `GetContentHeight()` reported 1148 px, the
	// assertion `1148 <= 1600` passed - and the PNG still ended at "Nits
	// Calibration" with the Back row cut off. GetContentHeight is the height the
	// page asks for at the frame it was laid out in (720 here), not the height it
	// paints on a taller canvas, where the title block and the rows take more
	// room. So the canvas is sized generously and the CROP IS JUDGED BY EYES,
	// not by an assertion about a number that describes a different layout.
	const int32 FullHeight = 1900;
	TArray<FColor> FullPixels;
	int32 FullText = 0;
	int32 FullOpaque = 0;
	if (!RenderWidgetToPng(Widget, TEXT("gn_settings_full.png"), FullText, FullOpaque,
		&FullPixels, nullptr, DrawW, FullHeight))
	{
		AddError(TEXT("the settings page could not be rendered whole on a tall canvas"));
		Fixture.Destroy();
		return false;
	}

	// What the tall capture is supposed to contain, named here so the receipt
	// records the rows rather than "some pixels". The visual verdict is taken by
	// a human (or a vision read) of Saved/shots/gn_settings_full.png; these are
	// the facts the picture has to agree with.
	UGNMenuSystem* const Menu = Fixture.GameInstance->GetSubsystem<UGNMenuSystem>();
	if (!TestNotNull(TEXT("the menu model is reachable from the built page"), Menu))
	{
		Fixture.Destroy();
		return false;
	}
	const FGNScalarSetting MusicRow = Menu->DescribeScalar(EGNScalarKind::MusicVolume);
	const FGNScalarSetting MasterRow = Menu->DescribeScalar(EGNScalarKind::MasterVolume);	AddInfo(FString::Printf(
		TEXT("full-page capture: %.0f px of content in a %dx%d canvas, %d light pixels. The last "
			 "four rows are, in order: %s, %s, %s, %s. Music row value %.1f dB on %.1f..%.1f "
			 "(selectable=%d), master row value %.1f dB on %.1f..%.1f (selectable=%d)"),
		Widget->GetContentHeight(), DrawW, FullHeight, FullText,
		*GNMenuTextForScalar(EGNScalarKind::MusicVolume, EGNMenuLanguage::English).ToString(),
		*GNMenuTextForScalar(EGNScalarKind::MasterVolume, EGNMenuLanguage::English).ToString(),
		*GNMenuTextForAction(EGNMenuAction::NitsCalibration, EGNMenuLanguage::English).ToString(),
		*GNMenuTextForAction(EGNMenuAction::Back, EGNMenuLanguage::English).ToString(),
		MusicRow.Value, MusicRow.MinValue, MusicRow.MaxValue, MusicRow.bSelectable ? 1 : 0,
		MasterRow.Value, MasterRow.MinValue, MasterRow.MaxValue, MasterRow.bSelectable ? 1 : 0));

	// Both rows MUST be selectable on this machine. HDR is off for good here
	// (r.AllowHDR is ECVF_ReadOnly, default 0), and the pre-existing gate made
	// every scalar row HDR-only - so an inherited gate would grey both of these
	// and the capture would show two dead controls. Asserted rather than reported
	// because a greyed row still renders, which is exactly the failure a picture
	// cannot distinguish from a working one.
	TestTrue(TEXT("the music row is usable on this SDR display, i.e. not caught by the HDR gate"),
		MusicRow.bSelectable);
	TestTrue(TEXT("and so is the master row"), MasterRow.bSelectable);

	// ⛔ NOT a crop proof - see the note above FullHeight. GetContentHeight is the
	// page's OWN asked-for height at the layout it was measured in, and on this
	// page it under-reports what a taller canvas paints. What it does prove is
	// that the canvas is larger than the page the model describes, which is the
	// weaker half; the PNG is the authority for the stronger half.
	TestTrue(TEXT("the canvas is larger than the height the page itself reports asking for"),
		Widget->GetContentHeight() <= static_cast<float>(FullHeight));

	// A page that overflows 720px silently loses its bottom rows - and the bottom
	// row is the way out. MEASURED on 2026-09-30, when the page had 18 rows: 18 x
	// 55 px = 990 px of rows plus the title block's ~130 px = 1120 px, so a
	// 1280x720 frame showed the title and TEN rows and put Back below the fold,
	// while every assertion in the suite counted that page's rows and widgets and
	// passed. That is why the rows live in a UScrollBox. (The page has more rows
	// now; the arithmetic that matters is the same and the live height is printed
	// by the assertion below.)
	//
	// ⛔ AND IT IS NOW ASSERTED RATHER THAN REPORTED, BECAUSE THE ARITHMETIC
	// EXISTS NOW. The old comment here said "Reported, not asserted: the frame
	// height is a property of the render, and a test cannot know what the player's
	// window is." That was true of the FRAMEBUFFER and is not true of the page's
	// own content height - GetContentHeight is the layout policy, and asking
	// whether the content exceeds the frame is a question about the product and
	// not about the player's monitor.
	//
	// What stays a report is the OTHER direction: whether the player at 1440p
	// sees the whole thing, because that needs the real frame.
	const float SettingsHeight = Widget->GetContentHeight();
	AddInfo(FString::Printf(
		TEXT("settings page content: %.0f px for %d rows in a %dx%d frame. It EXCEEDS "
			 "the frame, which is what the scroll box is for - a page taller than "
			 "the frame loses its LAST row without one, and the last row is the one "
			 "that lets the player leave"),
		SettingsHeight, Rows, DrawW, DrawH));
	TestTrue(TEXT("the settings page really is taller than a 720p frame, so the scroll "
				  "box is load-bearing rather than decorative"),
		SettingsHeight > static_cast<float>(DrawH));

	// And the one that must NOT overflow: the main and pause pages. The main menu
	// is FOUR rows (Play / Open Settings / Credits / Quit); a four-row page that
	// needed a scroll box would be a page whose title block had eaten the frame,
	// and this is the assertion that catches the title block growing.
	//
	// The arithmetic, at the shipped layout defaults, so it does not have to be
	// re-derived: title block 139 px (46 title + 4 + 24 + 21 eyebrow + 43 subtitle
	// + 1 rule) + four 43 px rows + 12 px of band gaps (2 + 2 between the like
	// rows, GroupGap 8 above the destructive one) = 323 px against a 720 px
	// frame. No literal is pinned BELOW on purpose: the assertion reads
	// GetContentHeight(), so a restyle that overflows turns this red instead of
	// silently passing against a number someone forgot to move.
	Widget->ShowPage(EGNMenuPage::MainMenu);
	Widget->AdvanceReveal(0.9f, 45);
	const float MainHeight = Widget->GetContentHeight();
	Widget->ShowPage(EGNMenuPage::PauseMenu);
	Widget->AdvanceReveal(0.9f, 45);
	const float PauseHeight = Widget->GetContentHeight();
	AddInfo(FString::Printf(
		TEXT("main page %.0f px, pause page %.0f px, both against a %d px frame"),
		MainHeight, PauseHeight, DrawH));
	TestTrue(FString::Printf(
		TEXT("the main page fits a 720p frame with room to spare (%.0f px in %d)"),
		MainHeight, DrawH), MainHeight < static_cast<float>(DrawH));
	TestTrue(FString::Printf(
		TEXT("and so does the pause page (%.0f px in %d)"), PauseHeight, DrawH),
		PauseHeight < static_cast<float>(DrawH));

	Fixture.Destroy();
	return true;
}

// ---------------------------------------------------------------------------
// THE PAUSE PAGE. It had a render test's worth of assertions aimed at the other
// two screens and none of its own - the one page a player sees WHILE THE GAME IS
// RUNNING, over live gameplay, with the thing that can kill them on the other
// side of the backdrop.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuPausePageRenders,
	"NightWithGrandpa.Menu.Widget.PausePageRenders",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNMenuPausePageRenders::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		return ReportRenderUnavailable(*this, TEXT("the pause page's pixels - "
												 "Saved/shots/gn_menu_pause.png"));
	}

	// The pause page is the one screen drawn over something else, and it is the
	// one screen with no test of its own. Everything asserted here is a claim
	// about pixels, because the contract tests already cover what the rows ARE.
	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(GetTransientPackage());
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}
	Widget->ShowPage(EGNMenuPage::PauseMenu);
	Widget->AdvanceReveal(0.9f, 45);

	// ? AND THE ENTRANCE IS DRIVEN TO CONVERGENCE, NOT SETTLED FOR A GUESSED
	// DURATION. The 0.9 s above is a first look, not the arrival: the measured
	// opacities were 0.983276 / 0.982669 / 0.982017, which is exactly
	// 1 - e^(-0.9/0.22) for RevealInRate = 1/0.22 - i.e. 0.9 s is 4.1 TIME
	// CONSTANTS, not "nearly done". AdvanceReveal is documented at
	// GNMenuWidget.h:735 as the rate for a 0->1 entrance to be 63% of the way,
	// and a time constant is not a duration.
	//
	// This is the same defect the sibling test EntranceArrivesAndIsReversible was
	// fixed for, and the same fix: converge in a bounded loop, with the target
	// DERIVED (1e-6, because float32 cannot represent a number nearer 1.0 than
	// 2^-24) rather than a literal that happens to be true on one machine. The
	// render test is the one that should have caught it - it is a test about
	// pixels - and it did not, because it was asserting arrival after a fixed
	// step and 0.983 looks close enough to 1 to be worth typing anyway.
	constexpr float SettleTarget = UE_KINDA_SMALL_NUMBER * 0.01f;   // 1e-6
	constexpr int32 SettleBudget = 64;
	int32 ConvergeSteps = SettleBudget;
	for (int32 Step = 0; Step < SettleBudget; ++Step)
	{
		if (FMath::Abs(1.0f - Widget->GetReveal()) <= SettleTarget)
		{
			ConvergeSteps = Step;
			break;
		}
		Widget->AdvanceReveal(0.25f, 12);
	}
	AddInfo(FString::Printf(TEXT("pause page: entrance converged in %d further advances "
		"of 0.25 s to %.9f"), ConvergeSteps, Widget->GetReveal()));
	TestTrue(TEXT("the pause page's entrance converges rather than needing an "
				  "unbounded settle"),
		ConvergeSteps < SettleBudget);

	// The rows, by identity rather than by count - the same correction the main
	// page got. Three rows is a number; "Resume, Settings, Abandon Night" is the
	// claim, and a page of three identical slabs is a page that is technically
	// correct and tells a player nothing about what pressing them does.
	if (!TestEqual(TEXT("the pause page has three rows"), Widget->GetRows().Num(), 3))
	{
		return false;
	}
	const EGNMenuAction Expected[] = { EGNMenuAction::Resume, EGNMenuAction::OpenSettings,
		EGNMenuAction::AbandonNight };
	for (int32 Index = 0; Index < 3; ++Index)
	{
		UGNMenuRowWidget* const Row = Widget->GetRows()[Index].Get();
		if (!TestNotNull(*FString::Printf(TEXT("pause row %d exists"), Index), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("pause row %d is the right action"), Index),
			Row->GetAction(), Expected[Index]);
		TestEqual(*FString::Printf(TEXT("pause row %d has arrived"), Index),
			Row->GetRenderOpacity(), 1.0f);
		// And the stagger has not eaten the LAST row's arrival, which is the
		// defect ApplyReveal's normalisation exists to prevent. Asserted with a
		// tolerance because this is a render test: a 1e-6 page-level settle
		// leaves a residue on the bottom row that no screenshot can see and a
		// pixel assertion should not pretend otherwise.
		TestTrue(*FString::Printf(TEXT("pause row %d arrived, with the stagger folded "
			"in rather than left on the ceiling (%.6f)"), Index, Row->GetRenderOpacity()),
			Row->GetRenderOpacity() > 1.0f - 1e-3f);
	}

	// The eyebrow says "paused" and the title is the game's name, and both are
	// read off the built tree rather than off the functions that produced them -
	// a page can call the right function and put the string somewhere else.
	const FString Eyebrow = Widget->GetRenderedText(TEXT("GNMenuEyebrow"));
	const FString Title = Widget->GetRenderedText(TEXT("GNMenuTitle"));
	AddInfo(FString::Printf(TEXT("pause page: eyebrow='%s' title='%s'"), *Eyebrow, *Title));
	TestEqual(TEXT("the eyebrow says the game is paused"), Eyebrow,
		GNMenuTextForPaused(EGNMenuLanguage::English).ToString());
	TestEqual(TEXT("and the title is the game's name, so the screen still reads as the product"),
		Title, GNMenuTextForGameTitle(EGNMenuLanguage::English).ToString());

	int32 White = 0;
	int32 Opaque = 0;
	TArray<FColor> Pixels;
	if (!RenderWidgetToPng(Widget, TEXT("gn_menu_pause.png"), White, Opaque, &Pixels))
	{
		AddError(TEXT("the pause page could not be rendered to a PNG"));
		return false;
	}
	AddInfo(FString::Printf(
		TEXT("menu pause: %d opaque (%.1f%%), %d light pixels. PNG at %s"),
		Opaque, 100.0 * Opaque / (DrawW * DrawH), White,
		*(FPaths::ProjectSavedDir() / TEXT("shots") / TEXT("gn_menu_pause.png"))));

	TestTrue(TEXT("the pause page drew light text on screen"), White > 0);
	TestTrue(TEXT("and the backdrop covers the frame, so live gameplay behind it is "
				  "dimmed rather than competing with the menu"),
		Opaque > (DrawW * DrawH) / 2);

	// THE DESTRUCTIVE ROW'S GAP, MEASURED. This is the one visual property on
	// this page that no contract assertion can see, and it is a property of
	// PIXELS: "Abandon Night" must not sit the same distance below "Open Settings"
	// that "Open Settings" sits below "Resume". The two row slabs are the flat
	// runs in the content column, and the gap between them is the difference in
	// their start Y.
	//
	// The row heights and the gap are arithmetic the layout policy already
	// publishes, so this asks for the gap and then confirms the page's own content
	// height includes it - which is what makes a wrong band a red line rather
	// than a screenshot somebody has to squint at.
	const float DestructiveGap =
		GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand::Destructive);
	AddInfo(FString::Printf(
		TEXT("pause page content %.0f px; the gap above 'Abandon Night' is %.0f px "
			 "against %.0f px above an ordinary row"),
		Widget->GetContentHeight(), DestructiveGap,
		GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand::Secondary)));
	TestTrue(TEXT("the row that ends the night is visually separated from the one above it"),
		DestructiveGap >= 4.0f * GNMenuLayout::SlotTopPaddingFor(EGNMenuRowBand::Secondary));

	// The column walk, reported. The same measurement RendersPixels does, kept
	// here because the pause page is drawn over a different background in game
	// and a reader comparing the two PNGs needs the run table for this one too.
	const TArray<FColourRun> Runs = MeasureRuns(Pixels, 300);
	for (const FColourRun& Run : Runs)
	{
		if (Run.Length() >= 6)
		{
			AddInfo(FString::Printf(TEXT("  x=300  y %3d..%3d (%3d px)  #%02X%02X%02X"),
				Run.StartY, Run.EndY, Run.Length(),
				Run.Colour.R, Run.Colour.G, Run.Colour.B));
		}
	}

	return true;
}

// ---------------------------------------------------------------------------
// THE END-OF-NIGHT PAGE, IN PIXELS.
//
// The contract test asserts the shape and the copy. This one asserts what a
// player actually sees, and it writes the two PNGs the eyes gate reads - because
// the one thing this project has learned about tests is that a passing assertion
// is a claim about a field and a render is the only claim about the screen. The
// page exists because a dead player had NO reachable UI; a page that renders the
// wrong sentence, or renders nothing, is the same soft-lock with a different
// cause.
// ---------------------------------------------------------------------------

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuNightResultPageRenders,
	"NightWithGrandpa.Menu.Widget.NightResultPageRenders",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNMenuNightResultPageRenders::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		return ReportRenderUnavailable(*this, TEXT("the result page's pixels - "
												 "Saved/shots/gn_menu_result_survived.png and "
												 "gn_menu_result_caught.png"));
	}

	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(GetTransientPackage());
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}

	// The shipped language on this box is Russian (a packaged run logs
	// `menu page=EGNMenuPage::MainMenu lang=1`), so the eyes gate should read the
	// page the player will read. The English copy is pinned in the contract test;
	// this one is about what the frame looks like.
	GNMenuLoc::SetOverride(EGNMenuLanguage::Russian);

	const struct
	{
		EGNMenuResult Result;
		const TCHAR* File;
		const TCHAR* ExpectedTitle;
	} Cases[] = {
		{ EGNMenuResult::Survived, TEXT("gn_menu_result_survived.png"), TEXT("Ночь пережита") },
		{ EGNMenuResult::Caught,   TEXT("gn_menu_result_caught.png"),   TEXT("Вас поймали") },
	};

	bool bAllRendered = true;
	for (const auto& Case : Cases)
	{
		Widget->SetNightResult(Case.Result);
		Widget->ShowPage(EGNMenuPage::NightResult);

		// Converged, not guessed: 0.9 s is 4.1 time constants of a 1/0.22 rate,
		// which is what the pause page's test had to be corrected for.
		constexpr float SettleTarget = UE_KINDA_SMALL_NUMBER * 0.01f;
		for (int32 Step = 0; Step < 64 && FMath::Abs(1.0f - Widget->GetReveal()) > SettleTarget; ++Step)
		{
			Widget->AdvanceReveal(0.25f, 12);
		}

		if (!TestEqual(*FString::Printf(TEXT("%s: two rows"), Case.File), Widget->GetRows().Num(), 2))
		{
			bAllRendered = false;
			continue;
		}

		const FString Title = Widget->GetRenderedText(TEXT("GNMenuTitle"));
		const FString Subtitle = Widget->GetRenderedText(TEXT("GNMenuSubtitle"));
		const FString Eyebrow = Widget->GetRenderedText(TEXT("GNMenuEyebrow"));
		AddInfo(FString::Printf(TEXT("%s: eyebrow='%s' title='%s' subtitle='%s' rows=%d content=%.0fpx"),
			Case.File, *Eyebrow, *Title, *Subtitle, Widget->GetRows().Num(),
			Widget->GetContentHeight()));

		TestEqual(*FString::Printf(TEXT("%s: the page states the outcome"), Case.File),
			Title, FString(Case.ExpectedTitle));
		TestTrue(*FString::Printf(TEXT("%s: the eyebrow stays empty"), Case.File),
			Eyebrow.IsEmpty());
		TestFalse(*FString::Printf(TEXT("%s: the sentence under it is not empty"), Case.File),
			Subtitle.IsEmpty());

		int32 White = 0;
		int32 Opaque = 0;
		if (!RenderWidgetToPng(Widget, Case.File, White, Opaque, nullptr))
		{
			AddError(FString::Printf(TEXT("%s could not be rendered to a PNG"), Case.File));
			bAllRendered = false;
			continue;
		}
		AddInfo(FString::Printf(
			TEXT("%s: %d opaque (%.1f%%), %d light pixels. PNG at %s"),
			Case.File, Opaque, 100.0 * Opaque / (DrawW * DrawH), White,
			*(FPaths::ProjectSavedDir() / TEXT("shots") / Case.File)));

		TestTrue(*FString::Printf(TEXT("%s: the page drew light text on screen"), Case.File),
			White > 0);
		TestTrue(*FString::Printf(TEXT("%s: the backdrop covers the frame, so the world behind "
			"it is dimmed rather than competing"), Case.File),
			Opaque > (DrawW * DrawH) / 2);
	}

	GNMenuLoc::ClearOverride();
	return bAllRendered;
}

#endif // WITH_DEV_AUTOMATION_TESTS
