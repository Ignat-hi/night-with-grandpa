// Night with Grandpa - render the two screens to PNG, because a green test is
// not a screenshot.
//
// WHY THIS FILE EXISTS, IN ONE PARAGRAPH
// =====================================
// Wave 27 gave the menu a WidgetTree and wave 28 gave the calibration screen
// one, and both were verified by counting widgets: 63 green assertions that
// WidgetTree objects exist. None of them can tell a player whether a single
// pixel arrives. That distinction is not academic in this project - the menu was
// a healthy state machine over a blank panel, and the calibration screen was a
// finished maths library whose four events fired into nothing, and BOTH were
// "verified" by green numbers at the time. So the same green-number mistake is
// available again here, and the only way to refuse it is to actually look.
//
// HOW IT WORKS, AND WHY IT NEEDS ITS OWN RUN
// ==========================================
// FWidgetRenderer::DrawWidget (Slate/WidgetRenderer.h:51 - NOT the
// Slate/SlateWidgetRenderer.h path, which does not exist on this install) draws
// a real Slate widget into a UTextureRenderTarget2D. ReadPixels pulls the pixels
// back and FImageUtils::CompressImageArray writes a PNG to disk.
//
// That needs a live RHI. The project's 63-test suite runs with -nullrhi, where
// there is no renderer at all, so this test checks GDynamicRHI and reports
// SKIPPED rather than passing falsely. The PNGs are produced by a second run
// with RHI up, and the paths are printed either way so it is always obvious
// which of the two happened.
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

#include "Engine/TextureRenderTarget2D.h"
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

	/** Draw a widget and write a PNG. Returns false if RHI is absent, which the
	 *  caller reports as a skip rather than a pass.
	 *
	 *  Templated on the widget type because EnsureTree is declared on
	 *  UGNMenuWidget and UGNNitCalibrationWidget, NOT on UUserWidget - the two
	 *  classes each own their own self-heal, and a UUserWidget* cannot reach
	 *  either. Taking a base pointer here is a compile error, not a silent
	 *  no-op, which is the better of the two failures. */
	template <typename WidgetType>
	bool RenderWidgetToPng(WidgetType* Widget, const TCHAR* FileName,
						   int32& OutWhitePixels, int32& OutOpaquePixels)
	{
		OutWhitePixels = 0;
		OutOpaquePixels = 0;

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

		FWidgetRenderer Renderer(/*bUseGammaCorrection*/ true,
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
			// "White" is deliberately loose: 235 on all three channels catches the
			// patch under any gamma and rejects the backdrop (0-3) and the text
			// (which is 0.88 * nothing brighter than the background it sits on).
			if (C.R > 235 && C.G > 235 && C.B > 235)
			{
				++OutWhitePixels;
			}
		}

		// TArray<uint8>, not TArray64: FImageUtils::CompressImageArray takes the
		// 32-bit allocator and a TArray64 argument is C2664, not a truncation.
		TArray<uint8> Compressed;
		FImageUtils::CompressImageArray(DrawW, DrawH, Pixels, Compressed);
		const FString Path = FPaths::ProjectSavedDir() / TEXT("shots") / FileName;
		return FFileHelper::SaveArrayToFile(Compressed, *Path);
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
	const bool bWrote = RenderWidgetToPng(Widget, TEXT("gn_menu_main.png"), White, Opaque);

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
	const bool bWrote = RenderWidgetToPng(Widget, TEXT("gn_calib_screen.png"), White, Opaque);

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

#endif // WITH_DEV_AUTOMATION_TESTS
