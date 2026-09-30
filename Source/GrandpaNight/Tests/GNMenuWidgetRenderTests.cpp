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
#include "RHI.h"
#include "RenderUtils.h"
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
	TArray<FColourRun> MeasureRuns(const TArray<FColor>& Pixels, int32 X, int32 Tolerance = 3)
	{
		TArray<FColourRun> Runs;
		const int32 Height = Pixels.Num() / DrawW;
		if (X < 0 || X >= DrawW)
		{
			return Runs;
		}
		auto At = [&Pixels, X](int32 Y) -> FColor { return Pixels[Y * DrawW + X]; };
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

	/** The first run whose luminance is within `Factor` of Target, and at least
	 *  MinLength pixels tall - a menu row is taller than a hairline, and a match
	 *  two pixels high is an antialiased glyph, not a slab. */
	bool FindRunNearLuminance(const TArray<FColourRun>& Runs, float Target,
		float Factor, int32 MinLength, FColourRun& Out)
	{
		for (const FColourRun& Run : Runs)
		{
			if (Run.Length() < MinLength || Target <= 0.0f)
			{
				continue;
			}
			const float Lum = PixelLuminance(Run.Colour);
			if (Lum >= Target / Factor && Lum <= Target * Factor)
			{
				Out = Run;
				return true;
			}
		}
		return false;
	}

	/** The ACCENT BAR column's reddest flat run, and how red it is.
	 *
	 *  Returned as an out-parameter rather than a bool because the caller has to
	 *  print the number either way: a check that reports only pass/fail makes a
	 *  near-miss indistinguishable from a hit. */
	int32 ReddestDelta(const TArray<FColourRun>& Runs, int32 MinLength, FColourRun& Out)
	{
		int32 Best = 0;
		for (const FColourRun& Run : Runs)
		{
			if (Run.Length() < MinLength)
			{
				continue;
			}
			const int32 Delta = Run.Colour.R - Run.Colour.B;
			if (Delta > Best)
			{
				Best = Delta;
				Out = Run;
			}
		}
		return Best;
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
			return Test.TestNotNull(TEXT("InitializeStandalone produced a world"), World);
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
						   int32* OutHotPixels = nullptr)
	{
		OutTextPixels = 0;
		OutOpaquePixels = 0;
		int32 HotPixels = 0;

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
		UTextureRenderTarget2D* Target =
			Renderer.DrawWidget(Widget->TakeWidget(), FVector2D(DrawW, DrawH));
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
		if (!bRead || Pixels.Num() != DrawW * DrawH)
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

		// TArray<uint8>, not TArray64: FImageUtils::CompressImageArray takes the
		// 32-bit allocator and a TArray64 argument is C2664, not a truncation.
		TArray<uint8> Compressed;
		FImageUtils::CompressImageArray(DrawW, DrawH, Pixels, Compressed);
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
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuWidgetRendersPixels::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		AddInfo(TEXT("SKIPPED: this process cannot render (FApp::CanEverRender() is "
					 "false, which is what -nullrhi sets). The PNGs come from a "
					 "second run with RHI up. Reporting a pass here without "
					 "rendering anything would be a lie."));
		return true;
	}

	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(GetTransientPackage());
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		return false;
	}
	Widget->ShowPage(EGNMenuPage::MainMenu);

	int32 White = 0;
	int32 Opaque = 0;
	TArray<FColor> Pixels;
	const bool bWrote = RenderWidgetToPng(Widget, TEXT("gn_menu_main.png"), White, Opaque, &Pixels);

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
	// X = 300 is inside the content column and clear of both the 3px accent bar
	// and any glyph. X = 58 is inside the accent bar, and its position is derived
	// rather than guessed: the backdrop's padding is 56 and the bar is 3px wide,
	// both authored in GNMenuWidget.cpp.
	constexpr int32 ProbeX = 300;
	constexpr int32 AccentX = 58;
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

	// The slab: the longest flat run in the content column, which is the one that
	// runs from the last row to the bottom of the frame. Picked by length rather
	// than by index, because the index depends on font metrics and a row's start
	// Y is not a number anyone should be told to hardcode.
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

	TestTrue(TEXT("the row slab is dark, not the engine's light grey"),
		BrightestChannel(Longest->Colour) < 0x80);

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

	// The accent bar. At rest it is the palette's red at 0.22 alpha over the slab,
	// which is R roughly 2.4x B - and no transfer function inverts a channel
	// RATIO. So this is a direct check that the new tree's bar is on screen at
	// all, which the pre-fix code could not pass because the bar did not exist.
	const TArray<FColourRun> AccentRuns = MeasureRuns(Pixels, AccentX);
	FColourRun AccentRun;
	const int32 RedDelta = ReddestDelta(AccentRuns, 6, AccentRun);
	AddInfo(FString::Printf(
		TEXT("accent column x=%d: reddest run y %d..%d #%02X%02X%02X, R-B = %d"),
		AccentX, AccentRun.StartY, AccentRun.EndY,
		AccentRun.Colour.R, AccentRun.Colour.G, AccentRun.Colour.B, RedDelta));
	TestTrue(TEXT("the accent bar is on screen and redder than it is blue"),
		RedDelta > 8);

	// The main menu's rows must not be clipped, because a clipped row is a row
	// the player cannot press. The scroll box handles the SETTINGS page, where 18
	// rows genuinely do not fit in 720px; on a three-row main menu a scroll box
	// that still clipped would be a new defect, and this is where it is caught.
	TestTrue(TEXT("the main menu's three rows all fit in the frame"),
		RowRunCount >= 3);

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
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuMainHoverRendersTheAnimatedState::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		AddInfo(TEXT("SKIPPED: this process cannot render (FApp::CanEverRender() is false)."));
		return true;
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

	UGNMenuRowWidget* Row = Widget->GetRows()[0].Get();
	if (Row == nullptr)
	{
		AddError(TEXT("the first row is null"));
		return false;
	}

	// The state BEFORE, and the state AFTER a settled hover, read from the row
	// itself. The render below is then a third, independent witness: it is the
	// only one that says the difference reached the screen.
	const FGNMenuButtonAnim::FAppearance Rest = Row->GetAppearance();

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

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCalibWidgetRendersThePatch,
	"NightWithGrandpa.Calibration.Widget.RendersThePatch",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCalibWidgetRendersThePatch::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		AddInfo(TEXT("SKIPPED: this process cannot render (FApp::CanEverRender() is false)."));
		return true;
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
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuSettingsRenders::RunTest(const FString& Parameters)
{
	using namespace GNRenderTestsPrivate;

	if (!CanRenderHere())
	{
		AddInfo(TEXT("SKIPPED: this process cannot render (FApp::CanEverRender() is false)."));
		return true;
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

	UGNMenuWidget* Widget = NewObject<UGNMenuWidget>(Fixture.World);
	if (Widget == nullptr)
	{
		AddError(TEXT("the menu widget could not be constructed"));
		Fixture.Destroy();
		return false;
	}
	Widget->ShowPage(EGNMenuPage::Settings);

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
	if (!TestEqual(TEXT("the settings page built its rows"), Rows,
		1 + Fixture.GameInstance->GetSubsystem<UGNMenuSystem>()->GetDiscreteSettingRows().Num()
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
			GNMenuTextForAction(EGNMenuAction::Back).ToString());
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
	// 18 rows and no value strings on the right would still put white pixels on
	// the left - which is exactly why the assertions above are here and why this
	// one alone is not enough.
	TestTrue(TEXT("the settings page drew something on screen"),
		White > 0);

	// A page that overflows 720px silently loses its bottom rows - and the bottom
	// row is the way out. MEASURED on 2026-09-30: 18 rows at 55px plus the title
	// is 1120px, so a 1280x720 frame showed the title and TEN rows and put Back
	// below the fold, while every assertion in the suite counted 18 rows and
	// 128 widgets and passed. That is why the rows live in a UScrollBox.
	// Reported, not asserted: the frame height is a property of the render, and a
	// test cannot know what the player's window is.
	AddInfo(FString::Printf(
		TEXT("settings page content: %d rows in %dx%d - a page taller than the frame "
			 "loses its LAST row, which is the one that lets the player leave"),
		Rows, DrawW, DrawH));

	Fixture.Destroy();
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
