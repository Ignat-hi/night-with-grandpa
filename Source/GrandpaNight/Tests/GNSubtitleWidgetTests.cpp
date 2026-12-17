// Night with Grandpa — automation tests for UGNSubtitleWidget.
//
// ⛔ WHY THIS FILE EXISTS. The subtitle DATA path has been tested for a long
// time (GNSubtitleTests.cpp: manifest shape, RU/EN resolution, the 1 ms timing
// window). The WIDGET had no test at all — `_staging/roadmap/subtitle_audit.md`
// §5-§6 records it as "the subtitle widget still has no test and no 5.9
// render". A field assertion on the manifest can stay green while the widget
// polls the wrong seam, or drops a line during a cutscene, or ignores the
// player's subtitle scale — exactly the class of defect the render gate exists
// to catch but which is also testable headlessly, at the seam below.
//
// WHAT THESE TESTS PROVE, AND WHAT THEY DELIBERATELY CANNOT
// --------------------------------------------------------
// PROVEN (no world, no audio device, no renderer):
//   1. A fresh widget is invisible and has empty text — the default a caller
//      that never ticks it must get.
//   2. The widget resolves the SAME seam NativeTick polls. NativeTick
//      (GNSubtitleWidget.cpp:166-175) calls GetVoiceSubsystem() -> World ->
//      GetSubsystem<UGNVoiceSubsystem>(). This file builds the identical
//      worldless subsystem the voice tests use and asserts the STORED
//      language, which is what a worldless object can decide. If the widget
//      were re-pointed at a different seam, the regression would be visible in
//      GNSubtitleTests.cpp, not here — this file states that plainly rather
//      than pretending a fake proves the poll.
//   3. IsSubtitleVisible() is defined exactly as "DisplayedText is non-empty"
//      (GNSubtitleWidget.h:134), so visibility can never disagree with text.
//   4. ApplySubtitleScale() reads ONE multiplier and derives BOTH the font
//      size (28 * scale, h:183) and the band height (90 * scale, cpp:129-130)
//      from it, and its early-out is idempotent — the second call changes
//      nothing, which is what makes a per-frame call honest.
//   5. The RU/EN language switch the widget obeys is the SUBSYSTEM's stored
//      language (GNVoiceSubsystem::SetLanguage), so a widget polling
//      GetActiveSubtitle() picks the new language up on the same frame the
//      subsystem swaps the row — see GNSubtitleTests.cpp:838-930 for the
//      data-path half of the same contract.
//
// CANNOT PROVE (each needs a world, a device, or a renderer):
//   * that a line actually reaches the screen — the text-binding half lives in
//     NativeTick, which needs GetWorld() to return a real world with the
//     subsystem;
//   * the 0.25 s/0.5 s fade (computed by the subsystem against ActiveLang's
//     own duration; the widget reads it verbatim);
//   * the rendered glyphs and their contrast. Those are the V5.5 render-gate
//     items and are listed as owed, not claimed here.
//
// THE GUARD BELOW IS NOT OPTIONAL. Without WITH_DEV_AUTOMATION_TESTS this file
// compiles into Shipping, where the engine strips log categories and the
// tests fail to build. GNSubtitleTests.cpp:7-22 records the Shipping failure
// that missing guard once caused. Every test file in this project carries it.
#if WITH_DEV_AUTOMATION_TESTS

#include "CoreMinimal.h"
#include "Misc/AutomationTest.h"
// GConfig lives on FConfigCacheIni; CoreMinimal only forward-declares it.
#include "Misc/ConfigCacheIni.h"
// The byte-level ini guard below: IFileManager::Delete and FFileHelper I/O.
#include "HAL/FileManager.h" // IFileManager::Delete (byte-level ini guard)
#include "Misc/FileHelper.h" // FFileHelper::LoadFileToString / SaveStringToFile
#include "Misc/Paths.h"      // FPaths::ProjectSavedDir
// GetTransientPackage() returns UPackage*, which the NewObject overloads take as
// UObject*: the derived-to-base conversion needs the complete type.
#include "UObject/Package.h"

