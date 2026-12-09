// Night with Grandpa - the loading screen must not be a facade, and must not lie.
//
// WHAT THIS FILE IS FOR
// ===================
// Two separate failures, and only one of them is the usual one.
//
// (1) THE FACADE. The project's established trap is a widget class that compiles,
//     links, and reports a healthy state machine while drawing nothing. The menu
//     was that, and the calibration screen was that, and both were "verified" by
//     green numbers at the time. So the first tests here are against the TREE, and
//     each would still pass if the state model were perfect and the widgets were
//     missing - which is exactly the bug.
//
// (2) THE LIAR. A loading screen has a second, worse failure mode that no tree
//     test can see: a bar that reaches 100% and then sits there while the level
//     streams in. It is worse than no bar, because it tells the player the wait is
//     over. So the tests that matter most here are about what the screen REFUSES
//     to claim:
//
//       ...MakesNoNumberWithoutASource - with no handle the status line carries no
//           digit at all, the 22px percentage readout is EMPTY, and the bar track
//           is empty. This is the assertion that fails the moment someone adds a
//           creeping timer.
//       ...RefusesToClaimCompletion     - EGNLoadingProgressState::Complete is not
//           settable without a real handle, so 1.0 cannot be asserted from nothing.
//       ...ProgressIsMonotonicPerLoad   - within one load the displayed value only
//           rises, even when the engine's number goes backwards.
//
// NO VACUOUS ASSERTIONS
// ====================
// A previous lane found an assertion wrapped in an `if` that had stopped running
// while the test stayed green, so nothing here hides a check behind a condition
// that might not hold. Where a widget could be null, the null-ness is asserted
// FIRST and the function returns false - a hard failure, not a skipped one - and
// then every remaining assertion runs unconditionally.
//
// THE RENDER TEST MEASURES CONTRAST, IT DOES NOT PREDICT IT
// ==========================================================
// The brief asks for a measured contrast figure, and this project's own
// measurement-trap note (Research/CAPTURE_EXPOSURE_ARTIFACT.md) is that an
// authored FLinearColor and the bytes that reach an 8-bit read are not the same
// quantity - Slate applies a transfer function on the way out. So the WCAG ratio
// here is computed from the PIXELS THAT WERE RENDERED, clustered by luminance,
// with each cluster scored at its PEAK: antialiasing only ever pulls a pixel
// toward its background, so a text cluster's brightest member is its true colour
// and its mean is not. Every cluster is printed, and the numbers in the report
// come from this test's own log lines rather than from the palette in the .cpp.

#include "Misc/AutomationTest.h"

#include "GNLoadingScreen.h"

// The menu lane's public table. THE DEPENDENCY: EGNMenuLanguage is forward
// declared in GNLoadingScreen.h and defined in GNMenuWidget.h, and GNMenuLoc's
// override is how a test says which language it wants. Both are the menu lane's
// symbols - GNMenuWidget.h:114 and :743-752 - and this test includes the header
// (rather than relying on a forward declaration) because it NEEDS the
// enumerators EGNMenuLanguage::Russian and ::English, which a forward
// declaration cannot provide. That asymmetry with the production header is
// deliberate and correct: the header must not drag the menu in, the test may.

#include "Blueprint/WidgetTree.h"         // UWidgetTree::FindWidget, the rain negative control's streak lookup
#include "Engine/AssetManager.h"          // UAssetManager::GetStreamableManager, the dwell test's completed load
#include "Engine/TextureRenderTarget2D.h"
#include "HAL/FileManager.h"
#include "ImageUtils.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "RHITypes.h"        // complete FReadSurfaceDataFlags for ReadPixels at :498
#include "TextureResource.h" // complete FTextureRenderTargetResource (Engine/Public/TextureResource.h:375)
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage())
#include "Slate/WidgetRenderer.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNMenuWidget.h"   // EGNMenuLanguage, GNMenuLoc - the menu lane's table

namespace GNLoadingScreenTestsPrivate
{
	/**
	 * The layout constants, READ FROM THE PRODUCTION HEADER rather than restated.
	 *
	 * They are in an anonymous namespace in GNLoadingScreen.cpp, so they are not
	 * reachable from here - and that is correct: a test should not be able to
	 * change the layout, only to check it. So GNLoadingMinimumViewportWidth() is
	 * called instead of re-adding the insets, and the numbers reported in the log
	 * below come from the production functions. ⛔ A test that restated the
	 * constants would be a second copy to drift, which is the exact failure
	 * GNMenuWidget.h:38-45 exists to prevent - applied here to layout rather than
	 * to labels.
	 */

	/** A widget built the way a test, a commandlet or an editor utility builds
	 *  one: NewObject, with NO Initialize() behind it. UUserWidget::Initialize is
	 *  protected and only CreateWidget calls it, so this is a real construction
	 *  path and not a shortcut - it is the path the self-heal exists for. */
	/**
	 * Build a screen and assert it exists. Returns null on failure so the caller
	 * can return false rather than carry on and assert about nothing.
	 *
	 * Every test here goes through this, and the helper ASSERTS rather than
	 * returning quietly - the file's rule, which came from finding an assertion
	 * wrapped in an `if` that had stopped running while the test stayed green.
	 * A helper that returns null and lets the caller decide would put that
	 * decision in every test, and one test would get it wrong.
	 */
	UGNLoadingScreen* MakeCheckedScreen(FAutomationTestBase& Test)
	{
		UGNLoadingScreen* const Screen =
			NewObject<UGNLoadingScreen>(GetTransientPackage());
		if (!Test.TestNotNull(TEXT("the loading screen is constructed"), Screen))
		{
			return nullptr;
		}
		return Screen;
	}

	/** The language override is GLOBAL state in the menu lane
	 *  (GNMenuWidget.cpp:451-460), so a test that sets it must clear it or it
	 *  changes the answer for every test that runs after it. Setting and clearing
	 *  in the same test is the only safe pattern, and this is why the bilingual
	 *  test below is careful about ordering. */
	struct FScopedLanguageOverride
	{
		explicit FScopedLanguageOverride(EGNMenuLanguage InLanguage)
		{
			GNMenuLoc::SetOverride(InLanguage);
		}
		~FScopedLanguageOverride()
		{
			GNMenuLoc::ClearOverride();
		}
	};

	/** How many viewports the layout has to survive.
	 *
	 *  Not decoration. The loading screen's first failure mode was resolution
	 *  dependence - the centred version's height depended on content - and the
	 *  second was the pool landing behind the type at an aspect ratio nobody
	 *  tested. Both are properties of a NUMBER of viewports, so both are checked
	 *  over a set rather than one. The set is the project's actual delivery
	 *  targets plus the two shapes that historically break layouts: the tallest
	 *  common laptop ratio (16:10) and the shortest windowed mode (4:3). */
	struct FViewportCase
	{
		float Width;
		float Height;
		const TCHAR* Label;
	};

	const FViewportCase LayoutViewports[] =
	{
		{ 1280.0f,  720.0f, TEXT("1280x720 16:9 minimum target") },
		{ 1600.0f,  900.0f, TEXT("1600x900 16:9 common laptop") },
		{ 1920.0f, 1080.0f, TEXT("1920x1080 16:9 the primary target") },
		{ 2560.0f, 1440.0f, TEXT("2560x1440 16:9 QHD") },
		{ 3440.0f, 1440.0f, TEXT("3440x1440 21:9 ultrawide") },
		{ 1920.0f, 1200.0f, TEXT("1920x1200 16:10 tall laptop") },
		{ 1600.0f, 1200.0f, TEXT("1600x1200 4:3 windowed - the hardest shape") },
	};

	/**
	 * The lockup's DECLARED height, as the production function reports it.
	 *
	 * ⛔ THIS IS A HAND-SUMMED NUMBER ON THE OTHER SIDE, and that is the whole
	 * reason it is pinned here. GNLoadingPrivate::ColumnHeight is written out by
	 * hand as the sum of the lockup's row heights PLUS SLACK, and it is
	 * simultaneously the slot's clip size (CanvasPanelSlot::SetSize writes
	 * Offsets.Right/Bottom, and Offsets.Bottom is a height, not a bottom
	 * coordinate - verified in CanvasPanelSlot.cpp). So if a row grows and the
	 * sum does not, the CONTENT is clipped and nothing anywhere reports it: the
	 * tree still counts six widgets, the contrast test still measures the rows
	 * that fit, and the percentage row - the LAST one, and therefore the first to
	 * disappear - would be silently gone.
	 *
	 * ⛔ AND A CLIPPED BOTTOM ROW IS A FALSE GREEN, not a visible defect. The
	 * player sees a lockup that looks complete: an overline, a hero, a status line,
	 * a rule, a bar. Everything that is left is real. What is missing is the one
	 * element whose absence makes the screen lie rather than look unfinished, and
	 * nothing in the field-assertion vocabulary has a word for "the number is not
	 * being drawn".
	 *
	 * So the number is asserted against the row composition. The composition is
	 * READ from the product (GNLoadingLockupRows), and what is kept here is the
	 * EXPECTED table - the design values the product's rows must match. Those two
	 * sides are supposed to DISAGREE when one of them is wrong; a test that read
	 * only the product would agree with itself forever, which is the hole RV21-3
	 * recorded and this closes.
	 *
	 * ? 220, NOT 174, AND THAT IS THE POINT OF IT. This was 174 - exactly the row
	 * sum - while the comment on the row table below calls that sum "a deliberate
	 * over-estimate". An over-estimate declared as the clip size with nothing added
	 * is not a safety margin; it is a bet that the part of the font's line box
	 * nobody can compute happens to be zero. The headroom assertion below is the
	 * one that would have caught that, and it was failing on 174 vs 174.
	 *
	 * 220 = 174 + 46, and 46/174 = 26.4%. The old comment here claimed "20%
	 * headroom" while the numbers were equal; that sentence was a claim about a
	 * number that was not there, and now it is. The product constant grew from
	 * 210 to 220 after the 2026-12-06 review measured the rendered content at
	 * ~217px in the same PNG (GNLoadingScreen.cpp:229-245), so the test restates
	 * the number the slot actually clips at, not the older one.
	 */
	constexpr float ExpectedLockupHeight = 220.0f;

	/** WHAT THE PRODUCT'S ROWS MUST BE - the EXPECTED side, by design.
	 *
	 *  Kind in composition order, the row's own height and the gap under it. The
	 *  heights are the font sizes / fixed boxes GNLoadingScreen.cpp authors
	 *  (13 / 46 / 15 / 1 / 3 / 30), so they deliberately over-state the rendered
	 *  cap height slightly - the sum is an over-estimate and ExpectedLockupHeight
	 *  is that over-estimate plus slack. The headroom assertion checks the slack
	 *  is really there, which is the only thing standing between an over-estimate
	 *  and a clipped percentage row.
	 *
	 *  ⛔ RV21-3 IS CLOSED HERE, and the shape of the fix is the point. Before
	 *  this, this table was the ONLY copy of the composition: raising a font size
	 *  or a row gap in GNLoadingScreen.cpp grew the block's real content while
	 *  the left side of every height assertion stayed put, because only the
	 *  declared height was read live. The rows are now read from the product
	 *  (GNLoadingLockupRows), so this table is compared against production row by
	 *  row, and a row resized, added, removed or reordered reddens the layout
	 *  test by name.
	 *
	 *  Keeping a restatement HERE is still right: it is the expected half of a
	 *  two-sided check. A test that read only the product could say "the product
	 *  agrees with itself" and nothing more; it could never say "this row is the
	 *  wrong height".
	 */
	struct FExpectedRow
	{
		EGNLoadingLockupRowKind Kind;
		const TCHAR* Label;
		float Height;
		float GapBelow;
	};
	constexpr FExpectedRow ExpectedLockupRows[] =
	{
		{ EGNLoadingLockupRowKind::Overline, TEXT("overline"), 13.0f, 10.0f },
		{ EGNLoadingLockupRowKind::Area,     TEXT("area"),     46.0f,  6.0f },
		{ EGNLoadingLockupRowKind::Status,   TEXT("status"),   15.0f, 26.0f },
		{ EGNLoadingLockupRowKind::Divider,  TEXT("divider"),   1.0f, 14.0f },
		{ EGNLoadingLockupRowKind::Bar,      TEXT("bar"),       3.0f, 10.0f },
		{ EGNLoadingLockupRowKind::Percent,  TEXT("percent"),  30.0f,  0.0f },
	};

	/**
	 * Read the product's composed lockup rows, assert them against the table
	 * above, and return the composed height.
	 *
	 * ⛔ THE PRODUCT'S SIDE OF RV21-3. GNLoadingLockupRows() returns the table
	 * BuildTree reads for every row height and gap, with each row's Top composed
	 * in order, so these assertions compare PRODUCTION against this DESIGN
	 * rather than a test-side restatement against the declared height:
	 *
	 *   - a row kind added, removed or reordered fails the count or the per-row
	 *     kind check, and the message names the row;
	 *   - a row HEIGHT or GAP changed in GNLoadingScreen.cpp fails the exact
	 *     comparison for that row - the mutation the old restatement could not
	 *     see;
	 *   - the Top chain is checked against the DESIGN's running sum, so a
	 *     composition that forgot to advance a row cannot agree with itself.
	 *
	 * (The old sum was a constexpr IIFE at namespace scope because free
	 * statements are illegal there - MSVC parsed the `for` as a function header
	 * and reported C2447. It lives in a function now, where the loop belongs.)
	 */
	float AssertComposedLockupRows(FAutomationTestBase& Test)
	{
		const TArray<FGNLoadingLockupRow>& Composed = GNLoadingLockupRows();
		const int32 ExpectedCount =
			static_cast<int32>(UE_ARRAY_COUNT(ExpectedLockupRows));

		Test.TestEqual(FString::Printf(
				TEXT("the product composes the %d lockup rows this test expects"),
				ExpectedCount),
			Composed.Num(), ExpectedCount);

		for (int32 Index = 0; Index < FMath::Min(Composed.Num(), ExpectedCount); ++Index)
		{
			const FGNLoadingLockupRow& Row = Composed[Index];
			const FExpectedRow& Expected = ExpectedLockupRows[Index];

			Test.TestEqual(FString::Printf(
					TEXT("row %d is the %s row"), Index, Expected.Label),
				static_cast<int32>(Row.Kind), static_cast<int32>(Expected.Kind));
			Test.TestEqual(FString::Printf(
					TEXT("row %d (the %s row) is %.0f px tall"),
					Index, Expected.Label, Expected.Height),
				Row.Height, Expected.Height);
			Test.TestEqual(FString::Printf(
					TEXT("the gap under row %d (the %s row) is %.0f px"),
					Index, Expected.Label, Expected.GapBelow),
				Row.GapBelow, Expected.GapBelow);
		}

		// ⛔ THE TOP CHAIN IS CHECKED AGAINST THE DESIGN'S RUNNING SUM, not against
		// the product's own. Comparing the product to itself (Top[i] versus the
		// product's own accumulated heights) is self-consistent by construction
		// and cannot catch a composition that forgot to advance a row; the
		// expected table is the independent side.
		float ExpectedTop = 0.0f;
		for (int32 Index = 0; Index < FMath::Min(Composed.Num(), ExpectedCount); ++Index)
		{
			Test.TestEqual(FString::Printf(
					TEXT("row %d's Top is the design's running sum of the rows "
						 "above it (%.1f px)"),
					Index, ExpectedTop),
				Composed[Index].Top, ExpectedTop);
			ExpectedTop += ExpectedLockupRows[Index].Height
				+ ExpectedLockupRows[Index].GapBelow;
		}

		// The PRODUCT's own content height - what the clipping assertions measure.
		// It is summed from the product's rows, not the expected table, because
		// the question below is what the screen actually draws.
		float ComposedHeight = 0.0f;
		for (const FGNLoadingLockupRow& Row : Composed)
		{
			ComposedHeight += Row.Height + Row.GapBelow;
		}
		return ComposedHeight;
	}

	// --- WCAG 2.1 relative luminance, computed on sRGB values, which is what
	// WCAG is actually defined on. The 8-bit read is sRGB, so no transfer
	// function is applied here - that already happened in the renderer, and
	// applying it twice would be the error this test exists to avoid.
	float ChannelLuminance(uint8 Value)
	{
		const float S = static_cast<float>(Value) / 255.0f;
		return (S <= 0.04045f) ? (S / 12.92f) : FMath::Pow((S + 0.055f) / 1.055f, 2.4f);
	}

	float RelativeLuminance(const FColor& C)
	{
		return (0.2126f * ChannelLuminance(C.R))
			+ (0.7152f * ChannelLuminance(C.G))
			+ (0.0722f * ChannelLuminance(C.B));
	}

	float ContrastRatio(float L1, float L2)
	{
		const float Hi = FMath::Max(L1, L2);
		const float Lo = FMath::Min(L1, L2);
		return (Hi + 0.05f) / (Lo + 0.05f);
	}

	constexpr int32 DrawW = 1280;
	constexpr int32 DrawH = 720;

	/**
	 * Can this process draw at all?
	 *
	 * FApp::CanEverRender() and NOT `GDynamicRHI == nullptr`: under -nullrhi the
	 * engine still creates a Null RHI, so GDynamicRHI is non-null, the guard never
	 * fires, DrawWidget returns null, and the test FAILS on a suite that has never
	 * regressed. That exact false failure is recorded at GNMenuWidgetRenderTests.cpp
	 * -68. Same predicate, same reason.
	 */
	bool CanRenderHere()
	{
		return FApp::CanEverRender() && (GDynamicRHI != nullptr);
	}