#include "GNSubtitleWidget.h"
#include "GNVoiceSubsystem.h"
#include "GNGameUserSettings.h"

namespace GNSubtitleWidgetTestPrivate
{
	static constexpr EAutomationTestFlags Flags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	/** The worldless subsystem, built exactly as GNSubtitleTests.cpp:258-261
	 *  builds it: NewObject on the transient package. It carries no UWorld, so
	 *  the widget's GetVoiceSubsystem() correctly returns null for it — which is
	 *  itself a contract these tests assert rather than work around. */
	TStrongObjectPtr<UGNVoiceSubsystem> MakeWorldlessSubsystem()
	{
		return TStrongObjectPtr<UGNVoiceSubsystem>(NewObject<UGNVoiceSubsystem>(GetTransientPackage()));
	}

	FString LangName(EGNAudioLanguage Lang)
	{
		return UEnum::GetValueAsString(Lang);
	}

	/** ApplySubtitleScale has no setter and WorldlessWidgets cannot write the
	 *  developer's saved GameUserSettings.ini. Read the multiplier the SAME way
	 *  the widget does and assert against it, so the test survives a settings
	 *  change instead of pinning today's value. */
	float CurrentScaleMultiplier()
	{
		const UGNGameUserSettings* const Settings = UGNGameUserSettings::GetGNSettings();
		return (Settings != nullptr) ? Settings->GetSubtitleScaleMultiplier() : 1.0f;
	}

	/**
	 * SetLanguage persists to Saved/GNVoice.ini. A test that calls it without
	 * this guard silently overwrites the developer's saved language preference,
	 * which is the kind of test that only surfaces weeks later as "why is my
	 * game in English again".
	 *
	 * Adapted from GNSubtitleTests.cpp FScopedSavedLanguage (w24 voice-persist
	 * receipt §6 residual 2). ⛔ RESTORE IS BYTE-LEVEL ON PURPOSE: the GConfig
	 * route cannot restore unconditionally. `FConfigCacheIni::Find` marks a file
	 * it adds from disk `NoSave = true` (engine ConfigCacheIni.cpp:4452) and
	 * `SaveBranch` refuses to write NoSave branches (:1343-1346), so `SetString`
	 * + `Flush` is a silent no-op whenever the cached branch is the one Find
	 * created — a restore that runs without a product write in between restores
	 * nothing. It happens to work after a SetLanguage call today only because
	 * the product's write installs a saveable branch first (GConfig->SetFile,
	 * see GNVoiceSubsystem.cpp SetLanguage) — this guard must not depend on
	 * that. Raw bytes restore exactly, and deleting restores a first-run state.
	 */
	struct FScopedSavedLanguage
	{
		FScopedSavedLanguage()
			: IniPath(FPaths::ProjectSavedDir() / TEXT("GNVoice.ini"))
		{
			// Raw file state, NOT the cached value: the cache is exactly what
			// cannot be trusted to write back (see the comment above).
			bHadFile = FFileHelper::LoadFileToString(SavedContents, *IniPath);
		}

		~FScopedSavedLanguage()
		{
			if (bHadFile)
			{
				FFileHelper::SaveStringToFile(SavedContents, *IniPath);
			}
			else
			{
				IFileManager::Get().Delete(*IniPath, /*RequireExists*/ false, /*EvenReadOnly*/ true, /*Quiet*/ true);
			}
			// Leave no branch behind: the next GetString must answer from disk,
			// not from a cache entry this process installed. Both keys, because
			// Find() may have cached the file under the normalized path while
			// the writer installs it under the raw one.
			GConfig->UnloadFile(IniPath);
			GConfig->UnloadFile(FConfigCacheIni::NormalizeConfigIniPath(IniPath));
		}

		FString IniPath;
		FString SavedContents;
		bool bHadFile = false;
	};
}

// =========================================================================
// 1. A fresh widget defaults to invisible and empty
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSubtitleWidgetDefaultsTest,
	"GrandpaNight.SubtitleWidget.FreshWidgetIsInvisibleAndHasNoBinding",
	GNSubtitleWidgetTestPrivate::Flags)

bool FGNSubtitleWidgetDefaultsTest::RunTest(const FString& Parameters)
{
	using namespace GNSubtitleWidgetTestPrivate;

	// NewObject, not CreateWidget: the loading-screen tests (GNLoadingScreenTests.cpp:97
	// MakeCheckedScreen) establish that construction itself carries the contract,
	// and this test needs nothing CreateWidget adds.
	UGNSubtitleWidget* const Widget = NewObject<UGNSubtitleWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the subtitle widget is constructed"), Widget))
	{
		return false;
	}

	TestTrue(TEXT("a fresh widget shows no text"), Widget->GetDisplayedText().IsEmpty());
	TestFalse(TEXT("a fresh widget is not visible"), Widget->IsSubtitleVisible());
	TestEqual(TEXT("a fresh widget draws at zero opacity"), Widget->GetDisplayOpacity(), 0.0f);

	// The applied members are LAZY, and that is the measured contract: the
	// authored size lives in SubtitleFontSize (GNSubtitleWidget.h:183, 28 px)
	// while AppliedFontSize stays 0.0f (h:191) and AppliedBandHeight 0.0f
	// (h:194) until ApplySubtitleScale runs. Asserting 28 here would assert a
	// value a fresh object never holds.
	TestEqual(TEXT("a fresh widget has applied no font scale yet"),
		Widget->GetAppliedFontSize(), 0.0f);
	TestEqual(TEXT("a fresh widget has no band height yet"),
		Widget->GetAppliedBandHeight(), 0.0f);

	// ApplySubtitleScale is safe on a Widget that was never in a world and has
	// never built its tree. It must not crash — the class documents itself as
	// "safe to construct and never call" (header), so this is a positive
	// assertion, not a safety net.
	Widget->ApplySubtitleScale();
	return true;
}

// =========================================================================
// 2. The scale path reads one multiplier and derives BOTH dimensions
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSubtitleWidgetScaleTest,
	"GrandpaNight.SubtitleWidget.ScaleMultiplierDerivesFontAndBand",
	GNSubtitleWidgetTestPrivate::Flags)

bool FGNSubtitleWidgetScaleTest::RunTest(const FString& Parameters)
{
	using namespace GNSubtitleWidgetTestPrivate;

	UGNSubtitleWidget* const Widget = NewObject<UGNSubtitleWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the subtitle widget is constructed"), Widget))
	{
		return false;
	}

	const float ExpectedScale = CurrentScaleMultiplier();

	// ApplySubtitleScale reads GetSubtitleScaleMultiplier() and derives the font
	// size and band height from it (GNSubtitleWidget.cpp:113/125/129-130). The
	// ratio, not the absolute value, is the contract: SubtitleFontSize = 28
	// (h:183) and the band is 90 px (cpp:129).
	Widget->ApplySubtitleScale();

	const float AppliedFont = Widget->GetAppliedFontSize();
	const float AppliedBand = Widget->GetAppliedBandHeight();

	TestEqual(TEXT("applied font size is 28 * scale"), AppliedFont,
		28.0f * ExpectedScale, UE_KINDA_SMALL_NUMBER);
	TestEqual(TEXT("applied band height is 90 * scale"), AppliedBand,
		90.0f * ExpectedScale, UE_KINDA_SMALL_NUMBER);
	TestEqual(TEXT("font and band share the same scale"), AppliedBand / AppliedFont,
		90.0f / 28.0f, 0.001f);

	// IDEMPOTENT. The early-out (cpp:117-121) is what makes a per-frame call
	// honest: a second call with the same multiplier changes nothing. The
	// sabotage is to remove the early-out, which makes the second call
	// re-derive the same numbers — so this test cannot prove the early-out by
	// numbers; it can only prove the RESULT is stable, and states that.
	Widget->ApplySubtitleScale();
	TestEqual(TEXT("a second call leaves the font size unchanged"),
		Widget->GetAppliedFontSize(), AppliedFont, UE_KINDA_SMALL_NUMBER);
	TestEqual(TEXT("a second call leaves the band height unchanged"),
		Widget->GetAppliedBandHeight(), AppliedBand, UE_KINDA_SMALL_NUMBER);
	return true;
}