	/** ? A RENDER TEST THAT MEASURED NOTHING MUST NOT REPORT SUCCESS.
	 *
	 *  The counterpart to GNRenderTestsPrivate::ReportRenderUnavailable in
	 *  GNMenuWidgetRenderTests.cpp, which explains the mechanism. The short
	 *  version: this test carries EAutomationTestFlags::NonNullRHI, and with
	 *  -nullrhi on the command line the engine does not LIST the test at all
	 *  (AutomationTest.cpp:841-846 and :867-871), so it cannot be counted among
	 *  the passes.
	 *
	 *  This function is the belt to that flag's braces, and it is an ERROR rather
	 *  than an Info. The previous version did AddInfo("SKIPPED: ...") and returned
	 *  true, which produced `Result={Success}` in the log and a place in the
	 *  Success count - the honest sentence was sitting in the log while the COUNT
	 *  said the screen had been verified. It was six of the project's false
	 *  greens, and the shape is the one this project has already paid for twice.
	 */
	bool RenderUnavailable(FAutomationTestBase& Test, const TCHAR* WhatItWouldHaveMeasured)
	{
		Test.AddError(FString::Printf(
			TEXT("NOT VERIFIED, and reported as a FAILURE rather than a pass: this "
				 "process cannot render, so %s measured nothing. FApp::CanEverRender() "
				 "is false, which is what -nullrhi sets. Run it again with RHI up. No "
				 "contrast number is claimed from this run, and none should be read "
				 "out of one. If you are seeing this in a -nullrhi run, the "
				 "NonNullRHI flag should have stopped the engine listing the test - "
				 "so the flag was dropped, or GetValidTestNames could not see that "
				 "this process has no renderer."),
			WhatItWouldHaveMeasured));
		return false;
	}

	/** One significant luminance cluster of the rendered frame. */
	struct FCluster
	{
		float PeakLuminance = 0.0f;
		int32 PeakCount = 0;
		int32 TotalCount = 0;
		/** How many of TotalCount pixels fall OUTSIDE the exempt rect. The pool
		 *  verdict uses this to tell "the pool" from "anything else that
		 *  happens to be faint": a second faint element is a cluster whose
		 *  pixels are all outside, whatever its size. */
		int32 OutsideExemptCount = 0;
		float Contrast = 0.0f;
	};

	/**
	 * Cluster the frame by luminance and score each cluster against the backdrop.
	 *
	 * The backdrop is the MODAL cluster, which is how the ground colour is found
	 * without being told what it is - the surface is by far the most common colour
	 * in a loading screen, so a hard-coded ground colour in the test would be a
	 * second copy of the palette to drift, and the whole point of the palette
	 * living in one place is that there is one place.
	 *
	 * A cluster is significant at >= 0.05% of the frame, which is 460 px at
	 * 1280x720: far above antialiasing scatter, far below the smallest element on
	 * this screen (the 640x8 bar is 5120 px).
	 *
	 * ExemptRect is the ONE region a faint element is allowed to occupy (the
	 * light pool, passed in as GNLoadingPoolRect). It does not remove pixels
	 * from the histogram - every cluster is still scored - it only records, per
	 * cluster, how much of it lies outside, so the caller can make a spatial
	 * claim instead of a size one.
	 */
	void MeasureContrast(const TArray<FColor>& Pixels, TArray<FCluster>& OutClusters,
		float& OutBackdropLum, const FGNLoadingRect& ExemptRect)
	{
		const int32 Total = Pixels.Num();
		constexpr int32 Buckets = 64;

		TArray<int32> Counts;
		TArray<int32> OutsideCounts;
		TArray<float> PeakLum;
		Counts.Init(0, Buckets);
		OutsideCounts.Init(0, Buckets);
		PeakLum.Init(0.0f, Buckets);

		// Pass 1: histogram by luminance, and remember each bucket's peak and how
		// many of its pixels sit outside the exempt rect. The index carries the
		// position: RenderToPng guarantees DrawW*DrawH pixels in row-major order,
		// which is also the order the PNG is written in.
		for (int32 Index = 0; Index < Total; ++Index)
		{
			const FColor& C = Pixels[Index];
			if (C.A <= 8)
			{
				continue;
			}
			const float L = RelativeLuminance(C);
			const int32 Bucket = FMath::Clamp(static_cast<int32>(L * Buckets), 0, Buckets - 1);
			++Counts[Bucket];
			PeakLum[Bucket] = FMath::Max(PeakLum[Bucket], L);

			const int32 X = Index % DrawW;
			const int32 Y = Index / DrawW;
			if (static_cast<float>(X) < ExemptRect.X
				|| static_cast<float>(X) >= ExemptRect.X + ExemptRect.SizeX
				|| static_cast<float>(Y) < ExemptRect.Y
				|| static_cast<float>(Y) >= ExemptRect.Y + ExemptRect.SizeY)
			{
				++OutsideCounts[Bucket];
			}
		}

		// Pass 2: the modal bucket IS the backdrop.
		int32 ModalBucket = 0;
		for (int32 B = 0; B < Buckets; ++B)
		{
			if (Counts[B] > Counts[ModalBucket])
			{
				ModalBucket = B;
			}
		}
		OutBackdropLum = PeakLum[ModalBucket];

		// Pass 3: every other populated bucket becomes a cluster, keeping its peak
		// rather than its mean - antialiasing only pulls toward the background, so
		// the peak is the colour as authored and the mean is a blend with it.
		for (int32 B = 0; B < Buckets; ++B)
		{
			if (B == ModalBucket || Counts[B] == 0)
			{
				continue;
			}
			FCluster Cluster;
			Cluster.PeakLuminance = PeakLum[B];
			Cluster.PeakCount = Counts[B];
			Cluster.TotalCount = Counts[B];
			Cluster.OutsideExemptCount = OutsideCounts[B];
			Cluster.Contrast = ContrastRatio(PeakLum[B], OutBackdropLum);
			OutClusters.Add(Cluster);
		}

		OutClusters.Sort([](const FCluster& A, const FCluster& B)
		{
			return A.Contrast > B.Contrast;
		});
	}

	/** Draw the screen and write the PNG, returning the pixels for measurement. */
	bool RenderToPng(UGNLoadingScreen* Screen, const TCHAR* FileName, TArray<FColor>& OutPixels)
	{
		OutPixels.Reset();
		if (!CanRenderHere() || (Screen == nullptr) || !Screen->EnsureTree())
		{
			return false;
		}

		FWidgetRenderer Renderer(/*bUseGammaCorrection*/ true, /*bInClearTarget*/ true);
		UTextureRenderTarget2D* Target =
			Renderer.DrawWidget(Screen->TakeWidget(), FVector2D(DrawW, DrawH));
		if (Target == nullptr)
		{
			return false;
		}
		FTextureRenderTargetResource* Resource = Target->GameThread_GetRenderTargetResource();
		if (Resource == nullptr)
		{
			return false;
		}
		// RCM_UNorm, not ReadLinearColor: the question here is what a PLAYER's eye
		// receives, which is the 8-bit image, and a contrast ratio computed on HDR
		// float data would answer a question nobody asked.
		if (!Resource->ReadPixels(OutPixels, FReadSurfaceDataFlags(RCM_UNorm))
			|| OutPixels.Num() != DrawW * DrawH)
		{
			return false;
		}

		// Saved/shots is where every other capture in this project goes, and the
		// menu render test notes it must already exist. Creating it here is
		// strictly better than inheriting a directory that some earlier run
		// happened to create, because a test that depends on a side effect of an
		// unrelated test is a test that fails on a clean checkout.
		const FString ShotDir = FPaths::ProjectSavedDir() / TEXT("shots");
		if (!IFileManager::Get().DirectoryExists(*ShotDir))
		{
			IFileManager::Get().MakeDirectory(*ShotDir, /*Tree*/ true);
		}

		// TArray64, and PNGCompressImageArray rather than CompressImageArray: the
		// latter is deprecated since 5.1 (ImageUtils.h:318) and takes the 32-bit
		// allocator, while the replacement signature is
		// (int32, int32, TArrayView64<const FColor>&, TArray64<uint8>&) at
		// ImageUtils.h:334. A TArray<uint8> here is C2664, not a truncation.
		TArray64<uint8> Compressed;
		FImageUtils::PNGCompressImageArray(DrawW, DrawH, OutPixels, Compressed);
		return FFileHelper::SaveArrayToFile(Compressed, *(ShotDir / FileName));
	}
}

// ===========================================================================
// THE TREE - the usual facade trap
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingScreenLaysOutTheCanvas,
	"NightWithGrandpa.Loading.Widget.LaysOutTheCanvas",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingScreenLaysOutTheCanvas::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		// A hard fail, not a silent return: if the object could not be made then
		// every assertion below is about nothing, and a test that quietly asserts
		// less because of a failure upstream is how a green suite says nothing.
		return false;
	}

	// THE CONSTRUCTION CONTRACT, stated once and asserted on both sides:
	//   CreateWidget -> Initialize -> BuildTree, so production needs nothing.
	//   NewObject     -> nothing, so the tree arrives on the first EnsureTree().
	// That is the same contract UGNMenuWidget has (its ShowPage calls BuildTree
	// rather than assuming an order, GNMenuWidget.cpp:834), and it is a real
	// footgun worth pinning: a caller who does NewObject and then AddToViewport
	// without EnsureTree gets a blank screen, and the widget reports itself fine.
	// Asserted as zero BEFORE, which is the half that proves the contract holds.
	TestEqual(TEXT("a NewObject screen has not built a tree until something asks it to"),
		Screen->GetBuiltWidgetCount(), 0);

	TestTrue(TEXT("EnsureTree is the public door that builds it"),
		Screen->EnsureTree());

	// The tripwire. The count is the CLASS's constant, not a literal here, so the
	// test cannot disagree with the code about how many widgets the screen has -
	// the failure mode of a number written in two places.
	//
	// ⚠ AND THE COUNT IS SIX, NOT FIVE, because the percentage readout is a
	// load-bearing widget. A screen with a bar and no readable number is not
	// working, so the readout is inside the tripwire rather than beside it. The
	// atmosphere is deliberately outside it - see GetAtmosphereWidgetCount - and
	// the test below pins that separation so the number cannot quietly grow to
	// absorb 22 decorative rects.
	const int32 Built = Screen->GetBuiltWidgetCount();
	TestEqual(FString::Printf(
			TEXT("the loading screen built every load-bearing widget (got %d, need %d)"),
			Built, UGNLoadingScreen::LoadBearingWidgetCount),
		Built, UGNLoadingScreen::LoadBearingWidgetCount);

	// THE SEPARATION IS ITSELF ASSERTED. Without this, "the count went to six"
	// and "the count went to six because the percentage counts" are the same
	// claim, and a future change that folded the rain into the count would still
	// pass while quietly making the tripwire meaningless.
	const int32 Atmosphere = Screen->GetAtmosphereWidgetCount();
	TestTrue(FString::Printf(
			TEXT("the atmosphere is built and counted apart from the screen (got %d)"),
			Atmosphere),
		Atmosphere > 0);
	TestTrue(FString::Printf(
			TEXT("the load-bearing count excludes the atmosphere (%d vs %d)"),
			Built, Atmosphere),
		Built < Atmosphere);

	// The overline is the game's name. It is the one string a player should never
	// find blank, because it is the answer to "what am I playing" on a screen the
	// player sees at the very start of every session - and it is NOT typed in this
	// file, it comes from GNMenuTextForGameTitle, so a blank one means the menu
	// lane's table is broken rather than this widget being careless.
	TestFalse(TEXT("the overline carries the game's name"),
		Screen->GetOverlineText().IsEmpty());

	// An unstyled screen and a deliberately styled one differ first in whether
	// anything says anything, so the three sentences are checked on a screen that
	// has never been asked a question.
	TestFalse(TEXT("the loading screen has a status line"),
		Screen->GetStatusText().IsEmpty());
	TestFalse(TEXT("the area label is not empty in the cold state"),
		Screen->GetAreaText().IsEmpty());

	// ⛔ AND THE NUMBER IS ABSENT ON A COLD SCREEN, which is the whole point. A
	// screen built and never driven has no handle, so its percentage readout must
	// be EMPTY - not "0%", not "---", empty. This is the honesty rule asserted at
	// the largest size on the screen, on the state a player sees if this is ever
	// shown without a load behind it, and it is asserted HERE rather than only in
	// MakesNoNumberWithoutASource so that a regression cannot hide behind the fact
	// that the other test drives the screen first.
	TestTrue(TEXT("a cold screen shows no percentage at all"),
		Screen->GetPercentText().IsEmpty());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingScreenSelfHealsWithoutInitialize,
	"NightWithGrandpa.Loading.Widget.SelfHealsWithoutInitialize",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingScreenSelfHealsWithoutInitialize::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	// NewObject only - no CreateWidget, so UUserWidget::Initialize never runs and
	// WidgetTree arrives null. This is the exact path the self-heal exists for, and
	// it is the path every assertion in this file is written against.
	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// Counted BEFORE the self-heal, and asserted to be 0. Without this the test
	// would still pass on a build where the constructor happened to allocate a
	// tree, and would stop proving the thing it claims to prove.
	TestEqual(TEXT("a NewObject screen has no tree before it self-heals"),
		Screen->GetBuiltWidgetCount(), 0);

	TestTrue(TEXT("a screen built without Initialize() still grows a tree"),
		Screen->EnsureTree());

	// And the tree it grew is a real one, not a root with nothing under it. This
	// is the assertion that fails if the self-heal is weakened to allocate a
	// WidgetTree and then bail. Six, from the class's own constant - the same
	// count LaysOutTheCanvas checks, so the two tests cannot disagree about what
	// "whole" means.
	TestEqual(TEXT("the self-healed tree is the complete screen"),
		Screen->GetBuiltWidgetCount(), UGNLoadingScreen::LoadBearingWidgetCount);

	// ⛔ THE ATMOSPHERE IS PART OF THE SELF-HEAL, and this is a separate assertion
	// from the load-bearing count because the two are built by different code. A
	// self-heal that built the type and skipped the pool would satisfy the count
	// above - the atmosphere is not in it - so without this line a screen could
	// lose its entire visual identity and stay green. This is the assertion that
	// catches "someone deleted the atmosphere block and the suite did not notice",
	// which is the exact shape of regression this project's green runs have let
	// through before.
	TestTrue(TEXT("the self-heal builds the atmosphere too"),
		Screen->GetAtmosphereWidgetCount() > 0);

	// Idempotent, because Initialize has already run by the time a real
	// CreateWidget caller calls EnsureTree, and a self-heal that rebuilt on every
	// call would stack duplicate widgets on screen. Both counts are re-checked,
	// because the failure mode is "rebuilt the type, duplicated the atmosphere".
	Screen->EnsureTree();
	const int32 AtmosphereAfterRebuild = Screen->GetAtmosphereWidgetCount();
	TestEqual(TEXT("EnsureTree is idempotent for the screen"),
		Screen->GetBuiltWidgetCount(), UGNLoadingScreen::LoadBearingWidgetCount);
	TestEqual(TEXT("EnsureTree is idempotent for the atmosphere"),
		AtmosphereAfterRebuild, Screen->GetAtmosphereWidgetCount());

	return true;
}

// ===========================================================================
// THE PHASES
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingScreenPhasesAdvance,
	"NightWithGrandpa.Loading.Widget.PhasesAdvance",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingScreenPhasesAdvance::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// The walk, value by value, rather than "it changed". An AdvancePhase that
	// jumped to the last phase would satisfy a "did it change" assertion and be
	// useless - the whole point is that it is the GDD's four areas in order
	// (GDD.md:34, :35, :159, :163), one per level on disk.
	TestEqual(TEXT("a cold screen starts on the park, which is phase one"),
		Screen->GetPhase(), EGNLoadingScreenPhase::Park);

	const EGNLoadingScreenPhase Expected[] = {
		EGNLoadingScreenPhase::Factory,
		EGNLoadingScreenPhase::Tower,
		EGNLoadingScreenPhase::Home
	};
	int32 WalkSteps = 0;
	for (int32 Step = 0; Step < 3; ++Step)
	{
		const EGNLoadingScreenPhase Got = Screen->AdvancePhase();
		TestEqual(FString::Printf(TEXT("advance %d lands on the expected area"), Step + 1),
			Got, Expected[Step]);
		++WalkSteps;
	}

	// SATURATION, not wrapping. Past the end the phase must hold. A wrapped phase
	// moves the area label backwards while the progress value keeps rising, which
	// is two truths on one screen contradicting each other.
	TestEqual(TEXT("advancing past the last area holds there"),
		Screen->AdvancePhase(), EGNLoadingScreenPhase::Home);
	TestEqual(TEXT("and holds again"),
		Screen->AdvancePhase(), EGNLoadingScreenPhase::Home);

	// The whole walk is exactly the number of phases the enum declares, read from
	// the enum rather than a hand-written 4 - so adding an area cannot leave this
	// quietly wrong.
	//
	// ⛔ AND THE SECOND ASSERTION MEASURES THE WALK, NOT THE SAME LITERAL AGAIN
	// (RV21-11). It used to be `TestEqual(Declared, 4)` a second time, two lines
	// under the first, with a message about a walk it never counted. WalkSteps is
	// the number of successful AdvancePhase calls above, so the assertion now
	// fails if the walk and the enum disagree - which is the property the message
	// always claimed.
	const int32 Declared = GNLoadingPhaseCount();
	TestEqual(TEXT("the enum declares four areas"), Declared, 4);
	TestEqual(TEXT("the walk from Park reaches Home in one step per area"),
		WalkSteps, Declared - 1);

	// The label followed the value. This is the "the widget renders the value"
	// half, and it is what would fail if the area text were hand-typed and had
	// drifted from the enum.
	//
	// ⚠ THE OVERRIDE IS SET EXPLICITLY, and it has to be. GetAreaText resolves the
	// language through GNMenuLoc::HasOverride() FIRST (GNMenuWidget.cpp:2066-2069),
	// and the project's default is Russian (GNVoiceSubsystem.h:223) - so an
	// un-overridden assertion of an English string is a test that passes or fails
	// on whatever global state a previous test left behind. That is a test that
	// does not prove what it claims, and it is why this file now sets the
	// language on every assertion about a specific word.
	{
		FScopedLanguageOverride English(EGNMenuLanguage::English);
		Screen->AdvancePhase();
		TestEqual(TEXT("the area label is read from the enum"),
			Screen->GetAreaText().ToString(), FString(TEXT("Home")));
	}

	return true;
}

// ===========================================================================
// BILINGUAL - the gap the old screen had and the menu lane's answer to it
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingIsBilingual,
	"NightWithGrandpa.Loading.Widget.IsBilingual",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

/*
 * WHAT THIS TEST IS FOR. The screen was ENGLISH ONLY and its header said so - an
// honest admission of a gap, which is better than a silent one, but the project
// is RU/EN bilingual and the voice subsystem defaults to Russian
// (GNVoiceSubsystem.h:223). A Russian player was getting an English loading
// screen in a game whose subtitles, menu and voice are Russian. That is the
// "half-translated screen" the menu lane's
// EveryMenuStringHasARussianTranslation exists to make impossible, and this is
// the same guard applied to this file.
//
// THE THREE THINGS IT ASSERTS, in the order they can fail:
//   1. every phase and every state HAS a Russian string (a missing entry falls
//      back to English, so this catches a hole);
//   2. the Russian is ACTUALLY DIFFERENT from the English (assertion 1 alone
//      would pass on a table that copies the source, which is a translation
//      table that has translated nothing);
//   3. the widget HONOURS the language argument rather than reading a static -
//      the exact bug the menu lane hit at GNMenuWidget.cpp:430-437, where a
//      Translate() that consulted the override instead of the parameter made the
//      parameter decorative and every honest caller got English back.
//
// ⛔ AND WHY THE OVERRIDE IS SCOPED. GNMenuLoc::SetOverride is a process-global
// (GNMenuWidget.cpp:451-455), so a test that set it and did not clear it would
// change the language of every test that runs after it - in an unordered test
// suite that is a way to make an unrelated test fail from 300 lines away. Every
// set in this file is therefore paired with the FScopedLanguageOverride
// destructor above.
 */