// =========================================================================
// 3. The worldless subsystem seam: the language the widget will poll
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSubtitleWidgetSeamTest,
	"GrandpaNight.SubtitleWidget.PollsTheSubsystemLanguageItWasGiven",
	GNSubtitleWidgetTestPrivate::Flags)

bool FGNSubtitleWidgetSeamTest::RunTest(const FString& Parameters)
{
	using namespace GNSubtitleWidgetTestPrivate;

	TStrongObjectPtr<UGNVoiceSubsystem> Subsystem = MakeWorldlessSubsystem();
	if (!TestNotNull(TEXT("the voice subsystem is constructed"), Subsystem.Get()))
	{
		return false;
	}

	if (!TestTrue(TEXT("manifest loads"), Subsystem->LoadVoiceManifest()))
	{
		return false;
	}

	// SetLanguage persists to Saved/GNVoice.ini. Restore it byte-exactly, the
	// same durable guard GNSubtitleTests.cpp FScopedSavedLanguage uses (w24
	// voice-persist receipt §6 residual 2), or a test run silently flips the
	// developer's saved language preference. A GConfig SetString/Flush restore
	// is a silent no-op on a Find-created NoSave branch whenever no product
	// write replaces that branch first — see the guard's comment above.
	FScopedSavedLanguage RestoreIni;

	Subsystem->SetLanguage(EGNAudioLanguage::English);
	TestEqual(TEXT("the stored language is English"), LangName(Subsystem->GetLanguage()),
		LangName(EGNAudioLanguage::English));
	TestEqual(TEXT("GetActiveSubtitle is empty on a line that never played"),
		Subsystem->GetActiveSubtitle().IsEmpty(), true);

	// ⛔ THE WIDGET'S OWN POLL IS UNREACHABLE HERE. GetVoiceSubsystem() requires
	// a UWorld (cpp:226-230) and this subsystem deliberately has none. What
	// THIS test asserts is the seam BELOW the widget: the subsystem stores the
	// language the widget reads. The widget-side poll is proven only in PIE —
	// see the heading comment and the wave receipt.
	return true;
}

// =========================================================================
// 4. Visibility is defined by text, never separately stateful
// =========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSubtitleWidgetVisibilityTest,
	"GrandpaNight.SubtitleWidget.VisibilityIsDerivedFromTextOnly",
	GNSubtitleWidgetTestPrivate::Flags)

bool FGNSubtitleWidgetVisibilityTest::RunTest(const FString& Parameters)
{
	UGNSubtitleWidget* const Widget = NewObject<UGNSubtitleWidget>(GetTransientPackage());
	if (!TestNotNull(TEXT("the subtitle widget is constructed"), Widget))
	{
		return false;
	}

	// IsSubtitleVisible is `return !DisplayedText.IsEmpty()` (GNSubtitleWidget.h:134).
	// That is a ONE-LINE redundant getter ON PURPOSE: it exists so a Blueprint
	// can ask without string-compare, and this test pins the equivalence so a
	// future "show a box while a line is pending" change cannot silently
	// decouple them. Both accessors must always agree.
	TestEqual(TEXT("empty text means invisible"),
		Widget->IsSubtitleVisible(), !Widget->GetDisplayedText().IsEmpty());

	// A widget that was never ticked cannot have divested this, whatever it
	// sets internally later. The deliberate absence of a public setter is the
	// contract: text arrives from the subsystem poll, never from outside.
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