bool FGNLoadingIsBilingual::RunTest(const FString& Parameters)
{
	// FScopedLanguageOverride is a private-namespace helper, and this is the test
	// that leans on it hardest (once per phase and once per state, below).
	using namespace GNLoadingScreenTestsPrivate;

	const EGNLoadingScreenPhase Phases[] = {
		EGNLoadingScreenPhase::Park, EGNLoadingScreenPhase::Factory,
		EGNLoadingScreenPhase::Tower, EGNLoadingScreenPhase::Home
	};
	const EGNLoadingProgressState States[] = {
		EGNLoadingProgressState::NoSource, EGNLoadingProgressState::Streaming,
		EGNLoadingProgressState::Complete
	};

	// --- 1 + 2: the table itself, called directly with an explicit language so
	// no global state is involved at all.
	for (const EGNLoadingScreenPhase Phase : Phases)
	{
		const FText English = GNLoadingTextForPhase(Phase, EGNMenuLanguage::English);
		const FText Russian = GNLoadingTextForPhase(Phase, EGNMenuLanguage::Russian);

		TestFalse(FString::Printf(
				TEXT("phase %d has an English name"), static_cast<int32>(Phase)),
			English.IsEmpty());
		TestFalse(FString::Printf(
				TEXT("phase %d has a Russian name (got \"%s\" - a missing entry "
					 "falls back to English)"),
				static_cast<int32>(Phase), *Russian.ToString()),
			Russian.IsEmpty());
		TestTrue(FString::Printf(
				TEXT("phase %d is actually translated, not copied (\"%s\" vs \"%s\")"),
				static_cast<int32>(Phase), *English.ToString(), *Russian.ToString()),
			Russian.ToString() != English.ToString());
	}

	for (const EGNLoadingProgressState State : States)
	{
		const FText English = GNLoadingTextForStatus(State, EGNMenuLanguage::English);
		const FText Russian = GNLoadingTextForStatus(State, EGNMenuLanguage::Russian);

		TestFalse(FString::Printf(
				TEXT("state %d has an English sentence"), static_cast<int32>(State)),
			English.IsEmpty());
		TestFalse(FString::Printf(
				TEXT("state %d has a Russian sentence"), static_cast<int32>(State)),
			Russian.IsEmpty());
		TestTrue(FString::Printf(
				TEXT("state %d is actually translated (\"%s\" vs \"%s\")"),
				static_cast<int32>(State), *English.ToString(), *Russian.ToString()),
			Russian.ToString() != English.ToString());
	}

	// The overline, which is the game's name plus the year. It is special: the
	// name comes from the MENU's table, so the assertion here is that this file
	// produces something DIFFERENT per language rather than one hard-coded
	// string with a Russian sticker on it.
	const FText OverlineEnglish =
		GNLoadingTextForOverline(EGNMenuLanguage::English);
	const FText OverlineRussian =
		GNLoadingTextForOverline(EGNMenuLanguage::Russian);
	TestFalse(TEXT("the overline is never empty"), OverlineEnglish.IsEmpty());
	TestTrue(TEXT("the overline follows the language"),
		OverlineEnglish.ToString() != OverlineRussian.ToString());
	// The year is in both, because 1979 is the same word in both languages. If a
	// future edit drops it, the overline stops establishing the setting and the
	// test should say so rather than let it go.
	TestTrue(FString::Printf(
			TEXT("the overline carries the year (it reads \"%s\")"),
			*OverlineEnglish.ToString()),
		OverlineEnglish.ToString().Contains(TEXT("1979")));

	// --- 3: THE PARAMETER IS THE ARGUMENT. The bug this catches is one where
	// Translate() consults a static instead of its parameter, so the Russian
	// overload returns English unless some global also happens to say Russian.
	//
	// ⛔ BOTH DIRECTIONS, AND EACH ONE IS AN INEQUALITY (RV21-12). This block used
	// to open with an equality between two identical calls - same arguments, no
	// state change between them - which could only fail on a non-deterministic
	// function, and its comment still claimed the pair distinguished "ignores the
	// parameter". The pair that actually distinguishes it is one request per
	// language, each made under the OPPOSITE global: a Translate that reads the
	// global instead of its argument returns the wrong language in both.
	{
		FScopedLanguageOverride English(EGNMenuLanguage::English);
		const FString RussianWhileEnglish = GNLoadingTextForPhase(
			EGNLoadingScreenPhase::Park, EGNMenuLanguage::Russian).ToString();
		TestTrue(FString::Printf(
				TEXT("a Russian phase name under an English global really is Russian, "
					 "not the English name (got \"%s\")"),
				*RussianWhileEnglish),
			RussianWhileEnglish
				!= GNLoadingTextForPhase(EGNLoadingScreenPhase::Park,
					EGNMenuLanguage::English).ToString());
	}
	{
		FScopedLanguageOverride Russian(EGNMenuLanguage::Russian);
		const FString EnglishWhileRussian = GNLoadingTextForPhase(
			EGNLoadingScreenPhase::Park, EGNMenuLanguage::English).ToString();
		TestTrue(FString::Printf(
				TEXT("an English phase name under a Russian global really is English, "
					 "not the Russian name (got \"%s\")"),
				*EnglishWhileRussian),
			EnglishWhileRussian
				!= GNLoadingTextForPhase(EGNLoadingScreenPhase::Park,
					EGNMenuLanguage::Russian).ToString());
	}

	// --- 4: THE WIDGET FOLLOWS THE OVERRIDE. This is the composition test: the
	// screen's own GetAreaText resolves its language, and it must honour the
	// same global the menu does, so that one language setting covers both screens.
	// Without this, a player who switches the menu to Russian still gets an
	// English loading screen - two settings, one meaning, which is the drift the
	// language argument was introduced to prevent.
	{
		UGNLoadingScreen* const Screen = NewObject<UGNLoadingScreen>(GetTransientPackage());
		if (!TestNotNull(TEXT("a screen for the language composition test"), Screen))
		{
			return false;
		}
		{
			FScopedLanguageOverride Russian(EGNMenuLanguage::Russian);
			const FText AreaRussian = Screen->GetAreaText();
			const FText StatusRussian = Screen->GetStatusText();
			TestTrue(TEXT("the widget renders the area in Russian when told to"),
				AreaRussian.ToString()
					== GNLoadingTextForPhase(EGNLoadingScreenPhase::Park,
						EGNMenuLanguage::Russian).ToString());
			TestTrue(TEXT("the widget renders the status in Russian when told to"),
				StatusRussian.ToString()
					== GNLoadingTextForStatus(EGNLoadingProgressState::NoSource,
						EGNMenuLanguage::Russian).ToString());
		}
		{
			FScopedLanguageOverride English(EGNMenuLanguage::English);
			TestEqual(TEXT("and the same widget renders English when told to"),
				Screen->GetAreaText().ToString(),
				GNLoadingTextForPhase(EGNLoadingScreenPhase::Park,
					EGNMenuLanguage::English).ToString());
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingLabelsComeFromTheEnums,
	"NightWithGrandpa.Loading.Widget.LabelsComeFromTheEnums",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingLabelsComeFromTheEnums::RunTest(const FString& Parameters)
{
	// Every value the screen can put on screen, and non-empty is the floor. An
	// empty label is not a cosmetic problem here: the area label is the only thing
	// identifying which of the four areas is loading.
	const struct { const TCHAR* What; FText Text; } Cases[] = {
		{ TEXT("phase: park"),    GNLoadingTextForPhase(EGNLoadingScreenPhase::Park) },
		{ TEXT("phase: factory"), GNLoadingTextForPhase(EGNLoadingScreenPhase::Factory) },
		{ TEXT("phase: tower"),   GNLoadingTextForPhase(EGNLoadingScreenPhase::Tower) },
		{ TEXT("phase: home"),    GNLoadingTextForPhase(EGNLoadingScreenPhase::Home) },
		{ TEXT("state: none"),    GNLoadingTextForProgressState(EGNLoadingProgressState::NoSource) },
		{ TEXT("state: stream"),  GNLoadingTextForProgressState(EGNLoadingProgressState::Streaming) },
		{ TEXT("state: done"),    GNLoadingTextForProgressState(EGNLoadingProgressState::Complete) },
	};

	for (const auto& Case : Cases)
	{
		TestFalse(FString::Printf(TEXT("%s has a label"), Case.What), Case.Text.IsEmpty());
	}

	// The GDD's own names, one per level that exists. If someone "simplifies" a
	// DisplayName this is what catches it.
	TestEqual(TEXT("the park is named by the GDD"),
		GNLoadingTextForPhase(EGNLoadingScreenPhase::Park).ToString(), FString(TEXT("Black Pond")));
	TestEqual(TEXT("the factory is named by the GDD"),
		GNLoadingTextForPhase(EGNLoadingScreenPhase::Factory).ToString(), FString(TEXT("Leather Factory No. 4")));

	return true;
}

// ===========================================================================
// THE HONESTY RULES - the part no tree test can see
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingMakesNoNumberWithoutASource,
	"NightWithGrandpa.Loading.Widget.MakesNoNumberWithoutASource",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingMakesNoNumberWithoutASource::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// The language is pinned because GetStatusText resolves through GNMenuLoc's
	// process-global override and the project defaults to Russian. This test
	// asserts on an English SENTENCE by reading digits out of it, so a Russian
	// answer would still pass the no-digit assertion and the test would be
	// measuring the wrong thing - which is worse than measuring nothing,
	// because it looks like coverage.
	FScopedLanguageOverride English(EGNMenuLanguage::English);

	// A null package path is a LEGAL call - "I have an area but nothing to stream
	// yet" - and it must be answered honestly rather than refused.
	const FSoftObjectPath Nothing;
	const bool bStarted = Screen->BeginLoadForArea(EGNLoadingScreenPhase::Tower, Nothing);

	TestFalse(TEXT("a null package path starts no load"), bStarted);
	TestFalse(TEXT("so there is no real progress source"), Screen->HasRealProgressSource());
	TestEqual(TEXT("and the state says so"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);
	TestEqual(TEXT("and nothing is being claimed as progress"),
		Screen->GetReportedProgress(), 0.0f);

	// THE assertion. In the no-source state the status line must contain no digit
	// at all. This is the test that fails the day someone adds a creeping timer or
	// a "smoother" that interpolates a made-up fraction - the number would appear
	// here, on a screen that has nothing to measure, and a player would believe it.
	const FString Status = Screen->GetStatusText().ToString();
	bool bHasDigit = false;
	for (const TCHAR Char : Status)
	{
		if (FChar::IsDigit(Char))
		{
			bHasDigit = true;
			break;
		}
	}
	TestFalse(FString::Printf(
			TEXT("the no-source status line claims no number (it reads \"%s\")"),
			*Status),
		bHasDigit);

	// And it has to SAY something, not merely be silent. A blank line under a
	// scrolling bar is the reader having to guess whether the screen is broken.
	TestFalse(TEXT("the no-source status line explains itself"), Status.IsEmpty());

	// ⛔ THE BIGGEST NUMBER ON THE SCREEN IS ALSO ABSENT, and this is the
	// assertion the AAA pass made possible and this test's whole reason for
	// existing.
	//
	// The percentage used to live INSIDE the sentence, at 15px, where it was one
	// number among four words. It now has its own 22px readout in its own slot -
	// which is better typography and a much worse lie: a standalone 22px "0%" is
	// the single most believable claim a loading screen can make, because it is
	// exactly what a progress bar shows and nobody reads it as invented.
	//
	// So the rule is applied to the big readout with the same rigour, and it is
	// EMPTY rather than zero: "0%" asserts that the engine measured and found
	// nothing started, whereas empty says there is nothing to report at all.
	// Those are different claims and only one of them is true here.
	//
	// What this catches: any code path that formats a number into the readout
	// without consulting HasRealProgressSource(). The obvious one is a cached
	// FText set when a load started - which would keep showing a stale 100% after
	// AdvancePhase released the handle.
	const FText Percent = Screen->GetPercentText();
	TestTrue(FString::Printf(
			TEXT("the percentage readout is EMPTY with no source (it reads \"%s\")"),
			*Percent.ToString()),
		Percent.IsEmpty());

	// And it stays empty across polling and a raw write, not just at the moment
	// BeginLoadForArea returned. Polled three times because a single poll cannot
	// show a creep.
	Screen->PollProgress();
	Screen->PollProgress();
	Screen->PollProgress();
	TestTrue(TEXT("and polling does not conjure a number into the readout"),
		Screen->GetPercentText().IsEmpty());

	// Polling with no handle must be inert, not a crash and not a creep. Called
	// three times because a single poll cannot show a creep.
	Screen->PollProgress();
	Screen->PollProgress();
	Screen->PollProgress();
	TestEqual(TEXT("polling with no source never invents progress"),
		Screen->GetReportedProgress(), 0.0f);
	TestEqual(TEXT("polling with no source stays in NoSource"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);

	// Writing progress directly - the production writer, called by hand - must NOT
	// put a number on screen while there is no source. The value is held, the claim
	// is not, because the state is what the screen renders from.
	Screen->ApplyReportedProgress(0.8f);
	TestEqual(TEXT("the no-source screen still shows no number even after a raw write"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);
	TestTrue(TEXT("and the percentage readout is STILL empty after a raw write"),
		Screen->GetPercentText().IsEmpty());

	// ⛔ AND THE BAR IS STILL EMPTY, which is the half of the rule this test's
	// comment above describes as the marquee decision. The bar's percent comes
	// from ApplyState, which reads the same NoSource condition, so this is the
	// assertion that the TWO widgets agree - a state where the sentence is
	// honest but the bar shows a number is a worse screen than either failure
	// alone, because the eye goes to the bar.
	//
	// ? AND IT READS THE BAR, NOT A PROXY FOR THE BAR. It used to assert
	// GetReportedProgress() == 0 on the strength of a comment saying that member
	// was "the value on screen", and it failed with 0.8 against it.
	//
	// The 0.8 was real - ApplyReportedProgress(0.8f) above stored it, and
	// ApplyReportedProgress is the single writer, so it SHOULD be there. What was
	// not real was the claim that the bar would render it. ApplyState has always
	// pushed `NoSource ? 0.0f : LastReportedProgress` into the widget
	// (GNLoadingScreen.cpp, in ApplyState), and this test was asserting the raw
	// accumulator and calling it the rendered value. The proxy was wrong; the
	// screen was not lying.
	//
	// Two changes, and the second is the one that matters. GetBarPercent() exists
	// now and ApplyState calls it, so the assertion below reads the SAME
	// expression the widget is given rather than guessing at it - and the raw
	// value is asserted too, so the difference between the two is pinned rather
	// than assumed. Before this, the one line protecting the bar was the one line
	// in the file that nothing could see.
	AddInfo(FString::Printf(
		TEXT("loading: the raw accumulator holds %.6f after the raw write; the bar "
			 "renders %.6f because the state is NoSource"),
		Screen->GetReportedProgress(), Screen->GetBarPercent()));
	TestEqual(TEXT("the raw accumulator really did take the value - if this ever "
				   "fails, the test below is passing for the wrong reason"),
		Screen->GetReportedProgress(), 0.8f);
	TestEqual(TEXT("and the value a bar would render is still zero"),
		Screen->GetBarPercent(), 0.0f);
	// And the two together are the whole rule: a stored number that never becomes
	// a displayed one. Asserted as a pair because either half alone is a weaker
	// claim than the screen makes.
	TestTrue(TEXT("a stored value with no source behind it is never the value the "
				  "bar shows"),
		Screen->GetBarPercent() < Screen->GetReportedProgress());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingProgressIsMonotonicPerLoad,
	"NightWithGrandpa.Loading.Widget.ProgressIsMonotonicPerLoad",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingProgressIsMonotonicPerLoad::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// The engine's number is NOT guaranteed to be monotonic. A streaming system
	// with a stalled request reports a fraction that can dip, and a bar that dips
	// reads as a lie about work already done. So the sequence below deliberately
	// goes backwards three times, and every step asserts the DISPLAYED value.
	const float Reported[] = { 0.10f, 0.45f, 0.30f, 0.62f, 0.51f, 0.80f, 0.79f, 1.00f };
	const float Expected[] = { 0.10f, 0.45f, 0.45f, 0.62f, 0.62f, 0.80f, 0.80f, 1.00f };

	for (int32 Step = 0; Step < 8; ++Step)
	{
		Screen->ApplyReportedProgress(Reported[Step]);
		TestEqual(FString::Printf(
				TEXT("a reported %0.2f displays as %0.2f - it never goes backwards"),
				Reported[Step], Expected[Step]),
			Screen->GetReportedProgress(), Expected[Step]);
	}

	// Out-of-range input is clamped into 0..1 rather than trusted. A fraction
	// above 1 from a misbehaving source must not render as a bar overflowing its
	// track, and a negative one must not render as an empty screen.
	Screen->ApplyReportedProgress(4.2f);
	TestEqual(TEXT("a fraction above one clamps to one"),
		Screen->GetReportedProgress(), 1.0f);

	UGNLoadingScreen* const LowScreen = MakeCheckedScreen(*this);
	if (LowScreen == nullptr)
	{
		return false;
	}
	LowScreen->ApplyReportedProgress(-3.0f);
	TestEqual(TEXT("a negative fraction clamps to zero"),
		LowScreen->GetReportedProgress(), 0.0f);

	// A NEW LOAD RESETS, and this is the deliberate exception rather than a hole
	// in the rule. The brief asks for a monotonic value and also that the bar must
	// not "jump to 100% and then wait" - carrying a finished 100% into an area that
	// has not begun loading is exactly that failure. So the rule is monotonic
	// WITHIN one load, and a new area starts over. Both halves are asserted,
	// because either one alone would let the other regress unnoticed.
	Screen->AdvancePhase();
	TestEqual(TEXT("a new area restarts the bar rather than inheriting 100%"),
		Screen->GetReportedProgress(), 0.0f);
	TestEqual(TEXT("and is in the honest cold state, claiming no source"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);

	// ⛔ AND THE PERCENTAGE READOUT GOES WITH IT - empty, not "0%", not a stale
	// 100%. AdvancePhase releases the handle (GNLoadingScreen.cpp), and this is
	// the assertion that the big number does not outlive the source that produced
	// it. A cached FText here is the exact regression that would leave a player
	// looking at "100%" on a screen for an area that has not started loading,
	// which is the lie this class exists to prevent, at the largest size on the
	// screen.
	TestTrue(TEXT("a new area shows no percentage at all"),
		Screen->GetPercentText().IsEmpty());

	return true;
}

// ===========================================================================
// THE PERCENTAGE IS THE ONLY NUMBER - the rule the AAA pass moved
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingPercentIsTheOnlyNumber,
	"NightWithGrandpa.Loading.Widget.PercentIsTheOnlyNumber",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

/*
 * WHY THIS EXISTS. The percentage used to be formatted INTO the status sentence
 * ("Loading {0}"), and the mitigation the old code carried was to justify that
 * line left so "the type stays still while the number moves". That mitigation
 * never worked - the number was IN the line, so the line changed width every
 * tick and the whole screen twitched. Moving the number into its own fixed-slot
 * readout fixes the twitch AND makes the rule easier to state: the sentence
 * carries no digit in ANY state, and the number lives in exactly one widget.
*
 * WHAT IT CATCHES. Any future edit that puts a formatted number back into a
 * sentence - which is the natural thing to do when someone adds a state and
 * wants it to say something - reintroduces both the twitch and the ambiguity,
 * and neither is visible to a field assertion about the text.
 */

bool FGNLoadingPercentIsTheOnlyNumber::RunTest(const FString& Parameters)
{
	const EGNLoadingProgressState States[] = {
		EGNLoadingProgressState::NoSource,
		EGNLoadingProgressState::Streaming,
		EGNLoadingProgressState::Complete
	};
	const EGNMenuLanguage Languages[] = {
		EGNMenuLanguage::English, EGNMenuLanguage::Russian
	};

	// Every state, every language, called as a PURE FUNCTION so no widget and no
	// global is involved. A digit here means the sentence is doing the number's
	// job again.
	for (const EGNLoadingProgressState State : States)
	{
		for (const EGNMenuLanguage Language : Languages)
		{
			const FString Sentence = GNLoadingTextForStatus(State, Language).ToString();
			bool bHasDigit = false;
			for (const TCHAR Char : Sentence)
			{
				if (FChar::IsDigit(Char))
				{
					bHasDigit = true;
					break;
				}
			}
			TestFalse(FString::Printf(
					TEXT("state %d in language %d carries no digit (it reads \"%s\")"),
					static_cast<int32>(State), static_cast<int32>(Language), *Sentence),
				bHasDigit);
			// Not empty either. A silent sentence under a bar is the reader
			// guessing whether the screen is broken.
			TestFalse(FString::Printf(
					TEXT("state %d in language %d says something at all"),
					static_cast<int32>(State), static_cast<int32>(Language)),
				Sentence.IsEmpty());
		}
	}

	// And the rule holds on a LIVE screen in the state where a number exists, so
	// this is not only a property of the pure function: a real handle means a real
	// percentage, and it appears in the readout and NOT in the sentence.
	UGNLoadingScreen* const Screen = NewObject<UGNLoadingScreen>(GetTransientPackage());
	if (!TestNotNull(TEXT("a screen for the live percentage test"), Screen))
	{
		return false;
	}

	// L_ParkNight is a real package on disk (Content/GrandpaNight/Maps/L_ParkNight.umap),
	// so this is a real RequestAsyncLoad against a real asset, not a stub.
	const FSoftObjectPath ParkPath(
		TEXT("/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight"));
	const bool bStarted =
		Screen->BeginLoadForArea(EGNLoadingScreenPhase::Park, ParkPath);
	if (!TestTrue(TEXT("a real package path starts a real load"), bStarted))
	{
		return false;
	}

	// With a handle held, the readout is populated and the sentence still has no
	// digit. This is the pair that distinguishes "the number moved" from "the
	// number was suppressed" - and the second would be a much worse bug: a
	// loading screen with a real load and no visible progress.
	const FString LiveSentence = Screen->GetStatusText().ToString();
	bool bSentenceHasDigit = false;
	for (const TCHAR Char : LiveSentence)
	{
		if (FChar::IsDigit(Char))
		{
			bSentenceHasDigit = true;
			break;
		}
	}
	TestFalse(FString::Printf(
			TEXT("the sentence carries no number even when there is a real load "
				 "(it reads \"%s\")"),
			*LiveSentence),
		bSentenceHasDigit);

	const FText LivePercent = Screen->GetPercentText();
	TestFalse(FString::Printf(
			TEXT("and the readout carries it instead (it reads \"%s\")"),
			*LivePercent.ToString()),
		LivePercent.IsEmpty());
	// The platform formats it, so the assertion is on the shape rather than on a
	// particular string: a percentage sign is there and there is a digit beside
	// it. Asserting the exact text would make this test fail on a locale change,
	// which is a configuration event and not a defect.
	TestTrue(FString::Printf(
			TEXT("the readout is a formatted percentage (it reads \"%s\")"),
			*LivePercent.ToString()),
		LivePercent.ToString().Contains(TEXT("%")));

	return true;
}

// ===========================================================================
// THE END OF THE LOAD - a hold that cannot lie
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingHoldsAtCompletion,
	"NightWithGrandpa.Loading.Widget.HoldsAtCompletion",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

/*
 * ⛔ THE CENTRAL CLAIM OF THIS TEST: the dwell delays a CALLER'S TEARDOWN and
// nothing else. If the hold could move the number, it would be a fake progress
// bar wearing a different hat - and the project's own history is a loading bar
// that animates to 100% and then waits, which the whole class was written
// against. So the test asserts the number is untouched while the dwell runs, and
// that CanDismissNow is false during it.
 *
 * Complete is only reachable from HasLoadCompleted() with a real handle, so the
 * completion-requiring half is asserted as a POLICY (the pure function, all four
 * branches) and as a REFUSAL (the widget says no without a handle). What is NOT
 * asserted here is a widget sitting in Complete, because reaching that state
 * requires driving a real async load to completion inside a synchronous test -
 * and a test that asserted it would be asserting a race, which is the mistake
 * IsSafeWhenNothingCallsIt already documents avoiding at the analogous point.
 */

bool FGNLoadingHoldsAtCompletion::RunTest(const FString& Parameters)
{
	// MakeCheckedScreen is a private-namespace helper; it ASSERTS rather than
	// returning quietly, which is this file's rule (see its declaration).
	using namespace GNLoadingScreenTestsPrivate;

	// --- THE PURE POLICY FIRST, because it is total and cannot be got wrong by a
	// widget that has not been driven. Four cases, each a branch in
	// GNLoadingDwellRemaining.
	TestEqual(TEXT("no completion means no dwell is owed"),
		GNLoadingDwellRemaining(false, 0.0f, 5.0f), 0.0f);
	TestEqual(TEXT("no completion means no dwell is owed even after a long time"),
		GNLoadingDwellRemaining(false, 999.0f, 5.0f), 0.0f);
	TestEqual(TEXT("a fresh completion owes the whole hold"),
		GNLoadingDwellRemaining(true, 0.0f, 5.0f), 5.0f);
	TestEqual(TEXT("a half-elapsed completion owes half"),
		GNLoadingDwellRemaining(true, 2.5f, 5.0f), 2.5f);
	TestEqual(TEXT("an elapsed completion owes exactly nothing"),
		GNLoadingDwellRemaining(true, 5.0f, 5.0f), 0.0f);
	// ⛔ AND NEVER NEGATIVE. A negative "time remaining" invites arithmetic on a
	// meaningless number and reads to a caller as "dismissed in the past". The
	// over-elapsed case is asserted explicitly rather than left to the equal case
	// above, because a FMath::Max that was dropped from the wrong side would still
	// pass it.
	TestEqual(TEXT("an over-elapsed completion still owes exactly zero, not a "
				   "negative number"),
		GNLoadingDwellRemaining(true, 100.0f, 5.0f), 0.0f);
	// A zero or negative MINIMUM is a caller asking for no hold, which is legal -
	// there is nothing to sit with on an already-resident level - so it owes zero
	// rather than clamping to some default.
	TestEqual(TEXT("a caller can ask for no hold at all"),
		GNLoadingDwellRemaining(true, 0.0f, 0.0f), 0.0f);
	TestEqual(TEXT("and a negative hold is treated as none, not as extra waiting"),
		GNLoadingDwellRemaining(true, 0.0f, -3.0f), 0.0f);

	// --- AND THE SECOND FUNCTION, for the sway. A pure function of the phase, so
	// two captures of the same state are the same image - which is the property
	// that makes the render gate meaningful. Asserted because an atmosphere that
	// accumulated a float across frames would make "the render changed" and "I
	// moved the rain" indistinguishable. It also has to be BOUNDED, because
	// ApplyAtmosphere multiplies the pool colour by (1 + sway * 0.004) and a
	// runaway value there would brighten the wash until it became a hard-edged
	// element the render test then fails on - a chain of consequences from a
	// function whose whole job is to be small.
	UGNLoadingScreen* const Screen = NewObject<UGNLoadingScreen>(GetTransientPackage());
	if (!TestNotNull(TEXT("a screen for the dwell test"), Screen))
	{
		return false;
	}

	for (const float Phase : { 0.0f, 1.5f, 4.25f, 60.0f, 600.0f })
	{
		TestEqual(FString::Printf(
				TEXT("the pool sway at phase %.2f is reproducible (got %.6f)"),
				Phase, Screen->ComputePoolSway(Phase)),
			Screen->ComputePoolSway(Phase), Screen->ComputePoolSway(Phase));
		// Two sins of two, summed, so the envelope is [-1, 1].
		TestTrue(FString::Printf(
				TEXT("the pool sway at phase %.2f stays in [-1, 1] (got %.6f)"),
				Phase, Screen->ComputePoolSway(Phase)),
			Screen->ComputePoolSway(Phase) >= -1.0f
				&& Screen->ComputePoolSway(Phase) <= 1.0f);
	}
	TestEqual(TEXT("the sway at phase zero is a known value, not a computed one"),
		Screen->ComputePoolSway(0.0f), 0.0f);

	// --- THE WIDGET, in the state it can actually reach. Complete is only
	// reachable from HasLoadCompleted() with a real handle, and driving that from
	// a test means driving a real load - which is what the streaming half of
	// IsSafeWhenNothingCallsIt already does, so the honest thing here is to assert
	// the parts of the dwell that do NOT require completion, and to assert that
	// the completion-requiring half REFUSES without a handle.
	//
	// ⛔ THIS IS THE HALF NO OTHER TEST COVERS. CanDismissNow() is the API a
	// teardown owner will call, and the failure that matters is it returning TRUE
	// for a screen that has not loaded. If it ever did, a caller gating
	// RemoveFromParent on it would tear the screen down on the first frame of a
	// load and the player would watch a frozen world for the whole wait.
	//
	// A cold screen, no handle, no load in flight.
	Screen->SetMinimumDwellSeconds(0.75f);
	TestFalse(TEXT("a screen with no load must never claim it can be dismissed"),
		Screen->CanDismissNow());
	TestEqual(TEXT("and it owes no dwell while nothing is loading"),
		Screen->GetCompletionDwellRemaining(), 0.0f);

	// Time passing does not make it dismissible. Asserted over a script that
	// crosses the hold duration many times over, because the failure mode is
	// "CanDismissNow ignores the state and only checks the clock", which a single
	// small delta would miss.
	for (int32 Step = 0; Step < 20; ++Step)
	{
		Screen->AdvanceDwell(1.0f);
		TestFalse(FString::Printf(
				TEXT("still not dismissible after %d s with no load (step %d)"),
				Step + 1, Step),
			Screen->CanDismissNow());
	}

	// ⛔ AND THE CLOCK DOES NOT LIE INTO THE PROGRESS FIELD. Twenty seconds have
	// gone past on a screen reporting 0%, and LastReportedProgress is still 0.0 -
	// this is the assertion that the dwell and the atmosphere are clock-only and
	// that neither can creep the number. It is stated on this test because the
	// dwell is the one new CLOCK in the class, and a clock that can write the
	// displayed value is the exact failure the file exists to prevent.
	TestEqual(TEXT("twenty seconds of dwell clock invented no progress"),
		Screen->GetReportedProgress(), 0.0f);
	TestEqual(TEXT("and the state is still the honest cold one"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);

	// The setter clamps rather than stores a negative, and the getter reports
	// what was stored. Asserted as a pair because a setter that clamps and a
	// getter that reports the requested value would pass either alone.
	Screen->SetMinimumDwellSeconds(-4.0f);
	TestEqual(TEXT("a negative hold is stored as none, not as negative time"),
		Screen->GetMinimumDwellSeconds(), 0.0f);
	Screen->SetMinimumDwellSeconds(1.25f);
	TestEqual(TEXT("a legal hold round-trips"),
		Screen->GetMinimumDwellSeconds(), 1.25f);

	// ⛔ A NEGATIVE DELTA CANNOT RUN THE DWELL CLOCK BACKWARDS (RV21-2), AND THE
	// ASSERTION HAS TO RUN ON A LIVE CLOCK TO MEAN ANYTHING. It used to compare
	// GetCompletionDwellRemaining() against itself on a cold screen - the getter
	// returns 0 for ANY input while the state is not Complete
	// (GNLoadingScreen.cpp:600-615), so the assertion was 0 == 0 and stayed green
	// if SecondsInState lost its FMath::Max(0.0f, InDeltaSeconds) clamp.
	//
	// So the screen is driven to Complete first, through the ONLY door into that
	// state: a real StreamableHandle whose HasLoadCompleted() reports true
	// (GNLoadingScreen.cpp:1537-1542). A load of an ALREADY-RESIDENT asset
	// completes on the very first poll - the product says so itself at
	// GNLoadingScreen.cpp:1440-1442 - so residency is forced here rather than
	// hoped for. The engine's default material is the lightest asset guaranteed
	// to exist in an editor build and it drags no dependency graph with it.
	const FSoftObjectPath ResidentPath(
		TEXT("/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial"));
	const bool bResident =
		UAssetManager::GetStreamableManager().LoadSynchronous(ResidentPath) != nullptr;
	if (!TestTrue(TEXT("the engine's default material is loadable, so the dwell clock "
						"can be driven to a real completion"), bResident))
	{
		return false;
	}
	if (!TestTrue(TEXT("a load of an already-resident package starts"),
		Screen->BeginLoadForArea(EGNLoadingScreenPhase::Park, ResidentPath)))
	{
		return false;
	}
	Screen->PollProgress();
	if (!TestEqual(TEXT("polling an already-resident load reports Complete"),
		Screen->GetProgressState(), EGNLoadingProgressState::Complete))
	{
		return false;
	}

	const float Before = Screen->GetCompletionDwellRemaining();
	TestTrue(FString::Printf(
			TEXT("the dwell clock is live, so the assertion below compares two real "
				 "numbers (%.4f s remaining of %.2f)"),
			Before, Screen->GetMinimumDwellSeconds()),
		Before > 0.0f);
	Screen->AdvanceDwell(-10.0f);
	TestEqual(TEXT("a negative delta cannot run the dwell clock backwards"),
		Screen->GetCompletionDwellRemaining(), Before);

	// ⛔ G3: THE POSITIVE DIRECTION OF THE GATE. Every CanDismissNow assertion
	// above - and the one in MakesNoNumberWithoutASource - is TestFalse, so a gate
	// stuck false forever passed the whole suite and the wiring recipe at
	// GNLoadingScreen.h:164-168 would have soft-locked on its first real caller.
	// The screen is in Complete with a live dwell right here (:1543-1546), which is
	// the only state in which the completion arm can be true, so this is the one
	// place the positive claim can be PROVED rather than restated.
	TestFalse(TEXT("a completed screen is not dismissible while its dwell is owed"),
		Screen->CanDismissNow());
	const float Owed = Screen->GetCompletionDwellRemaining();
	Screen->AdvanceDwell(Owed - 0.01f);
	TestFalse(TEXT("not dismissible one tick before the completion dwell is spent"),
		Screen->CanDismissNow());
	Screen->AdvanceDwell(0.02f);
	TestTrue(TEXT("dismissible exactly when the completion dwell is spent and the "
				  "engine says Complete"),
		Screen->CanDismissNow());

	// ⛔ AND THE TRAP THE OLD RECIPE HID, now the product fix's own regression
	// test. BeginLoadForArea returning false is a real, documented outcome (null
	// path / no AssetManager, cpp:1530-1534) and Complete is refused without a
	// handle (cpp:1691-1694), so "gate the remove on CanDismissNow()" used to
	// soft-lock that screen forever. The rule, both halves:
	//   never asked        -> never dismissible;
	//   asked and refused  -> dismissible after the same minimum dwell.
	UGNLoadingScreen* const Refused = MakeCheckedScreen(*this);
	if (Refused == nullptr)
	{
		return false;
	}
	Refused->SetMinimumDwellSeconds(0.75f);
	Refused->AdvanceDwell(20.0f);
	TestFalse(TEXT("a screen that was never asked to load anything is not dismissible, "
				   "even after twenty seconds - it belongs to no flow"),
		Refused->CanDismissNow());
	TestFalse(TEXT("a null package path is the honest no-source outcome, not a load"),
		Refused->BeginLoadForArea(EGNLoadingScreenPhase::Park, FSoftObjectPath()));
	TestEqual(TEXT("and the refused screen genuinely sits in NoSource, which is what "
				   "makes the completion arm unreachable for it"),
		Refused->GetProgressState(), EGNLoadingProgressState::NoSource);
	TestFalse(TEXT("a load that was just refused is not instantly dismissible"),
		Refused->CanDismissNow());
	Refused->AdvanceDwell(0.74f);
	TestFalse(TEXT("still not dismissible a tick before the minimum dwell is served"),
		Refused->CanDismissNow());
	Refused->AdvanceDwell(0.02f);
	TestTrue(TEXT("a refused load becomes dismissible once the minimum dwell is "
				  "served, so the documented recipe cannot soft-lock"),
		Refused->CanDismissNow());
	// And the refusal does not leak into the next area: AdvancePhase resets the
	// fact with the clock (cpp:1621-1628), so the new area's screen is not
	// dismissible before anything has been asked for it.
	Refused->AdvancePhase();
	Refused->AdvanceDwell(10.0f);
	TestFalse(TEXT("advancing to a new area withdraws the dismissal until that area "
				   "has been attempted"),
		Refused->CanDismissNow());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingIsSafeWhenNothingCallsIt,
	"NightWithGrandpa.Loading.Widget.IsSafeWhenNothingCallsIt",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingIsSafeWhenNothingCallsIt::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	// The deletability requirement, as a test. If this file could be deleted from
	// the module and only this test broke, the feature is genuinely additive. It
	// therefore exercises every public entry point in the shape a real caller
	// would use when nothing is driving the screen: no handle, no level bound, no
	// prior initialisation.
	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// Binding nothing is a legal call, twice, and unbinding when nothing is bound
	// is a legal call - RemoveDynamic on nothing has to be inert, because this is
	// also what NativeDestruct calls on every teardown.
	Screen->UnbindLevelStreaming();
	Screen->BindToLevelStreaming(nullptr);
	Screen->UnbindLevelStreaming();

	// Poll and advance with no source. Advance moves the phase, which is the whole
	// of its contract; it must not also invent a source or a percentage.
	const EGNLoadingScreenPhase After = Screen->AdvancePhase();
	TestEqual(TEXT("advancing with nothing driving still moves the area"),
		After, EGNLoadingScreenPhase::Factory);
	TestEqual(TEXT("and still claims no source"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);
	TestEqual(TEXT("and still claims no progress"),
		Screen->GetReportedProgress(), 0.0f);

	// The status sentence is never a bare bar with nothing to read, and it is
	// asserted here UNCONDITIONALLY rather than inside a conditional over the
	// state enum. A previous lane shipped an assertion wrapped in an `if` that
	// had stopped running while the test stayed green, and the enum-shaped
	// version of that mistake is a loop whose body is skipped for the states that
	// are hard to reach - so the unreachable ones get no coverage at all while the
	// test reports success.
	Screen->ApplyReportedProgress(0.42f);
	TestFalse(TEXT("the cold screen still has a status line to read"),
		Screen->GetStatusText().IsEmpty());

	// The Streaming sentence is reached through the REAL driver instead of by
	// forcing a state, because that is the only way to see the number the screen
	// would actually show a player. L_ParkNight is a real package on disk
	// (Content/GrandpaNight/Maps/L_ParkNight.umap), so this issues a real
	// RequestAsyncLoad against a real asset rather than a stub.
	UGNLoadingScreen* Streaming = MakeCheckedScreen(*this);
	if (Streaming == nullptr)
	{
		return false;
	}

	const FSoftObjectPath ParkPath(
		TEXT("/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight"));
	const bool bStarted =
		Streaming->BeginLoadForArea(EGNLoadingScreenPhase::Park, ParkPath);

	TestTrue(TEXT("a real package path starts a real load"), bStarted);
	TestTrue(TEXT("and the screen now holds a real progress source"),
		Streaming->HasRealProgressSource());
	TestEqual(TEXT("and is in the Streaming state, not the unknown one"),
		Streaming->GetProgressState(), EGNLoadingProgressState::Streaming);
	// A load must not BEGIN by claiming it has finished. Checked before any poll,
	// where it is deterministic - after a poll a small already-resident package
	// could legitimately be Complete, which would make the assertion a race
	// rather than a rule. 1.0 is reachable from HasLoadCompleted() and nowhere
	// else (GNLoadingScreen.cpp SetProgressState), and this is the reachable side
	// of that.
	TestNotEqual(TEXT("a freshly started load does not start out claiming completion"),
		Streaming->GetProgressState(), EGNLoadingProgressState::Complete);
	TestEqual(TEXT("and does not start out at 100%"),
		Streaming->GetReportedProgress(), 0.0f);
	TestEqual(TEXT("and the area on screen is the one that was asked for"),
		Streaming->GetPhase(), EGNLoadingScreenPhase::Park);

	// THE ENGINE'S OWN VALUE, unclamped. Whether a streaming system reports 0.0 or
	// 1.0 for a package that is already resident depends on residency, and both
	// are legitimate; what must hold is that the displayed value is INSIDE the
	// range rather than outside it. This is the assertion that would fail if
	// ApplyReportedProgress lost its clamp.
	const float Reported = Streaming->GetReportedProgress();
	TestTrue(FString::Printf(
			TEXT("a polled real progress value is within 0..1 (got %0.3f)"), Reported),
		Reported >= 0.0f && Reported <= 1.0f);

	// And now the number IS on screen, which is the difference between the two
	// states and the reason NoSource had to be a separate one: a player who sees a
	// percentage here is being told what the engine told us, not what we invented.
	//
	// ? NOT IN THE SENTENCE. This used to assert that the streaming status line
	// CONTAINS "%", and that stopped being true when the AAA pass moved the
	// percentage out of the sentence and into its own 22px readout - the change
	// documented at GNLoadingScreen.h:132-141 ("THE NUMBER LEFT THE SENTENCE") and
	// at GNLoadingScreen.cpp:516-521.
	//
	// The product is right and this expectation was stale: the streaming sentence
	// is now a bare gerund ("Loading" / "????????") precisely so the line has a
	// constant width, and the assertion that would have caught it going stale in
	// the other direction -
	// NightWithGrandpa.Loading.Widget.PercentIsTheOnlyNumber - PASSES, because the
	// sentences carry no digit in any state. Two assertions in this file disagreed
	// about whether the number was in the line; only one of them had been updated.
	//
	// So the rule is asserted where the number now lives, and the sentence is
	// asserted to be the digit-free thing the AAA pass made it. Both halves: a
	// number on the screen, and NOT a number in the line.
	const FString StreamingStatus = Streaming->GetStatusText().ToString();
	const FString StreamingPercent = Streaming->GetPercentText().ToString();
	AddInfo(FString::Printf(
			TEXT("loading: streaming sentence \"%s\", and the number beside it \"%s\""),
			*StreamingStatus, *StreamingPercent));
	TestFalse(FString::Printf(
			TEXT("the streaming status line carries no digit of its own (it reads "
				 "\"%s\") - the number moved to the 22px readout, and a line whose "
				 "width changed every tick was the reason"),
			*StreamingStatus),
		StreamingStatus.Contains(TEXT("%")));
	TestTrue(FString::Printf(
			TEXT("and the streaming number is the engine's own, read from the real "
				 "handle (it reads \"%s\")"),
			*StreamingPercent),
		!StreamingPercent.IsEmpty()
			&& StreamingPercent.Contains(TEXT("%"))
			&& Streaming->HasRealProgressSource());

	// And a screen constructed and then never asked to do anything: it is SAFE
	// (no crash, and it still knows which area it is on), and its tree arrives on
	// the first EnsureTree, which is the contract above. Both halves asserted,
	// because "safe" alone would be satisfied by a screen that renders nothing.
	UGNLoadingScreen* Idle = MakeCheckedScreen(*this);
	if (Idle == nullptr)
	{
		return false;
	}
	TestFalse(TEXT("and it still names its area before anything has been asked of it"),
		Idle->GetAreaText().IsEmpty());
	TestTrue(TEXT("and it self-heals on the public door when finally asked"),
		Idle->EnsureTree());
	TestEqual(TEXT("a screen that has never been driven still has a full tree once asked"),
		Idle->GetBuiltWidgetCount(), UGNLoadingScreen::LoadBearingWidgetCount);
	TestTrue(TEXT("and a full atmosphere"),
		Idle->GetAtmosphereWidgetCount() > 0);

	return true;
}

// ===========================================================================
// THE LAYOUT - the two properties a render cannot be asked about
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingLayoutSurvivesEveryViewport,
	"NightWithGrandpa.Loading.Widget.LayoutSurvivesEveryViewport",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

/*
 * WHY THIS IS A TEST AND NOT A LOOK. The AAA pass moved the type block to the
 * bottom-left and put a wash of light at the right edge, and the reason the
 * second half of that sentence matters is a contrast failure: light behind 46px
 * type raises the local background and the type stops clearing 4.5:1. That is
 * invisible to a field assertion and needs a render to see properly - but it IS
 * checkable as arithmetic, because both rectangles are computable. So the overlap
 * is computed and asserted here, and the render gate in Phase B confirms the
 * result looks right. The arithmetic catches the mistake; the render catches the
 * judgement.
 *
 * THE VIEWPORT SET IS THE TEST. Both of this screen's historical defects were
 * resolution-dependent, so a single viewport proves nothing.
 */

bool FGNLoadingLayoutSurvivesEveryViewport::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	for (const FViewportCase& Viewport : LayoutViewports)
	{
		const FGNLoadingRect Lockup = GNLoadingLockupRect(Viewport.Width, Viewport.Height);
		const FGNLoadingRect Pool = GNLoadingPoolRect(Viewport.Width, Viewport.Height);

		// THE LOCKUP IS ON SCREEN. A block whose top is above the viewport or
		// whose left is off it is the clipped-type defect AGENTS.md 4.1 records
		// against the calibration screen, and this screen would ship it if the
		// inset and the declared height ever disagreed.
		TestTrue(FString::Printf(
				TEXT("%s: the lockup's left edge is on screen (x=%.0f)"),
				Viewport.Label, Lockup.X),
			Lockup.X >= 0.0f);
		TestTrue(FString::Printf(
				TEXT("%s: the lockup's top edge is on screen (y=%.0f of %.0f)"),
				Viewport.Label, Lockup.Y, Viewport.Height),
			Lockup.Y >= 0.0f);
		TestTrue(FString::Printf(
				TEXT("%s: the lockup's bottom is inside the frame (y=%.0f of %.0f)"),
				Viewport.Label, Lockup.Y + Lockup.SizeY, Viewport.Height),
			(Lockup.Y + Lockup.SizeY) <= Viewport.Height);
		TestTrue(FString::Printf(
				TEXT("%s: the lockup does not run off the right (x=%.0f of %.0f)"),
				Viewport.Label, Lockup.X + Lockup.SizeX, Viewport.Width),
			(Lockup.X + Lockup.SizeX) <= Viewport.Width);

		// ⛔ AND THE TYPE NEVER SITS ON THE LIGHT. This is the assertion the whole
		// bottom-left/right-edge arrangement exists to make possible. Zero overlap
		// is required, not "small overlap": the type clears 4.5:1 against PURE
		// black and the pool is a wash at 1.9:1, so any overlap at all eats into
		// the measured ratio, and the margin is not known in advance because the
		// render test measures the RENDERED pixels rather than the authored
		// colour.
		TestEqual(FString::Printf(
				TEXT("%s: the light pool never overlaps the type (overlap area %.1f)"),
				Viewport.Label, Lockup.OverlapArea(Pool)),
			Lockup.OverlapArea(Pool), 0.0f);

		// The pool is on screen too, which is a different question from the pool
		// being off screen. A light that has slid out of frame is a light that
		// contributes nothing.
		TestTrue(FString::Printf(
				TEXT("%s: the pool is inside the frame (x=%.0f..%.0f of %.0f)"),
				Viewport.Label, Pool.X, Pool.X + Pool.SizeX, Viewport.Width),
			Pool.X >= 0.0f && (Pool.X + Pool.SizeX) <= Viewport.Width);
		TestTrue(FString::Printf(
				TEXT("%s: the pool is inside the frame vertically (y=%.0f..%.0f of %.0f)"),
				Viewport.Label, Pool.Y, Pool.Y + Pool.SizeY, Viewport.Height),
			Pool.Y >= 0.0f && (Pool.Y + Pool.SizeY) <= Viewport.Height);
	}

	// THE MINIMUM WIDTH IS REAL, not a number copied from the widest test case.
	// It is the sum the function computes, and asserting it against the set above
	// is what stops a future column-width change from quietly making the overlap
	// assertion pass on 1920 and fail on 1280 with nobody noticing until a
	// player at 1280 sees it.
	// ⛔ THE DECLARED HEIGHT MUST COVER THE SUM OF THE ROWS. Asserted as a three-way
	// check rather than one, because any single pair of these can agree while the
	// screen is wrong:
	//   1. the rows as the PRODUCT composes them, summed;
	//   2. the number the production function reports;
	//   3. the margin between them.
	// If a row's font grows, (1) rises and (3) shrinks, and the screen clips.
	//
	// ? (1) IS NOW "AT MOST", NOT "EQUAL TO", AND THAT IS NOT A LOOSENING.
	//
	// It said `SummedHeight == ExpectedLockupHeight`, which is only the right
	// relationship while the declared height IS the row sum with nothing spare -
	// and it caught the change that gave the lockup real headroom, by failing on
	// 174 against 210 exactly as it is designed to. Equality is the degenerate
	// case of the property that actually matters, which is the CLIPPING one:
	// the declared clip size has to be AT LEAST the sum of what is inside it.
	// Asserting equality instead would have forced the product to keep zero
	// headroom to keep a test happy - which is precisely how a test starts
	// dictating a design it is supposed to be checking.
	//
	// So (1) is now the clipping property in the strictest form that still
	// holds, (3) below is the margin, and between them a row growing past the
	// declared height is caught by (1) while a margin quietly eaten away is
	// caught by (3). Equality is not lost; it is the boundary both of them now
	// measure from, and the failure message prints all three numbers.
	//
	// ⛔ (1) IS READ FROM THE PRODUCT (RV21-3). AssertComposedLockupRows checks
	// every row against the expected table above AND returns the composed sum, so
	// the number below moves when GNLoadingScreen.cpp's row table moves. Before
	// this it was a test-side restatement, and a product font/gap change left it
	// frozen while the real block grew.
	const float SummedHeight = AssertComposedLockupRows(*this);
	AddInfo(FString::Printf(
			TEXT("loading: the lockup's declared height is %.0f px, composed by the "
				 "product from %d rows as %.0f px (a slot whose clip size is too "
				 "small removes the PERCENTAGE row first, and a missing number is a "
				 "false green)"),
			GNLoadingLockupRect(1920.0f, 1080.0f).SizeY,
			GNLoadingLockupRows().Num(),
			SummedHeight));
	TestTrue(FString::Printf(
			TEXT("the rows fit inside the declared height rather than exceeding it "
				 "(rows %.0f, declared %.0f) - this is the clipping property, and it "
				 "is what fails the moment a row grows"),
			SummedHeight,
			GNLoadingScreenTestsPrivate::ExpectedLockupHeight),
		SummedHeight
			<= GNLoadingScreenTestsPrivate::ExpectedLockupHeight);
	TestEqual(TEXT("and the production function reports that same declared height"),
		GNLoadingLockupRect(1920.0f, 1080.0f).SizeY,
		GNLoadingScreenTestsPrivate::ExpectedLockupHeight);
	// ⛔ AND THE DECLARED HEIGHT EXCEEDS THE ROW SUM, which is the assertion that was
	// failing and the one the comment above says the whole thing rests on. It is
	// kept STRICT, not loosened: the two numbers above are compared for EQUALITY
	// because the .cpp's constant is supposed to be this number, and compared for
	// INEQUALITY here because this number is supposed to be BIGGER than the rows.
	// Reading those as a contradiction is the mistake - they are two different
	// relationships to the same row sum, and only having both means a change that
	// raises the sum and a change that raises the constant are separately visible.
	//
	// The old comment here claimed "this leaves 20% headroom" while the values
	// were 174 and 174. That was a claim about a number that did not exist. It
	// exists now, and the measured figure is reported rather than asserted as a
	// round number - a "20%" in a comment cannot fail, and this can.
	AddInfo(FString::Printf(
			TEXT("loading: declared %.0f px against a row sum of %.0f px, so %.1f%% "
				 "of headroom"),
			GNLoadingScreenTestsPrivate::ExpectedLockupHeight,
			SummedHeight,
			100.0 * (GNLoadingScreenTestsPrivate::ExpectedLockupHeight
				- SummedHeight)
				/ SummedHeight));
	TestTrue(FString::Printf(
			TEXT("the declared height EXCEEDS the row sum rather than matching it "
				 "(%.0f vs %.0f) - an exact fit clips the last row the moment a font "
				 "renders taller than its point size"),
			GNLoadingScreenTestsPrivate::ExpectedLockupHeight,
			SummedHeight),
		GNLoadingScreenTestsPrivate::ExpectedLockupHeight
			> SummedHeight);
	// ? AND NOT BY A TOKEN. "Greater" alone would be satisfied by one pixel, and
	// one pixel of slack is the same bet as none once a font metric moves. The
	// figure the .cpp comment names is 26.4% (46px over the 174px row sum), so
	// 15% is the floor asserted here - derived from the claim, not invented to
	// make the current number pass.
	TestTrue(FString::Printf(
			TEXT("and the headroom is a real margin rather than a rounding error "
				 "(%.0f vs %.0f, needs at least 15%%)"),
			GNLoadingScreenTestsPrivate::ExpectedLockupHeight,
			SummedHeight),
		(GNLoadingScreenTestsPrivate::ExpectedLockupHeight
			- SummedHeight)
			>= 0.15f * SummedHeight);

	const float Minimum = GNLoadingMinimumViewportWidth();
	TestTrue(FString::Printf(
			TEXT("the narrowest viewport in the set is at or above the documented "
				 "minimum (%.0f vs %.0f)"),
			GNLoadingScreenTestsPrivate::LayoutViewports[0].Width, Minimum),
		GNLoadingScreenTestsPrivate::LayoutViewports[0].Width >= Minimum);
	// The minimum is REPORTED from the production function rather than
	// recomputed here - see the namespace comment. A test that re-added the
	// insets would be a second copy of the layout that could drift from the
	// first, and the whole value of this test is that it checks the REAL numbers.
	const FGNLoadingRect MinLockup = GNLoadingLockupRect(Minimum, 1080.0f);
	const FGNLoadingRect MinPool = GNLoadingPoolRect(Minimum, 1080.0f);
	AddInfo(FString::Printf(
			TEXT("the layout's minimum supported width is %.0f px; at exactly that "
				 "width the lockup ends at %.0f and the pool starts at %.0f"),
			Minimum,
			MinLockup.X + MinLockup.SizeX, MinPool.X));
	// AT the minimum they touch exactly, which is the arithmetic the minimum is
	// derived from - asserted so the number cannot drift from the geometry.
	TestEqual(TEXT("at the documented minimum the lockup and the pool just touch"),
		MinLockup.X + MinLockup.SizeX, MinPool.X);

	// Below the minimum, the function is HONEST rather than clipped: the overlap
	// becomes positive and the assertion above would fail. That is asserted too,
	// because a layout that silently returned a wrong rect on a narrow viewport
	// would make the whole test pass for the wrong reason.
	FGNLoadingRect const NarrowLockup = GNLoadingLockupRect(Minimum - 200.0f, 720.0f);
	FGNLoadingRect const NarrowPool = GNLoadingPoolRect(Minimum - 200.0f, 720.0f);
	TestTrue(TEXT("a viewport below the documented minimum really does collide, so "
				  "the minimum is a claim and not a decoration"),
		NarrowLockup.OverlapArea(NarrowPool) > 0.0f);

	return true;
}

// ===========================================================================
// REDUCED MOTION - a switch that is actually a switch
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingReducedMotionStopsTheAtmosphere,
	"NightWithGrandpa.Loading.Widget.ReducedMotionStopsTheAtmosphere",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

/*
 * WHY THIS NEEDS A TEST. "Supports reduced motion" is the easiest thing in a
* settings screen to claim and the easiest to fake: a flag that is stored, is
 * reported back correctly, and changes nothing visible. The settings row would
 * be green and the rain would still fall. So the assertion is not that the
 * getter round-trips - it is that the CLOCK STOPS, and that the progress number
 * is identical either way, because a motion switch that also affected progress
 * would be a correctness bug, not an accessibility one.
 */

bool FGNLoadingReducedMotionStopsTheAtmosphere::RunTest(const FString& Parameters)
{
	// MakeCheckedScreen is a private-namespace helper.
	using namespace GNLoadingScreenTestsPrivate;

	UGNLoadingScreen* const Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// The screen's own flag, which is the half a settings row would bind. The
	// cvar is process-global and asserting it would require setting and clearing
	// a global around other tests, so it is read and reported rather than driven.
	const bool bDefaultReduced = Screen->GetReducedMotion();
	AddInfo(FString::Printf(
			TEXT("loading: the screen's reduced-motion flag defaults to %s; "
				 "the cvar is a separate process-global this test does not write"),
			bDefaultReduced ? TEXT("true") : TEXT("false")));
	TestEqual(TEXT("reduced motion is off by default, because a still loading "
				   "screen is not this project's aesthetic"),
		bDefaultReduced, false);

	// The flag round-trips, and IsAtmosphereAnimated is derived from it rather
	// than being a second stored value that could disagree.
	Screen->SetReducedMotion(true);
	TestTrue(TEXT("the flag round-trips"), Screen->GetReducedMotion());
	TestFalse(TEXT("and the atmosphere stops when the flag is set"),
		Screen->IsAtmosphereAnimated());

	Screen->SetReducedMotion(false);
	TestFalse(TEXT("and the flag clears"), Screen->GetReducedMotion());
	TestTrue(TEXT("and the atmosphere resumes - unless the cvar says otherwise"),
		Screen->IsAtmosphereAnimated());

	// ⛔ THE CLOCK, AND WHY THE ASSERTION BELOW IS NOT CIRCULAR.
	//
	// Read this before concluding that advancing two screens identically and
	// finding equal phases proves nothing. It proves the OPPOSITE of what a first
	// reading suggests, and it is asserted rather than left implicit because a
	// future edit could quietly break it.
	//
	// AdvanceAtmosphere is deliberately CLOCK-ONLY: it does not consult the motion
	// switch, so the two phases come out equal. The right shape of a reduced-motion
	// switch is that the clock keeps running while the WIDGETS stop being written
	// and are collapsed - because a clock that stops while a screen is up means
	// turning reduced motion OFF later resumes the rain from wherever it froze,
	// which is a visible jump. If a well-meaning edit made the clock respect the
	// switch, THIS assertion fails and says why.
	//
	// The switch itself is proved by the IsAtmosphereAnimated comparison at the end
	// of this block, and by the collapse in ApplyAtmosphere - which the render gate
	// is the only thing that can see, and which is why that capture is on the Phase
	// B list twice: once with motion on, once with motion off.
	UGNLoadingScreen* const Normal = MakeCheckedScreen(*this);
	if (Normal == nullptr)
	{
		return false;
	}
	UGNLoadingScreen* const Reduced = MakeCheckedScreen(*this);
	if (Reduced == nullptr)
	{
		return false;
	}
	// ? BOTH ARE BUILT BEFORE ANYTHING IS ASKED OF THEM. SetReducedMotion calls
	// ApplyAtmosphere, and ApplyAtmosphere early-returns when RainSlots is empty
	// (GNLoadingScreen.cpp:1811) - so on a screen that was never built, the switch
	// would silently do nothing and every claim below about reduced motion would
	// be a claim about a screen with no rain in it. This is the same
	// construction-contract trap the end of this test used to fall into; here it
	// is walked around on purpose and said out loud.
	TestTrue(TEXT("the motion-on screen builds its tree before the clock comparison"),
		Normal->EnsureTree());
	TestTrue(TEXT("and so does the reduced one"),
		Reduced->EnsureTree());
	Reduced->SetReducedMotion(true);

	const float NormalStart = Normal->GetAtmospherePhase();
	const float ReducedStart = Reduced->GetAtmospherePhase();
	TestEqual(TEXT("both start at the same phase, so the comparison is fair"),
		NormalStart, ReducedStart);

	for (int32 Step = 0; Step < 10; ++Step)
	{
		Normal->AdvanceAtmosphere(0.5f);
		Reduced->AdvanceAtmosphere(0.5f);
	}

	// ⚠ TestTrue WITH A TOLERANCE, NOT TestEqual ON FLOATS. ⛔ THE OLD COMMENT
	// HERE WAS WRONG TWICE (RV21-13): it said "five additions" over a loop that
	// adds 0.5f TEN times, and it justified the tolerance with a rounding error
	// that cannot occur - 0.5 is 2^-1 and every partial sum of it from 0.0 is
	// exactly representable, so ten additions land on exactly 5.0f on any IEEE
	// machine. The tolerance is still the right form, for the reason that
	// survives: the clock is a float accumulator, the deltas are free to become
	// non-power-of-two later (a variable frame delta is the obvious next step),
	// and 1e-3 is far tighter than the property being checked - this is a clock,
	// and sub-millisecond drift is meaningless.
	TestTrue(FString::Printf(
			TEXT("the atmosphere clock advanced (got %.6f, want %.6f)"),
			Normal->GetAtmospherePhase(), NormalStart + 5.0f),
		FMath::IsNearlyEqual(Normal->GetAtmospherePhase(),
			NormalStart + 5.0f, 1e-3f));
	TestTrue(FString::Printf(
			TEXT("and the reduced one advanced by the same amount, because the CLOCK "
				 "still runs (got %.6f, want %.6f)"),
			Reduced->GetAtmospherePhase(), NormalStart + 5.0f),
		FMath::IsNearlyEqual(Reduced->GetAtmospherePhase(),
			NormalStart + 5.0f, 1e-3f));
	TestTrue(FString::Printf(
			TEXT("and IsAtmosphereAnimated is still the difference between them "
				 "(normal=%s, reduced=%s)"),
			Normal->IsAtmosphereAnimated() ? TEXT("true") : TEXT("false"),
			Reduced->IsAtmosphereAnimated() ? TEXT("true") : TEXT("false")),
		Normal->IsAtmosphereAnimated() != Reduced->IsAtmosphereAnimated());

	// ⛔ AND THE PROGRESS IS IDENTICAL IN BOTH MODES. A motion switch that changed
	// a number would be a correctness bug wearing an accessibility label. Both
	// screens are driven with the same progress writes and the values must match.
	Normal->ApplyReportedProgress(0.42f);
	Reduced->ApplyReportedProgress(0.42f);
	TestEqual(TEXT("reduced motion does not change the reported progress"),
		Reduced->GetReportedProgress(), Normal->GetReportedProgress());
	TestEqual(TEXT("nor the state"),
		Reduced->GetProgressState(), Normal->GetProgressState());

	// A negative delta cannot run the atmosphere clock backwards, for the same
	// reason the dwell clock is guarded: a clock that runs backwards produces a
	// different image for the same wall time, and the render gate compares
	// images.
	const float Before = Screen->GetAtmospherePhase();
	Screen->AdvanceAtmosphere(-5.0f);
	TestEqual(TEXT("a negative delta cannot rewind the atmosphere clock"),
		Screen->GetAtmospherePhase(), Before);

	// And the atmosphere's widgets EXIST while reduced. The switch hides the
	// rain rather than deleting it, which is the difference between a screen that
	// looks still and a screen that loses its atmosphere - asserted so that
	// "reduced motion" cannot quietly become "no atmosphere ever".
	//
	// ? AND IT HAD TO ASK FOR THE TREE FIRST, because it never had one.
	//
	// Screen came from MakeCheckedScreen, which is NewObject and nothing else,
	// and the header's construction contract (GNLoadingScreen.h:112-115) is
	// explicit: GetBuiltWidgetCount() is 0 and stays 0 until EnsureTree(),
	// BeginLoadForArea() or AdvancePhase() is called. The atmosphere lives inside
	// the tree, so GetAtmosphereWidgetCount() on this object was 0 - and the
	// assertion was failing for a reason that had nothing to do with reduced
	// motion. It was not a product bug and not a reduced-motion bug; it was a
	// screen that had not been built.
	//
	// Which is itself worth asserting, because the trap it fell into is the one
	// this file's header is about: a screen reports itself perfectly healthy with
	// nothing in it, and "reduced motion removes the atmosphere" and "nobody ever
	// asked this screen to build" look identical from the outside.
	TestTrue(TEXT("a screen built with nothing asked of it really has no tree yet, "
				  "which is why the atmosphere count had to be asked for after "
				  "EnsureTree and not before"),
		Screen->GetBuiltWidgetCount() == 0);
	TestTrue(TEXT("and it builds one on demand"),
		Screen->EnsureTree());
	TestEqual(TEXT("with the full load-bearing set once it has"),
		Screen->GetBuiltWidgetCount(), UGNLoadingScreen::LoadBearingWidgetCount);

	const int32 ReducedAtmosphere = Screen->GetAtmosphereWidgetCount();
	AddInfo(FString::Printf(
			TEXT("loading: %d atmosphere widgets exist while reduced motion is on"),
			ReducedAtmosphere));
	TestTrue(TEXT("reduced motion hides the atmosphere rather than removing it"),
		ReducedAtmosphere > 0);

	// ? AND "HIDES, NOT REMOVES" IS ACTUALLY THE CLAIM BEING MADE, so it is now
	// measured rather than inferred from a non-zero count. A switch that deleted
	// the widgets would have satisfied the assertion above on the FIRST call and
	// produced zero on the second; switching off and back on is what separates
	// the two, and nothing in the file did it before.
	const int32 NormalAtmosphere = Normal->GetAtmosphereWidgetCount();
	TestEqual(TEXT("and the two screens build the same atmosphere, so the motion "
				   "switch is not what creates it"),
		ReducedAtmosphere, NormalAtmosphere);
	Screen->SetReducedMotion(false);
	TestEqual(TEXT("turning reduced motion off leaves the atmosphere widgets in "
				   "place - hidden is not deleted, and a switch that destroyed "
				   "them would give a second screen with no atmosphere at all"),
		Screen->GetAtmosphereWidgetCount(), ReducedAtmosphere);
	Screen->SetReducedMotion(true);
	TestEqual(TEXT("and turning it back on finds them still there"),
		Screen->GetAtmosphereWidgetCount(), ReducedAtmosphere);

	return true;
}

// ===========================================================================
// THE RENDER GATE - the only check that can see the screen
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingScreenRendersWithMeasuredContrast,
	"NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast",
	// NonNullRHI is LOAD-BEARING: under -nullrhi the engine does not list this
	// test at all (FAutomationTestFramework::GetValidTestNames, AutomationTest.cpp:
	// 841-846 strips the flag from the feature mask when nullrhi is on the command
	// line, and :867-871 omits any test that asked for it), so it cannot be
	// counted as a pass it did not earn. See RenderUnavailable below for the
	// tripwire that stands behind the flag.
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter
		| EAutomationTestFlags::NonNullRHI)

bool FGNLoadingScreenRendersWithMeasuredContrast::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	if (!CanRenderHere())
	{
		return RenderUnavailable(*this,
			TEXT("the loading screen's rendered rows and every contrast figure"));
	}

	// ⚠ THE LANGUAGE IS SET EXPLICITLY for the same reason every other test in
	// this file sets it: GetAreaText resolves through GNMenuLoc's process-global
	// override, and the project's default language is Russian. A render gate that
	// silently rendered whichever language the last test left behind would produce
	// two different PNGs for the same screen, and a diff between them would read
	// as "the layout moved" when nothing moved at all.
	// The scope object clears the override on the way out, so this test cannot
	// change the answer for the ones after it.
	FScopedLanguageOverride English(EGNMenuLanguage::English);

	UGNLoadingScreen* Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// Rendered in its DEFAULT state on purpose: no source, no number, empty track.
	// That is the state that proves the screen refuses to invent a percentage, and
	// it is what a player would see if this were ever shown without a load behind
	// it. A render of a hand-forced 60% would have shown the bar working and proved
	// nothing about the honesty rules, which are the part that matters.
	//
	// ⛔ AND THE ATMOSPHERE IS ADVANCED TO A KNOWN PHASE FIRST. The rain's position
	// is a pure function of (phase, per-streak speed), so pinning the phase makes
	// the PNG byte-reproducible - which is what lets a later capture be compared
	// against this one as a regression check rather than admired as a picture.
	// Left at whatever the tick happened to do, two captures of the same state
	// would differ and "the render changed" would mean nothing.
	Screen->AdvanceAtmosphere(2.5f);
	Screen->AdvanceDwell(0.0f);

	TArray<FColor> Pixels;
	if (!RenderToPng(Screen, TEXT("gn_loading_screen.png"), Pixels))
	{
		AddError(TEXT("the loading screen could not be rendered to a PNG"));
		return false;
	}

	// --- It drew something. A blank screen is 0 light pixels; a backdrop-only
	// screen with no type on it is also nearly 0, because the backdrop is dark by
	// design. So the requirement is light pixels AND a covered frame.
	int32 Opaque = 0;
	int32 Light = 0;
	for (const FColor& C : Pixels)
	{
		if (C.A > 8)
		{
			++Opaque;
		}
		if (C.R > 90 && C.G > 90 && C.B > 90)
		{
			++Light;
		}
	}
	const float LightPct = 100.0f * Light / (DrawW * DrawH);
	AddInfo(FString::Printf(
		TEXT("loading: %d opaque of %d px (%.1f%%), %d light px (%.2f%%). PNG at %s"),
		Opaque, DrawW * DrawH, 100.0f * Opaque / (DrawW * DrawH), Light, LightPct,
		*(FPaths::ProjectSavedDir() / TEXT("shots") / TEXT("gn_loading_screen.png"))));

	// ⛔ "TYPE ON SCREEN" IS ASSERTED BELOW, ON LUMINANCE CLUSTERS THAT CLEAR WCAG
	// AA - not here on `Light > 0` (RV21-10). Light counts any pixel with R, G and
	// B all above 90, and the empty bar track (sRGB ~94/99/104) plus the pool
	// centre satisfy that on a screen with no type at all. The count stays as a
	// diagnostic in the AddInfo above.
	TestTrue(TEXT("the loading screen backdrop covers the frame"),
		Opaque > (DrawW * DrawH) / 2);

	// --- The measured contrast, from the pixels that were rendered.
	//
	// The light pool's rect comes from the PRODUCT (GNLoadingPoolRect - the same
	// function the screen lays its rings out with), never from a coordinate typed
	// here. Inflated by 2 px so the pool's own edge antialias belongs to the pool
	// and does not read as an outlying faint element.
	const FGNLoadingRect PoolRect = GNLoadingPoolRect(
		static_cast<float>(DrawW), static_cast<float>(DrawH));
	FGNLoadingRect PoolExemptRect = PoolRect;
	PoolExemptRect.X -= 2.0f;
	PoolExemptRect.Y -= 2.0f;
	PoolExemptRect.SizeX += 4.0f;
	PoolExemptRect.SizeY += 4.0f;

	TArray<FCluster> Clusters;
	float BackdropLum = 0.0f;
	MeasureContrast(Pixels, Clusters, BackdropLum, PoolExemptRect);

	AddInfo(FString::Printf(
		TEXT("MEASURED backdrop relative luminance = %.5f (sRGB 8-bit of what reached "
			 "the read-back), clusters >= 0.05%% of frame:"),
		BackdropLum));

	// Every cluster is printed, not just the ones that pass, so the report's
	// figures are the whole measurement and not a curated subset.
	float BestContrast = 0.0f;
	// MAX_flt, not FMath::BigNumber: the latter is not a member of FMath in 5.8
	// and costs a compile error rather than a silent wrong sentinel.
	float WorstContrast = MAX_flt;
	int32 Significant = 0;

	// ⛔ THE POOL IS LOCATED BY ITS OWN RECT, NOT BY A COLOUR BAND (RV21-1) AND
	// NOT BY SIZE ALONE (2026-12-07).
	//
	// GNLoadingPrivate::Pool is authored deliberately BELOW the 3:1 non-text floor
	// - a wash of light has no edge to read, and brightening it to clear the
	// floor would turn it into a visible slab and destroy the effect it exists to
	// create. So the contrast test cannot treat it like every other non-text
	// element, and it does not.
	//
	// It used to locate it by a luminance BAND, 1.5..7.5, on the theory that only
	// the pool lived there. The band's justification was the PRE-DIMMING palette
	// (1-(1-0.045)^7 = 6.6:1 at the centre); the live pool measures 2.44:1, and
	// the band swallowed everything else in that range as well. A new 2.0:1
	// decorative rule of >=461 px would have been excluded from WorstContrast,
	// folded into the pool's peak, and the screen would have stayed green with the
	// exact element the 3:1 floor exists to catch - while the comment two
	// paragraphs down claimed it could not hide.
	//
	// The rule that replaced the band ("exactly ONE significant sub-floor cluster,
	// >= 50,000 px") was written against a FLAT pool: with alpha 1.0 the whole
	// wash was one RGB value and therefore one cluster. The pool is no longer
	// flat - since 2026-12-06 it is seven coverage steps, which necessarily land
	// in several luminance buckets, so a CORRECT render produces three sub-floor
	// clusters and the one-cluster rule was red on a correct frame
	// (testrun_rhi_w9_rhi.log:7993-8008: 28,842 px at 1.72:1, 39,560 at 1.48,
	// 55,068 at 1.23). "One cluster" was a property of the flat render, not of
	// the design.
	//
	// What replaces it is spatial and total, measured against the product's own
	// rect (GNLoadingPoolRect - no coordinate is restated here):
	//   (a) the pool's PEAK, sampled inside that rect, stays under the 3:1
	//       non-text floor - brightening it into a slab fails;
	//   (b) it is drawn and it is pool-sized: at least 50,000 px inside the rect
	//       are above the backdrop and below the floor (the rect is 340x460 =
	//       156,400 authored px, so a stray smear cannot meet this);
	//   (c) NO significant sub-floor cluster lies ENTIRELY OUTSIDE the rect - a
	//       faint rule, divider or icon added tomorrow is one, and fails.
	// The significance floor stays 0.05% of the frame, so antialiasing strays
	// cannot become clusters, and every significant cluster at or above 3:1 still
	// feeds WorstContrast below.
	constexpr int32 PoolMinimumPixels = 50000;
	int32 SubFloorOutsideClusters = 0;
	int32 SubFloorOutsidePixels = 0;
	float SubFloorPeakContrast = 0.0f;
	int32 TextClusterPixels = 0;

	for (const FCluster& Cluster : Clusters)
	{
		if (Cluster.TotalCount < (DrawW * DrawH) / 2000)
		{
			continue;
		}
		++Significant;
		BestContrast = FMath::Max(BestContrast, Cluster.Contrast);
		AddInfo(FString::Printf(
				TEXT("  cluster %d px (%d outside GNLoadingPoolRect), peak luminance %.5f, "
					 "CONTRAST %.2f:1"),
				Cluster.TotalCount, Cluster.OutsideExemptCount,
				Cluster.PeakLuminance, Cluster.Contrast));

		// A text cluster is one that clears WCAG AA. Counted here rather than
		// inferred from the raw bright-pixel count, because "type is on screen" is
		// a claim about TEXT and the old `Light > 0` was satisfied by the empty bar
		// track and the pool alone (RV21-10).
		if (Cluster.Contrast >= 4.5f)
		{
			TextClusterPixels += Cluster.TotalCount;
		}

		// WorstContrast is deliberately NOT latched before the floor test: the pool
		// is a legitimate significant element with its own budget, and latching it
		// here made the 3:1 assertion fail on the very element this file says must
		// stay under it.
		if (Cluster.Contrast < 3.0f)
		{
			SubFloorPeakContrast = FMath::Max(SubFloorPeakContrast, Cluster.Contrast);
			if (Cluster.OutsideExemptCount == Cluster.TotalCount)
			{
				++SubFloorOutsideClusters;
				SubFloorOutsidePixels = FMath::Max(SubFloorOutsidePixels, Cluster.TotalCount);
			}
			continue;
		}
		WorstContrast = FMath::Min(WorstContrast, Cluster.Contrast);
	}

	// The pool's own pixels, walked inside its rect: the peak contrast (where the
	// pool is BRIGHTEST) and how much of the rect is actually drawn below the
	// floor. The walk keeps only WARM pixels (R >= G >= B). The pool is authored
	// sodium-warm and the rain is authored cool, so a streak crossing the pool's
	// rect cannot be mistaken for the pool's own brightness - this is the same
	// kind of guard as the cool-grey guard the rain assertion below uses, in the
	// opposite direction.
	int32 PoolDrawnSubFloorPixels = 0;
	float PoolPeakContrast = 0.0f;
	float PoolOuterBandContrast = 0.0f;
	for (int32 Y = 0; Y < DrawH; ++Y)
	{
		for (int32 X = 0; X < DrawW; ++X)
		{
			if (static_cast<float>(X) < PoolExemptRect.X
				|| static_cast<float>(X) >= PoolExemptRect.X + PoolExemptRect.SizeX
				|| static_cast<float>(Y) < PoolExemptRect.Y
				|| static_cast<float>(Y) >= PoolExemptRect.Y + PoolExemptRect.SizeY)
			{
				continue;
			}
			const FColor& C = Pixels[Y * DrawW + X];
			if (C.A <= 8 || C.R < C.G || C.G < C.B)
			{
				continue;
			}
			const float L = RelativeLuminance(C);
			if (L <= BackdropLum)
			{
				continue;   // not drawn: the backdrop itself
			}
			const float Ratio = ContrastRatio(L, BackdropLum);
			PoolPeakContrast = FMath::Max(PoolPeakContrast, Ratio);
			if (Ratio < 3.0f)
			{
				++PoolDrawnSubFloorPixels;
			}
			// The outermost ring alone lives in the first 22 px of the rect (the
			// rings are right-anchored and shrink inward), so this band is the
			// falloff's other end.
			if (static_cast<float>(X) < PoolRect.X + 22.0f)
			{
				PoolOuterBandContrast = FMath::Max(PoolOuterBandContrast, Ratio);
			}
		}
	}

	// The pool's declared brightness, measured. ⛔ If the centre contrast is not
	// asserted, the declaration comment in GNLoadingScreen.cpp is free to drift
	// from the frame again - which is exactly how it came to claim 2.44:1 while
	// the render measured 1.72:1. The floor is 2.40 rather than the comment's
	// 2.44 so the assertion holds the DESIGN BAND (a wash that is visible but
	// under the 3:1 slab threshold) instead of pinning a number to two decimals
	// that a legitimate art tweak would have to chase.
	AddInfo(FString::Printf(
			TEXT("loading: pool peak %.2f:1 inside GNLoadingPoolRect (asked for >= 2.40:1 "
				 "and < 3.00:1), outermost ring %.2f:1, %d px drawn below 3:1 inside the "
				 "rect of %d"),
			PoolPeakContrast, PoolOuterBandContrast, PoolDrawnSubFloorPixels,
			PoolMinimumPixels));

	// (a) under the floor, sampled on the pool itself.
	TestTrue(FString::Printf(
			TEXT("the light pool stays under the 3:1 non-text floor even at its brightest "
				 "point - measured %.2f:1 inside GNLoadingPoolRect, floor 3.00:1 (it is a "
				 "wash, not a slab)"),
			PoolPeakContrast),
		PoolPeakContrast < 3.0f);

	// (b) drawn, and pool-sized.
	TestTrue(FString::Printf(
			TEXT("the light pool is drawn and pool-sized - %d px above the backdrop and "
				 "below the 3:1 floor inside GNLoadingPoolRect, need %d of the rect's "
				 "156400 authored px. Zero means it silently failed to render, which the "
				 "cluster assertions above cannot see on their own"),
			PoolDrawnSubFloorPixels, PoolMinimumPixels),
		PoolDrawnSubFloorPixels >= PoolMinimumPixels);

	// (c) nothing else is faint.
	TestTrue(FString::Printf(
			TEXT("nothing else on the screen is faint - %d significant sub-floor "
				 "cluster(s) lie entirely OUTSIDE GNLoadingPoolRect (largest %d px, "
				 "sub-floor peak %.2f:1), need 0. A faint rule, divider or icon added "
				 "tomorrow is one; the pool's own sub-floor clusters are inside the rect "
				 "by construction"),
			SubFloorOutsideClusters, SubFloorOutsidePixels, SubFloorPeakContrast),
		SubFloorOutsideClusters == 0);

	// And the pool's own declared brightness, so the comment cannot lie again.
	TestTrue(FString::Printf(
			TEXT("the light pool is bright enough to be seen as a wash - %.2f:1 at its "
				 "brightest point inside its rect, need 2.40:1 (and under the 3.00:1 slab "
				 "threshold). This is the number GNLoadingScreen.cpp's pool comment "
				 "quotes; the old colour measured 1.72:1 there while the comment claimed "
				 "2.44:1"),
			PoolPeakContrast),
		PoolPeakContrast >= 2.40f);

	// ⛔ AND TYPE, MEASURED AS TYPE (RV21-10). The old assertion was `Light > 0`,
	// where Light counted any pixel with R, G and B all above 90 - pixels the
	// empty bar track (sRGB ~94/99/104) and the pool centre supply on a screen
	// with no type at all (10,939 counted vs ~7,654 in real text clusters in
	// testrun_w91e_rhi.log:6872-6875). A text cluster here is a significant
	// luminance population that clears WCAG AA 4.5:1 against the backdrop; 2,000
	// px is below the measured text coverage and above anything a single glyph or
	// the ruled/track elements can reach.
	TestTrue(FString::Printf(
			TEXT("the screen draws real type, not just bright non-text elements "
				 "(%d px in clusters clearing 4.5:1, need 2000)"),
			TextClusterPixels),
		TextClusterPixels >= 2000);

	// The screen is built out of text (>= 4.5:1, WCAG AA) and four non-text
	// elements - the rule, the empty bar track and the three depths of rain
	// (>= 3:1, WCAG 1.4.11). The palette in GNLoadingScreen.cpp is authored to
	// clear both, and this is what checks the AUTHORED values against the RENDERED
	// ones rather than trusting that they agree.
	//
	// ⛔ THE HERO, NOT THE TITLE. This assertion used to name the title as the
	// brightest element, and that was true when the game name was the 40px
	// headline. The AAA pass inverted the hierarchy - the area is now 46px and the
	// game name is a 13px overline - so "the title" is no longer the claim this
	// test is making. It is now the AREA, and the message says so, because a
	// failure message that names the wrong element sends whoever reads it looking
	// in the wrong place.
	TestTrue(FString::Printf(
			TEXT("the brightest element (the hero area name) clears WCAG AA 4.5:1 - "
				 "measured %.2f:1"),
			BestContrast),
		BestContrast >= 4.5f);

	// ⛔ AND MORE ELEMENTS THAN BEFORE, on purpose. The old floor was three, which
	// the centred five-widget screen met. The screen now has six load-bearing
	// widgets plus three depths of rain and a rule, and it should have enough
	// DISTINCT luminances to read as a designed screen. The number is raised to
	// five rather than left at three because the previous floor was satisfiable by
	// a screen with a title, a bar and a backdrop - which is the screen the AAA
	// pass replaced, and a floor that passes for it is not measuring anything.
	TestTrue(FString::Printf(
			TEXT("the screen has enough distinct elements to be a designed screen, "
				 "not a backdrop with one line on it (got %d significant clusters, "
				 "need 5)"),
			Significant),
		Significant >= 5);

	if (Significant > 0)
	{
		TestTrue(FString::Printf(
				TEXT("every significant element clears the 3:1 non-text floor - worst "
					 "measured %.2f:1"),
				WorstContrast),
			WorstContrast >= 3.0f);
	}
	else
	{
		// Not a silent pass: five clusters is asserted above, so reaching here
		// means the frame is flat, which is a real failure and is reported as one.
		AddError(TEXT("no significant luminance clusters were found - the frame is flat"));
	}

	// --- AND THE ATMOSPHERE IS VISIBLE, which the pixel counts above cannot tell.
	//
	// ⛔ A SCREEN THAT "PASSES" WITH NO RAIN ON IT IS A FALSE GREEN, and it is the
	// most likely Phase B failure of this whole pass: the rain is fifteen 1px
	// streaks, each 26-74px long, for roughly 8,400 px of a 921,600 px frame -
	// 0.9%. If a canvas slot silently refused its position, or the reduced-motion
	// path collapsed every streak, or the deterministic generator produced
	// degenerate values, the frame would lose 0.9% of its pixels and the contrast
	// assertions above would not notice AT ALL.
	//
	// ⛔ AND THE OLD BAND (sRGB 75..140) NEVER CONTAINED THE RAIN. This camera
	// applies the renderer's gamma lift ON TOP of the sRGB encode - the menu
	// render test measured and corrected the same transfer in its own file - so
	// the rain's three authored depths render as (160,164,170) / (174,179,185) /
	// (190,194,200) through THIS camera, not as the 89/109/127 a single sRGB
	// encode predicts. The old band was filled by the light pool and by text
	// antialias instead: the w9 RHI run counted 1,462 px in it and ZERO above row
	// 396 (testrun_rhi_w9_rhi.log:8005-8010), i.e. the assertion passed on
	// pixels that were not rain and would have stayed green with every streak
	// deleted.
	//
	// So the rain is counted in its three MEASURED depth windows, in the rows
	// ABOVE THE POOL's own rect (GNLoadingPoolRect - a product boundary, not a
	// typed row): the lockup starts at row 452 and the pool at row 130, so rows
	// 0..129 hold the rain and nothing else. A cool-grey guard (G >= R, B >= G)
	// keeps the warm pool out even if one ever appears up there.
	struct FRainDepthPixels
	{
		int32 Far = 0;
		int32 Mid = 0;
		int32 Near = 0;
		int32 Total() const { return Far + Mid + Near; }
	};

	const int32 PoolTopRow = FMath::Clamp(FMath::RoundToInt32(PoolRect.Y), 0, DrawH);
	auto CountRainDepths = [PoolTopRow](const TArray<FColor>& InPixels, FRainDepthPixels& Out)
	{
		for (int32 Y = 0; Y < PoolTopRow; ++Y)
		{
			for (int32 X = 0; X < DrawW; ++X)
			{
				const FColor& C = InPixels[Y * DrawW + X];
				if (C.A <= 8 || C.G < C.R || C.B < C.G)
				{
					continue;
				}
				// The three authored depths as this camera renders them, measured on
				// the frame this test just drew (2026-12-07). The windows do not
				// overlap: a pixel belongs to exactly one depth.
				if (C.R >= 152 && C.R <= 167)
				{
					++Out.Far;
				}
				else if (C.R >= 168 && C.R <= 182)
				{
					++Out.Mid;
				}
				else if (C.R >= 183 && C.R <= 210)
				{
					++Out.Near;
				}
			}
		}
	};

	FRainDepthPixels RainAbovePool;
	CountRainDepths(Pixels, RainAbovePool);

	// 100 px per depth: the shortest authored streak is 26 px and there are five
	// streaks per depth, so a correct field yields >= 130 px even if every streak
	// were at its shortest; the measured frame yields 197-259 per depth. This is a
	// presence floor, not a calibration.
	constexpr int32 MinimumRainPixelsPerDepth = 100;

	AddInfo(FString::Printf(
			TEXT("loading: rain above the light pool (rows 0..%d, the pool rect's own "
				 "top edge) - far %d px in sRGB R 152..167, mid %d in 168..182, near "
				 "%d in 183..210; %d total, need %d per depth"),
			PoolTopRow, RainAbovePool.Far, RainAbovePool.Mid, RainAbovePool.Near,
			RainAbovePool.Total(), MinimumRainPixelsPerDepth));

	TestTrue(FString::Printf(
			TEXT("all three rain depths are drawn above the light pool - far %d px, mid "
				 "%d, near %d (need %d each). Zero means the atmosphere silently failed "
				 "to render and every contrast assertion above would still have passed"),
			RainAbovePool.Far, RainAbovePool.Mid, RainAbovePool.Near,
			MinimumRainPixelsPerDepth),
		RainAbovePool.Far >= MinimumRainPixelsPerDepth
			&& RainAbovePool.Mid >= MinimumRainPixelsPerDepth
			&& RainAbovePool.Near >= MinimumRainPixelsPerDepth);

	// ⛔ THE NEGATIVE CONTROL, and it is the half that makes the check above a
	// check. A presence assertion that cannot fail is how the old rain band stayed
	// green on a frame with no measurable rain. So the rain's own widgets are
	// COLLAPSED through the visibility UWidget already exposes (no product seam,
	// no gameplay change), the frame is drawn again, and the SAME rule must now
	// fail. If hiding the streaks leaves the counts untouched, the instrument is
	// measuring something that is not rain - again.
	int32 HiddenStreakBoxes = 0;
	for (int32 Streak = 0; Streak < 64; ++Streak)
	{
		UWidget* const StreakBox = Screen->WidgetTree != nullptr
			? Screen->WidgetTree->FindWidget(FName(*FString::Printf(TEXT("GNLoadingRainBox%d"), Streak)))
			: nullptr;
		if (StreakBox == nullptr)
		{
			break;
		}
		StreakBox->SetVisibility(ESlateVisibility::Collapsed);
		++HiddenStreakBoxes;
	}

	if (!TestTrue(FString::Printf(
			TEXT("the rain negative control can find the streak widgets it must hide "
				 "(found %d, the product builds 15 - a rename breaks the control, not "
				 "the product)"),
			HiddenStreakBoxes),
		HiddenStreakBoxes > 0))
	{
		return false;
	}

	TArray<FColor> HiddenPixels;
	const bool bHiddenRendered = RenderToPng(
		Screen, TEXT("gn_loading_screen_rain_hidden.png"), HiddenPixels);
	FRainDepthPixels RainHidden;
	if (bHiddenRendered)
	{
		CountRainDepths(HiddenPixels, RainHidden);
	}
	AddInfo(FString::Printf(
			TEXT("loading: rain negative control - hid %d streak boxes, re-rendered: far "
				 "%d px, mid %d, near %d above the pool (the rule needs %d each)"),
			HiddenStreakBoxes, RainHidden.Far, RainHidden.Mid, RainHidden.Near,
			MinimumRainPixelsPerDepth));

	TestTrue(TEXT("the rain negative control re-rendered the frame"), bHiddenRendered);
	TestTrue(FString::Printf(
			TEXT("hiding the rain makes the rule above FAIL - with %d streak boxes "
				 "collapsed the frame still measured far %d px, mid %d, near %d, so the "
				 "instrument is counting something other than the rain"),
			HiddenStreakBoxes, RainHidden.Far, RainHidden.Mid, RainHidden.Near),
		!(RainHidden.Far >= MinimumRainPixelsPerDepth
			&& RainHidden.Mid >= MinimumRainPixelsPerDepth
			&& RainHidden.Near >= MinimumRainPixelsPerDepth));

	// Restore the streaks so nothing after this point sees a half-hidden screen.
	for (int32 Streak = 0; Streak < HiddenStreakBoxes; ++Streak)
	{
		if (UWidget* const StreakBox = Screen->WidgetTree->FindWidget(
				FName(*FString::Printf(TEXT("GNLoadingRainBox%d"), Streak))))
		{
			StreakBox->SetVisibility(ESlateVisibility::Visible);
		}
	}

	// ⛔ THE OLD "POOL IS DRAWN" BAND IS GONE, NOT WEAKENED. It counted pixels in
	// sRGB R 141..199 ANYWHERE in the frame: 1,820 px in the w9 run, to which the
	// pool contributed almost nothing (the pool's own pixels measure 39..74
	// through this camera) - the count was the 24px divider, the bar overline and
	// their antialias. It is replaced by the direct, rect-scoped (b) assertion
	// above, which cannot pass without >= 50,000 pool pixels inside the product's
	// own rect.

	// ⛔ G6: REDUCED MOTION'S POSITIVE CONTROL - A THIRD STATE, NOT A SECOND
	// NEGATIVE. The check above proves the rain pixels are real by DELETING them.
	// That leaves the switch the player actually owns unproven: ReducedMotionStops-
	// TheAtmosphere asserts the flag and the clock, and its own comment says the
	// collapse "the render gate is the only thing that can see". Without this
	// block, a SetReducedMotion that stored the flag and collapsed nothing would
	// stay green everywhere, and the accessibility setting would be a placebo.
	// The rain must GO and the pool must STAY: reduced motion is not a blank
	// screen, and it must not dim the lighting decision with the weather.
	Screen->SetReducedMotion(true);
	// The widget half of the same claim, counted rather than assumed: the flag is
	// only real if ApplyAtmosphere actually collapsed the streaks.
	int32 VisibleStreakBoxes = 0;
	for (int32 Streak = 0; Streak < HiddenStreakBoxes; ++Streak)
	{
		if (UWidget* const StreakBox = Screen->WidgetTree->FindWidget(
				FName(*FString::Printf(TEXT("GNLoadingRainBox%d"), Streak))))
		{
			if (StreakBox->GetVisibility() != ESlateVisibility::Collapsed)
			{
				++VisibleStreakBoxes;
			}
		}
	}
	TArray<FColor> ReducedPixels;
	const bool bReducedRendered = RenderToPng(
		Screen, TEXT("gn_loading_screen_reduced_motion.png"), ReducedPixels);
	FRainDepthPixels RainReduced;
	if (bReducedRendered)
	{
		CountRainDepths(ReducedPixels, RainReduced);
	}
	AddInfo(FString::Printf(
			TEXT("loading: reduced-motion render - far %d px, mid %d, near %d above the "
				 "pool (need 0 each), %d of %d streak boxes still visible"),
			RainReduced.Far, RainReduced.Mid, RainReduced.Near,
			VisibleStreakBoxes, HiddenStreakBoxes));
	TestTrue(TEXT("the reduced-motion positive control re-rendered the frame"),
		bReducedRendered);
	TestTrue(FString::Printf(
			TEXT("reduced motion actually removes the rain - %d total px above the pool "
				 "and %d visible streak boxes, need 0 and 0. The flag round-trips and the "
				 "clock still runs, but this is the only assertion that the SCREEN changed"),
			RainReduced.Total(), VisibleStreakBoxes),
		RainReduced.Total() == 0 && VisibleStreakBoxes == 0);
	// ...and the pool survives it. Not "is unchanged" - a sway zeroed in reduced
	// motion legitimately moves the wash by up to 0.7% - but DRAWN and still a
	// wash: present, and still under the slab threshold.
	int32 ReducedPoolPixels = 0;
	float ReducedPoolPeak = 0.0f;
	if (bReducedRendered)
	{
		for (int32 Y = 0; Y < DrawH; ++Y)
		{
			for (int32 X = 0; X < DrawW; ++X)
			{
				if (static_cast<float>(X) < PoolExemptRect.X
					|| static_cast<float>(X) >= PoolExemptRect.X + PoolExemptRect.SizeX
					|| static_cast<float>(Y) < PoolExemptRect.Y
					|| static_cast<float>(Y) >= PoolExemptRect.Y + PoolExemptRect.SizeY)
				{
					continue;
				}
				const FColor& C = ReducedPixels[Y * DrawW + X];
				if (C.A <= 8 || C.R < C.G || C.G < C.B)
				{
					continue;
				}
				const float L = RelativeLuminance(C);
				if (L <= BackdropLum)
				{
					continue;
				}
				++ReducedPoolPixels;
				ReducedPoolPeak = FMath::Max(ReducedPoolPeak,
					ContrastRatio(L, BackdropLum));
			}
		}
	}
	TestTrue(FString::Printf(
			TEXT("reduced motion keeps the light pool - %d px inside GNLoadingPoolRect "
				 "(need %d), peak %.2f:1 (need >= 2.40:1). A still pool is a lighting "
				 "decision, not motion"),
			ReducedPoolPixels, PoolMinimumPixels, ReducedPoolPeak),
		ReducedPoolPixels >= PoolMinimumPixels && ReducedPoolPeak >= 2.40f);
	Screen->SetReducedMotion(false);

	return true;
}

// ===========================================================================
// THE PRODUCTION SEAM (Q7 G1) - the screen is finally instantiated
// ===========================================================================
//
// The audit (loading_screen_audit.md, G1) measured that UGNLoadingScreen had no
// production caller anywhere: no GameMode reference, no Content asset, no Config
// key. It could not lie or soft-lock only because it never appeared. The GameMode
// now instantiates it at the night-start seam (the front end closing onto the
// first frame of the night) and removes it on CanDismissNow - the class's own
// predicate, never a timer.
//
// ⛔ WHAT THESE TESTS CAN AND CANNOT PROVE. CreateWidget and AddToPlayerScreen
// need a local player, so the widget-creation half of the seam is UNVERIFIED
// headlessly and belongs to the PIE gate; this file's construction note (:95-118)
// records why NewObject is the real path a commandlet/editor utility uses and the
// one BuildTree's self-heal exists for. What IS proven here is every claim the
// seam depends on: the level-name -> phase mapping, that the mapped phase plus a
// real package builds the real tree, that one tick's worth of work (dwell clock,
// poll) advances the load to Complete with a real 1.0, that the GameMode's exact
// removal predicate flips false -> true at the dwell boundary, and that a REFUSED
// source dismisses through the same predicate instead of hanging (G2).

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingSeamLevelNameMapsToTheAuthoredArea,
	"NightWithGrandpa.Loading.Seam.LevelNameMapsToTheAuthoredArea",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingSeamLevelNameMapsToTheAuthoredArea::RunTest(const FString& Parameters)
{
	struct FExpectedRow
	{
		const TCHAR* Name;
		EGNLoadingScreenPhase Phase;
	};
	const FExpectedRow Rows[] =
	{
		{ TEXT("L_ParkNight"),    EGNLoadingScreenPhase::Park },
		{ TEXT("L_FactoryNight"), EGNLoadingScreenPhase::Factory },
		{ TEXT("L_TowerNight"),   EGNLoadingScreenPhase::Tower },
		{ TEXT("L_HomeDawn"),     EGNLoadingScreenPhase::Home },
	};

	for (const FExpectedRow& Row : Rows)
	{
		// A value that DIFFERS from the expected phase, so a function that
		// returned true without writing cannot pass on a coincidentally equal
		// default (GNLoadingNextPhase would seed Home for the Home row).
		EGNLoadingScreenPhase Out = (Row.Phase == EGNLoadingScreenPhase::Park)
			? EGNLoadingScreenPhase::Home
			: EGNLoadingScreenPhase::Park;
		TestTrue(FString::Printf(TEXT("%s maps to an authored phase"), Row.Name),
			GNLoadingPhaseForLevelName(Row.Name, Out));
		TestEqual(FString::Printf(TEXT("%s maps to %s"), Row.Name,
				*GNLoadingTextForPhase(Row.Phase).ToString()),
			Out, Row.Phase);
	}

	// Case-insensitive: the name arrives from a file path, and a screening that
	// only matched the exact literal would silently drop the screen.
	EGNLoadingScreenPhase Lower = EGNLoadingScreenPhase::Home;
	TestTrue(TEXT("a lower-case level name still maps"),
		GNLoadingPhaseForLevelName(TEXT("l_parknight"), Lower));
	TestEqual(TEXT("and maps to the same phase"),
		Lower, EGNLoadingScreenPhase::Park);

	// ⛔ THE REFUSAL, which is the whole reason this is a bool plus an out
	// parameter rather than a defaulted enum. An unknown level must not become
	// "Black Pond": the hero line would name a place the player is not entering,
	// and the GameMode's seam would then show a screen it cannot honestly label.
	EGNLoadingScreenPhase Untouched = EGNLoadingScreenPhase::Tower;
	TestFalse(TEXT("an unknown level is refused rather than defaulted to a phase"),
		GNLoadingPhaseForLevelName(TEXT("L_Nowhere"), Untouched));
	TestEqual(TEXT("and the caller's output is untouched, so no false area is shown"),
		Untouched, EGNLoadingScreenPhase::Tower);
	TestFalse(TEXT("an empty name is refused too"),
		GNLoadingPhaseForLevelName(FString(), Untouched));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingSeamInstantiatesDrivesAndDismisses,
	"NightWithGrandpa.Loading.Seam.InstantiatesDrivesAndDismisses",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingSeamInstantiatesDrivesAndDismisses::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	UGNLoadingScreen* const Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	// The construction contract, both halves. A NewObject screen honestly reports
	// no tree; the public self-heal then builds every load-bearing widget. The
	// GameMode's CreateWidget path reaches the same BuildTree through Initialize()
	// - that half needs a local player and is the PIE gate's.
	TestEqual(TEXT("a NewObject screen starts with no tree (the documented "
				   "construction contract)"),
		Screen->GetBuiltWidgetCount(), 0);
	TestTrue(TEXT("the seam's first step builds the widget tree"), Screen->EnsureTree());
	TestEqual(TEXT("and the tree holds every load-bearing widget the screen cannot "
				   "work without"),
		Screen->GetBuiltWidgetCount(), UGNLoadingScreen::LoadBearingWidgetCount);

	// THE PHASE COMES FROM THE LEVEL NAME, not from a literal at the call site -
	// this is the exact pair of calls PresentNightStartLoadingScreen makes.
	EGNLoadingScreenPhase Phase = EGNLoadingScreenPhase::Home;
	if (!TestTrue(TEXT("L_ParkNight maps to a phase"),
		GNLoadingPhaseForLevelName(TEXT("L_ParkNight"), Phase)))
	{
		return false;
	}

	// A RESIDENT package, forced rather than hoped for, so the completion below is
	// the engine's own report and not a sleep.
	const FSoftObjectPath ResidentPath(
		TEXT("/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial"));
	if (!TestTrue(TEXT("the engine's default material is loadable, so the seam can be "
					   "driven to a real completion"),
		UAssetManager::GetStreamableManager().LoadSynchronous(ResidentPath) != nullptr))
	{
		return false;
	}

	Screen->SetMinimumDwellSeconds(0.75f);
	TestTrue(TEXT("the seam's load starts against the real package"),
		Screen->BeginLoadForArea(Phase, ResidentPath));
	TestEqual(TEXT("the area on screen is the area the level name named"),
		Screen->GetPhase(), Phase);

	// ONE TICK'S WORTH OF WORK, in NativeTick's own order: the dwell clock, then
	// the poll (:2133-2134 and :2221). A single poll of a resident load reports
	// Complete, because HasLoadCompleted is checked before the fraction.
	Screen->AdvanceDwell(0.016f);
	Screen->PollProgress();
	TestEqual(TEXT("the first poll of a resident load reports Complete - the only "
				   "door into that state"),
		Screen->GetProgressState(), EGNLoadingProgressState::Complete);
	TestEqual(TEXT("and the bar renders the completion, a real 1.0"),
		Screen->GetBarPercent(), 1.0f);

	// THE TEARDOWN PREDICATE, both directions, at the exact boundary. This is the
	// only question TickNightStartLoadingScreen asks before RemoveFromParent.
	TestFalse(TEXT("the GameMode keeps the screen up while its dwell is owed"),
		Screen->CanDismissNow());
	const float Owed = Screen->GetCompletionDwellRemaining();
	Screen->AdvanceDwell(Owed - 0.01f);
	TestFalse(TEXT("still kept one tick before the dwell is spent"),
		Screen->CanDismissNow());
	Screen->AdvanceDwell(0.02f);
	TestTrue(TEXT("the GameMode removes the screen exactly when the dwell is spent "
				  "and the engine says Complete"),
		Screen->CanDismissNow());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNLoadingSeamRefusedSourceStillDismisses,
	"NightWithGrandpa.Loading.Seam.RefusedSourceStillDismisses",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNLoadingSeamRefusedSourceStillDismisses::RunTest(const FString& Parameters)
{
	using namespace GNLoadingScreenTestsPrivate;

	// ⛔ THE G2 ARM, ASSERTED THROUGH THE SEAM'S OWN PREDICATE. The audit's G2 was
	// that the documented teardown recipe soft-locks a refused flow: Complete is
	// unreachable without a handle, so "remove when CanDismissNow()" used to wait
	// forever on a screen whose BeginLoadForArea returned false. The GameMode's
	// seam deliberately does NOT branch on that return value - it shows the screen
	// either way and asks the same one question - so the refusal has to dismiss
	// through that question, after the same minimum dwell.
	UGNLoadingScreen* const Screen = MakeCheckedScreen(*this);
	if (Screen == nullptr)
	{
		return false;
	}

	Screen->SetMinimumDwellSeconds(0.75f);
	TestFalse(TEXT("a null package path is the honest no-source outcome, not a load"),
		Screen->BeginLoadForArea(EGNLoadingScreenPhase::Park, FSoftObjectPath()));
	TestEqual(TEXT("and the refused screen genuinely sits in NoSource, which is what "
				   "makes the completion arm unreachable for it"),
		Screen->GetProgressState(), EGNLoadingProgressState::NoSource);
	TestFalse(TEXT("a refused load is not instantly dismissible"),
		Screen->CanDismissNow());

	// One tick short: still held, exactly as the completion arm holds.
	Screen->AdvanceDwell(0.74f);
	TestFalse(TEXT("still kept a tick before the minimum dwell is served"),
		Screen->CanDismissNow());

	// AND THE SEAM CANNOT HANG ON A REFUSED SOURCE.
	Screen->AdvanceDwell(0.02f);
	TestTrue(TEXT("a refused source becomes dismissible after the same minimum "
				  "dwell, so the GameMode's removal cannot hang on it"),
		Screen->CanDismissNow());

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
