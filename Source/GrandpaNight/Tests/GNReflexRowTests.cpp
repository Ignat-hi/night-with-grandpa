// Night with Grandpa - the Reflex row, and the four cvar receipts nobody had.
//
// WHY THIS FILE EXISTS
// ====================
// Two gaps, one file, because they share an instrument.
//
// 1. THE ROW. EGNSettingKind::Reflex is ordinal 14 (GNMenuSystem.h:248) and the
//    entire surface behind it existed and worked - IsReflexAvailable,
//    GetSupportedReflexModes, GetReflexMode, SetReflexMode, GetAppliedReflexMode,
//    ApplyReflexSettings (GNGameUserSettings.h:789-862). GNSettingKindName even
//    had an arm for it (GNMenuSystem.cpp:462). What did not exist was ANY route
//    from a player to those functions, and the prior lane recorded the missing
//    line as one. It was three: the row list, DescribeSetting's switch, and
//    CommitRow's switch. The third is the dangerous one - a switch with no
//    default: means an unhandled kind falls through to ApplyAndSaveSettings and
//    then logs `applied=1`, which is a setting reporting success it never
//    performed.
//
// 2. THE RECEIPT. UGNGameUserSettings::SetGNCVarInt is the single write path for
//    every cvar the settings class owns and it writes to the log on exactly three
//    conditions: not registered, ECVF_ReadOnly, and a post-write read-back
//    mismatch (GNGameUserSettings.cpp:611-653). On SUCCESS it returns true and
//    says nothing. So for the GI, shadows, reflections and Nanite rows, "the log
//    contains no failure" was indistinguishable from "the writer was never
//    called" - which is why all four were UNVERIFIED and why re-reading the log
//    could never have settled them. The instrument does not log in the case being
//    asked about.
//
// ⛔ AND THE POSITIVE CONTROL IS THE POINT OF THE FILE. A test that asserts
// "the cvar changed" can pass on a run where the writer was never called, if the
// cvar happened to already hold the expected value. A test that asserts "the
// line was logged" passes on a run where the log sink captured nothing at all -
// and that is not hypothetical: this project's own fixture once produced fifteen
// assertion errors that all read like game defects and were all a BUFFERED log
// device (GNTerminalStateTests.cpp:400-468, verbatim account). So every
// log-reading test below calls VerifyCaptureIsLive() first, and one test does
// nothing but prove the control fires.

// Includes. Ordering follows the file's own house style: the module header first,
// then the ones each claim actually needs.
#include "Misc/AutomationTest.h"

#include "HAL/IConsoleManager.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/Paths.h"
#include "Engine/GameInstance.h"

#include "GNGameUserSettings.h"
#include "GNMenuSystem.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNReflexRowTests
{

// ===========================================================================
// The log sink
// ===========================================================================
//
// A near-copy of FGNLogSink (GNTerminalStateTests.cpp:344-473), and it is copied
// rather than shared because a shared fixture across these two files would mean
// editing a file this lane does not own. Two properties are load-bearing and both
// were learned the hard way there; they are the reason this is an FOutputDevice
// and not a string built from the same constants:
//
//   * ADMISSION IS EITHER THE CATEGORY OR THE SHIPPED MARKER. The category alone
//     stops matching on a rename and the capture silently empties; the marker
//     alone would capture lines from any other system that happens to print
//     "[GNLog]". Accepting either means the capture survives a rename, and
//     VerifyCaptureIsLive below turns a still-empty capture into ONE honest
//     diagnostic instead of a page of "expected 1, was 0".
//
//   * THE DEVICE IS UNBUFFERED. FOutputDevice::CanBeUsedOnMultipleThreads returns
//     false by default (OutputDevice.h:209-212), so a device that does not
//     override it is filed as BUFFERED and delivered later on the log worker
//     thread - at a moment the test does not control. The observed symptom is the
//     nastiest kind: early lines present, the line logged immediately before the
//     assertion absent. BroadcastTo (OutputDeviceRedirector.cpp:240-256) invokes
//     an UNBUFFERED device synchronously on the logging thread, in emission
//     order, every time. That is the whole contract this fixture needs.
//
// ⛔ FOutputDeviceRedirector::Flush() IS NOT THE ALTERNATIVE. It is a no-op
// unless the CALLING thread holds the primary lock (:969-978), and after engine
// init on an automation thread it does not. A barrier you cannot take is not a
// barrier.
class FLogSink final : public FOutputDevice
{
public:
	static const TCHAR* Marker()
	{
		return TEXT("[GNLog]");
	}

	virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
	{
		if (Category == FName(TEXT("LogGNLog")) || FString(V).Contains(Marker()))
		{
			FScopeLock Lock(&LinesCS);
			Lines.Add(FString(V));
		}
	}

	virtual bool CanBeUsedOnMultipleThreads() const override
	{
		return true;
	}

	int32 NumCaptured() const
	{
		FScopeLock Lock(&LinesCS);
		return Lines.Num();
	}

	/** How many captured lines contain this substring. Counts LINES, never
	 *  Matches.Count - an earlier lane's sweep reported real evidence as zero
	 *  because it counted a regex object's match collection instead. */
	int32 NumContaining(const FString& Needle) const
	{
		FScopeLock Lock(&LinesCS);
		int32 Count = 0;
		for (const FString& Line : Lines)
		{
			if (Line.Contains(Needle))
			{
				++Count;
			}
		}
		return Count;
	}

	bool AnyContaining(const FString& Needle) const
	{
		return NumContaining(Needle) > 0;
	}

	/** The matching lines themselves, for a test that has to READ a number the
	 *  production code wrote rather than merely notice that it wrote something. */
	TArray<FString> LinesContaining(const FString& Needle) const
	{
		FScopeLock Lock(&LinesCS);
		TArray<FString> Out;
		for (const FString& Line : Lines)
		{
			if (Line.Contains(Needle))
			{
				Out.Add(Line);
			}
		}
		return Out;
	}

	void Reset()
	{
		FScopeLock Lock(&LinesCS);
		Lines.Reset();
	}

private:
	mutable FCriticalSection LinesCS;
	TArray<FString> Lines;
};

/** Attaches for the lifetime of one test body, the way the audio tests do it
 *  (GNAudioDirectorTests.cpp:939-950). */
struct FScopedSink
{
	FLogSink Sink;

	FScopedSink()
	{
		FOutputDeviceRedirector::Get()->AddOutputDevice(&Sink);
	}

	~FScopedSink()
	{
		FOutputDeviceRedirector::Get()->RemoveOutputDevice(&Sink);
	}
};

/**
 * THE POSITIVE CONTROL, AS A CALLABLE.
 *
 * `Needle` is a string the caller KNOWS is in the log - every caller below passes
 * one it has just caused. A capture that cannot find it was broken, so the caller
 * fails with one diagnostic instead of each of its assertions separately
 * reporting an empty string and pointing at production code.
 */
static void VerifyCaptureIsLive(FAutomationTestBase& Test, const FLogSink& Sink, const FString& Needle)
{
	Test.TestTrue(
		*FString::Printf(TEXT("POSITIVE CONTROL: the sink captured the known line '%s' - ")
			TEXT("without this, every log assertion in this body is vacuous"),
			*Needle),
		Sink.AnyContaining(Needle));
}

/**
 * Builds a UGNMenuSystem whose OUTER IS LEGAL.
 *
 * ⛔ THIS FUNCTION EXISTS BECAUSE `NewObject<UGNMenuSystem>()` IS A BUG, AND IT
 * IS NOT A SUBTLE ONE. UGNMenuSystem derives from UGameInstanceSubsystem
 * (GNMenuSystem.h:403), and a USubsystem declares `Within = GameInstance`
 * (Subsystem.h). An object constructed with the default outer
 * (/Script/CoreUObject.Package) therefore violates its own ClassWithin, and the
 * engine catches it:
 *
 *     Ensure condition failed: false  [UObjectGlobals.cpp:3321]
 *     Object None of class /Script/GrandpaNight.GNMenuSystem with ClassWithin of
 *     /Script/Engine.GameInstance was created in invalid Outer
 *     /Script/CoreUObject.Package!
 *
 * A handled ensure is recorded as a test ERROR, so the test FAILS - and it fails
 * for a reason that has nothing to do with what it is testing. That is the same
 * species as the fall-death phantom this project closed at 3771bca, and it has a
 * second, nastier face here:
 *
 * ⛔ ENSURES ARE REPORTED ONCE PER SITE. So whichever test constructed the menu
 * first FAILED, and every later test that did the same thing PASSED - three
 * tests, one real defect, and a green suite for two of them. The order the tests
 * happen to run in decided which one was honest. That is exactly the situation
 * where "the suite is green" stops meaning anything.
 *
 * The GameInstance is constructible on its own - no world, no viewport - which
 * is the same trick GNMainMenuGateTests.cpp:66 uses for the same class of need.
 */
static UGNMenuSystem* MakeMenuSystem()
{
	UGameInstance* const GameInstance = NewObject<UGameInstance>(GetTransientPackage());
	return (GameInstance != nullptr) ? NewObject<UGNMenuSystem>(GameInstance) : nullptr;
}

// ===========================================================================
// A cvar reader, and a restorer
// ===========================================================================

/** Reads a cvar, or reports it unregistered. Never writes - the same read-only
 *  discipline the production receipt keeps, and the reason these tests cannot
 *  become the thing that breaks another test. */
static int32 ReadCVar(const TCHAR* Name, bool& bOutRegistered)
{
	bOutRegistered = false;
	if (const IConsoleVariable* const Var = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		bOutRegistered = true;
		return Var->GetInt();
	}
	return 0;
}

/**
 * Restores cvars a test moved, at scope exit, from a saved copy.
 *
 * ⛔ THIS IS NOT DEFENSIVENESS, IT IS CORRECTNESS. These tests write REAL console
 * variables in a process that runs 200+ other tests after them. A GI test that
 * leaves r.ReflectionMethod=1 has changed the renderer for every test that
 * follows, and the resulting failure would be in someone else's file - the exact
 * shape of a bug this project has been bitten by repeatedly. The write is at
 * ECVF_SetByGameSetting, so restoring through Set() with the same priority
 * genuinely puts it back.
 */
struct FCVarRestorer
{
	void Remember(const TCHAR* InName)
	{
		bool bRegistered = false;
		const int32 Value = ReadCVar(InName, bRegistered);
		EConsoleVariableFlags Flags = ECVF_SetByCode;
		if (bRegistered)
		{
			if (const IConsoleVariable* const Var = IConsoleManager::Get().FindConsoleVariable(InName))
			{
				Flags = Var->GetFlags();
			}
		}
		Saved.Add({ InName, Value, bRegistered, Flags });
	}

	~FCVarRestorer()
	{
		for (const FSaved& Entry : Saved)
		{
			if (!Entry.bRegistered)
			{
				continue;
			}
			if (IConsoleVariable* const Var = IConsoleManager::Get().FindConsoleVariable(Entry.Name))
			{
				// ⛔ SETBYCODE, THEN PUT THE FLAGS BACK. Both halves are load-bearing
				// and the first one alone is a trap I fell into on the first attempt at
				// this file, so the failure is worth writing down exactly.
				//
				// ApplyNanite writes r.Nanite at `bGNNaniteSurfaceOwned ?
				// ECVF_SetByCode : ECVF_SetByGameSetting`
				// (GNGameUserSettings.cpp:1382-1383), and the surface becomes owned
				// the moment ApplyDLSS puts r.NGX.DLSS.Enable at SetByCode in the same
				// pass. So after a graphics apply these cvars are owned by SetByCode,
				// and a restore written at ECVF_SetByGameSetting is REFUSED:
				//
				//   Setting the console variable 'r.Lumen.HardwareRayTracing' with
				//   'SetByGameSetting' was ignored as it is lower priority than the
				//   previous 'SetByCode'.
				//
				// The obvious fix - restore at SetByCode so the write always wins - is
				// WORSE, and it is what the first version of this file did. SetByCode
				// is the HIGHEST priority, so restoring at it succeeds and then leaves
				// every one of those cvars flagged SetByCode for the rest of the
				// process. Every later menu write to them is then refused, and the
				// observable result was four rows logging
				//
				//   menu setting cvar row=GlobalIllumination name=r.Lumen.HardwareRayTracing
				//       before=1 after=1 changed=0
				//
				// which is a receipt truthfully reporting cvars that the player could no
				// longer move. A test that silently disables the thing it is testing,
				// for every test after it, is the exact hazard this class was written to
				// prevent - and it looked like a PRODUCT defect, because it produced one.
				//
				// So: write at SetByCode to win, then SetFlags back to what it was. That
				// restores the VALUE and the PRIORITY together, which is the only pair
				// that makes the cvar indistinguishable from untouched.
				Var->Set(Entry.Value, ECVF_SetByCode);
				Var->SetFlags(Entry.Flags);
			}
		}
	}

private:
	struct FSaved
	{
		const TCHAR* Name;
		int32 Value;
		bool bRegistered;
		/** The cvar's flags as found, PRIORITY BITS INCLUDED - see the destructor. */
		EConsoleVariableFlags Flags;
	};

	TArray<FSaved> Saved;
};

/**
 * Puts GameUserSettings.ini back exactly as it was found.
 *
 * ? WHY THIS IS NEEDED AT ALL. Driving a settings row through the menu calls
 * UGNMenuSystem::ApplyAndSaveSettings, which calls
 * UGameUserSettings::ApplySettings(false) - and ApplySettings SAVES. The file it
 * writes is Saved\Config\<Platform>\GameUserSettings.ini, the PLAYER's own
 * config: the same file that holds the DLSS preset, the resolution and the HDR
 * choice. A test that leaves it holding GI=LumenSW and shadows=CSM has silently
 * changed the next run's starting state, and the failure it causes will land in
 * whichever test reads those fields next, in a different file, on a different
 * day. This is the disk-side twin of FCVarRestorer and it exists for the same
 * reason.
 *
 * ⛔ AND IT IS SPECIFICALLY NOT THE DEFAULT-ENGINE-INI RULE. This lane's brief
 * forbids persisting a value over a deliberately-authored ini value, and the
 * concern there was GNGameUserSettings once writing 0 over an ini's 12, which
 * is why all 239 preserved DLSS observations read Default(0). That failure was
 * in DefaultEngine.ini and Config/ is not this lane's to touch. This guard is
 * about the OTHER file - the regenerated per-session one - and it restores
 * rather than avoiding, because the write happens inside engine code this lane
 * cannot intercept between ApplySettings and its SaveSettings.
 */
struct FUserConfigGuard
{
	FUserConfigGuard()
	{
		Path = FPaths::ProjectSavedDir() / TEXT("Config") / TEXT("WindowsEditor")
			/ TEXT("GameUserSettings.ini");
		bExisted = FFileHelper::LoadFileToString(Saved, *Path);
	}

	~FUserConfigGuard()
	{
		if (bExisted)
		{
			FFileHelper::SaveStringToFile(Saved, *Path);
		}
		else if (IFileManager::Get().FileExists(*Path))
		{
			// It did not exist before this test, so leaving it behind would be
			// creating state rather than restoring it.
			IFileManager::Get().Delete(*Path);
		}
	}

private:
	FString Path;
	FString Saved;
	bool bExisted = false;
};

// ===========================================================================
// TEST 1 - the row list, which is pure data and needs no settings object
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNReflexRowIsListed,
	"NightWithGrandpa.Settings.Reflex.RowIsListed",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNReflexRowIsListed::RunTest(const FString& Parameters)
{
	const UGNMenuSystem* const Menu = MakeMenuSystem();
	if (!TestNotNull(TEXT("a menu system was constructed"), Menu))
	{
		return false;
	}

	const TArray<EGNSettingKind> Rows = Menu->GetDiscreteSettingRows();

	// THE DEFECT, stated as the assertion that would have caught it. Before this
	// fix the list ended at PathTracing and this count was 0.
	const int32 ReflexCount = Rows.FilterByPredicate(
		[](const EGNSettingKind Kind) { return Kind == EGNSettingKind::Reflex; }).Num();

	TestEqual(TEXT("NVIDIA Reflex appears in the discrete row list exactly once"),
		ReflexCount, 1);

	// THE ORTHOGONAL CLAIM, and it is the one that stops this test from being a
	// single-purpose assertion that could be satisfied by a list which contains
	// Reflex and nothing else. Every enum member must be present exactly once: a
	// row dropped from this list is a setting the player cannot reach, which is
	// the defect that was just fixed, and a row listed twice is a settings screen
	// that renders one dropdown twice.
	const EGNSettingKind AllKinds[] = {
		EGNSettingKind::DisplayMode, EGNSettingKind::Resolution,
		EGNSettingKind::ResolutionScale, EGNSettingKind::VSync,
		EGNSettingKind::FrameRateLimit, EGNSettingKind::QualityTier,
		EGNSettingKind::HardwareRayTracing, EGNSettingKind::GlobalIllumination,
		EGNSettingKind::Reflections, EGNSettingKind::Shadows,
		EGNSettingKind::AntiAliasing, EGNSettingKind::RayReconstruction,
		EGNSettingKind::FrameGeneration, EGNSettingKind::HDROutput,
		EGNSettingKind::Reflex, EGNSettingKind::Nanite,
		EGNSettingKind::PathTracing
	};

	for (const EGNSettingKind Kind : AllKinds)
	{
		const int32 Count = Rows.FilterByPredicate(
			[Kind](const EGNSettingKind Row) { return Row == Kind; }).Num();
		TestEqual(
			*FString::Printf(TEXT("row %s appears exactly once"), *UEnum::GetValueAsString(Kind)),
			Count, 1);
	}

	// ⛔ THE ORDINAL IS A CONTRACT, NOT AN INCIDENT. EGNSettingKind's ordinals are
	// serialised into configs already on player disks - GNMenuSystem.h:239-247
	// says so in terms - so an enum member inserted mid-list silently re-labels
	// every saved row above it. This asserts the number the header claims for
	// Reflex, which is the one thing a future edit would break quietly.
	TestEqual(TEXT("Reflex is enum ordinal 14, as GNMenuSystem.h documents"),
		static_cast<int32>(EGNSettingKind::Reflex), 14);
	TestEqual(TEXT("Nanite is enum ordinal 15"),
		static_cast<int32>(EGNSettingKind::Nanite), 15);
	TestEqual(TEXT("PathTracing is enum ordinal 16"),
		static_cast<int32>(EGNSettingKind::PathTracing), 16);

	return true;
}

// ===========================================================================
// TEST 2 - DescribeSetting is armed, and both of its answers are checked
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNReflexRowIsDescribed,
	"NightWithGrandpa.Settings.Reflex.RowIsDescribed",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNReflexRowIsDescribed::RunTest(const FString& Parameters)
{
	const UGNMenuSystem* const Menu = MakeMenuSystem();
	if (!TestNotNull(TEXT("a menu system was constructed"), Menu))
	{
		return false;
	}

	const FGNSettingsRow Row = Menu->DescribeSetting(EGNSettingKind::Reflex);

	TestEqual(TEXT("the described row is the Reflex row, not a default"),
		Row.Kind, EGNSettingKind::Reflex);

	// ⛔ BOTH BRANCHES ARE FALSIFIABLE, AND NEITHER IS "SKIP". The prior shape of
	// this row is the one thing under test: with no arm in the switch it fell out
	// with bSelectable and Blocker already set to Available (:1400-1401) and an
	// EMPTY OptionValues - a dropdown claiming to work while offering nothing.
	// So the selectable branch demands options and a valid selection, and the
	// grey branch demands the blocker be the honest one. A row that is selectable
	// with no options still fails.
	if (Row.bSelectable)
	{
		TestTrue(TEXT("a selectable Reflex row offers at least two options"),
			Row.OptionValues.Num() >= 2);
		TestTrue(TEXT("the selected index is inside the option list"),
			Row.SelectedIndex >= 0 && Row.OptionValues.IsValidIndex(Row.SelectedIndex));
		TestEqual(TEXT("a selectable row is not simultaneously blocked"),
			Row.Blocker, EGNSettingBlocker::Available);

		// THE OPTIONS ARE THE ENUM'S OWN VALUES. GetSupportedReflexModes returns
		// EGN_ReflexMode, and the row stores their ordinals, so every option must
		// be a member of {Off, On, Boost}. A row offering "1, 2, 3" would be
		// writing an ordinal the cvar's own 0..2 range (StreamlineReflex.cpp:76-79)
		// does not have.
		for (const int32 Option : Row.OptionValues)
		{
			TestTrue(
				*FString::Printf(TEXT("option %d is a real EGN_ReflexMode"), Option),
				Option == static_cast<int32>(EGN_ReflexMode::Off)
				|| Option == static_cast<int32>(EGN_ReflexMode::On)
				|| Option == static_cast<int32>(EGN_ReflexMode::Boost));
		}
	}
	else
	{
		// Not "the test passed because nothing happened": a grey row must say WHY,
		// and the only two reasons this arm can give are the two it is written to
		// give. QueryFailed would mean the probe broke, which is a different bug.
		TestEqual(TEXT("a grey Reflex row is blocked on hardware, not on a failed probe"),
			Row.Blocker, EGNSettingBlocker::NotOnThisHardware);
		AddInfo(FString::Printf(
			TEXT("Reflex row is GREY on this machine (available=0 modes=%d). ")
			TEXT("That is the honest state, not a failure - see IsReflexAvailable, ")
			TEXT("which is only meaningful after engine init per ")
			TEXT("GNGameUserSettings.h:763-768."),
			Row.OptionValues.Num()));
	}

	return true;
}

// ===========================================================================
// TEST 3 - the POSITIVE CONTROL, on its own, with nothing else asserted
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNReflexLogPositiveControl,
	"NightWithGrandpa.Settings.Log.PositiveControlReachesTheCapture",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNReflexLogPositiveControl::RunTest(const FString& Parameters)
{
	FScopedSink Scoped;
	Scoped.Sink.Reset();

	UGNMenuSystem* const Menu = MakeMenuSystem();
	if (!TestNotNull(TEXT("a menu system was constructed"), Menu))
	{
		return false;
	}

	// ⛔ PATH TRACING, NOT REFLEX, AND THIS IS A CORRECTION MEASURED RATHER THAN
	// GUESSED. The first version of this test drove SelectSetting(Reflex, 0) and
	// asserted a refusal came back. It passed under -nullrhi and FAILED with RHI
	// up, for the best possible reason: under -nullrhi the Reflex row is grey
	// ("NVIDIA Reflex  (Not available on this hardware)") and refuses, while with
	// RHI up it is LIVE and COMMITS - which is the whole point of TASK 1, and the
	// test was written as though it were still broken.
	//
	// A control that only holds in one population is not a control. PathTracing is
	// refused in every population because DescribeSetting sets bSelectable = false
	// on it UNCONDITIONALLY - it is unreachable by construction and by no other
	// means, which is what makes it the right row to ask a guaranteed refusal of.
	Menu->SelectSetting(EGNSettingKind::PathTracing, 0);

	VerifyCaptureIsLive(*this, Scoped.Sink, TEXT("menu REFUSED"));
	VerifyCaptureIsLive(*this, Scoped.Sink, FLogSink::Marker());

	// AND THE SPECIFIC REFUSAL NAMED. Naming is what makes this a receipt rather
	// than a log line: a capture that matched "[GNLog]" alone could be satisfied
	// by any unrelated traffic in the process.
	TestTrue(TEXT("the capture holds a refusal that names this row"),
		Scoped.Sink.AnyContaining(TEXT("what=PathTracing")));

	// THE REFLEX ROW'S OWN STATE IS REPORTED, NOT ASSERTED - and that is the
	// correct treatment, because it is a property of the MACHINE and not of the
	// code. The same binary and the same row give two different answers by
	// design: grey with no RHI, live with it. Asserting either would make the
	// suite fail on the other hardware, and asserting nothing would hide the one
	// fact this lane most wanted to establish.
	{
		const FGNSettingsRow ReflexRow = Menu->DescribeSetting(EGNSettingKind::Reflex);
		AddInfo(FString::Printf(
			TEXT("Reflex row on THIS population: selectable=%d blocker=%d options=%d selected=%d. ")
			TEXT("Grey under -nullrhi, live with RHI up - see IsReflexAvailable and the ")
			TEXT("load-order caveat at GNGameUserSettings.h:763-768."),
			ReflexRow.bSelectable ? 1 : 0,
			static_cast<int32>(ReflexRow.Blocker),
			ReflexRow.OptionValues.Num(),
			ReflexRow.SelectedIndex));
	}

	return true;
}

// ===========================================================================
// TEST 4 - the four rows, and the cvars each one is supposed to own
// ===========================================================================
//
// ONE TEST, FOUR SETTINGS, ON PURPOSE. Split into four tests it would read as
// four independent claims; in one body the four receipts sit beside each other
// and a single run produces the before/after table the register has been asking
// for, instead of four disconnected numbers.
//
// THE ASSERTION IS AN EXACT VALUE, AND THAT IS THE POINT.
//
// The obvious weaker assertion is "the cvar changed", and it is worth saying why
// it is not used. It passes on a run where the writer was never called and the
// cvar already held the expected value, and it passes on a run where the row
// wrote the wrong thing and something else put it right. An exact value can do
// neither. It also cannot be satisfied by re-deriving the product inside the
// test, because the numbers below are quoted from the WRITE SITES rather than
// computed from a table this file invented:
//
//   GI          ApplyGIMode, GNGameUserSettings.cpp:1286-1313
//   Reflections ApplyReflectionsMode, :1322-1341
//   Shadows     ApplyShadowsMode,  :1396-1412 (after the VSM substitution)
//   Nanite      ApplyNanite,       :1380-1389 (GATED - see below)
//
// Each row is driven to TWO branches whose cvars DIFFER, and the branch pair is
// chosen from the write sites, not for convenience:
//
//   GI          LumenSW / LumenHW differ only in r.Lumen.HardwareRayTracing
//               (0 vs 1) - DynamicGlobalIlluminationMethod is 1 in both, so
//               asserting that one proves nothing about the branch.
//   Reflections ScreenSpace / RayTraced differ in r.ReflectionMethod (2 vs 1),
//               r.Lumen.Reflections.Allow (0 vs 1) and
//               r.Lumen.Reflections.HardwareRayTracing (0 vs 1).
//   Shadows     CSM / RayTraced differ only in r.RayTracing.Shadows (0 vs 1).
//               ⛔ VSM IS DELIBERATELY NOT ONE OF THE TWO. ApplyShadowsMode
//               substitutes CSM for VSM when the quality tier does not ask for
//               Nanite-class hardware (:1392-1395), so under -nullrhi a VSM
//               assertion would be asserting the substitution, not the row.
//               CSM and RayTraced are not substituted.
//
// ? ApplyGraphicsSettings() APPLIES ALL THREE ROWS ON EVERY CALL, because it
// reads all three fields and writes all three sets of cvars. So a block that
// changes GI also rewrites shadows and reflections to whatever those fields
// currently hold. That is harmless here - the restorer puts every cvar back - and
// it is named rather than discovered, because a reader seeing a reflections
// assertion move while reading the GI block would otherwise assume interference.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNGraphicsRowsWriteTheirCVars,
	"NightWithGrandpa.Settings.CVars.GraphicsRowsWriteTheirCVars",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNGraphicsRowsWriteTheirCVars::RunTest(const FString& Parameters)
{
	UGNGameUserSettings* const Settings = NewObject<UGNGameUserSettings>();
	if (!TestNotNull(TEXT("a settings object was constructed"), Settings))
	{
		return false;
	}

	// Every cvar named below is remembered BEFORE the first write, so scope exit
	// restores the process. These tests write REAL console variables in a process
	// that runs 200+ further tests, and a cvar left moved is a failure that lands
	// in somebody else's file.
	FCVarRestorer Restorer;
	for (const TCHAR* Name : {
		TEXT("r.DynamicGlobalIlluminationMethod"),
		TEXT("r.Lumen.HardwareRayTracing"),
		TEXT("r.Lumen.HardwareRayTracing.LightingMode"),
		TEXT("r.Lumen.TraceMeshSDFs.Allow"),
		TEXT("r.ReflectionMethod"),
		TEXT("r.Lumen.Reflections.Allow"),
		TEXT("r.Lumen.Reflections.HardwareRayTracing"),
		TEXT("r.Shadow.Virtual.Enable"),
		TEXT("r.RayTracing.Shadows"),
		TEXT("r.Nanite") })
	{
		Restorer.Remember(Name);
	}

	/** Assert a cvar holds an exact value, and say what it actually held. A bare
	 *  "expected 0, was 1" is the failure mode this project has been warned about:
	 *  twenty identical errors pointing at the game instead of at the fixture. */
	auto ExpectCVar = [this](const TCHAR* Name, int32 Expected)
	{
		bool bRegistered = false;
		const int32 Actual = ReadCVar(Name, bRegistered);
		if (!bRegistered)
		{
			AddError(FString::Printf(
				TEXT("cvar %s is NOT registered in this build, so the row's write to it ")
				TEXT("could not have happened. This is a distinct failure from a wrong ")
				TEXT("value and must not be reported as one."),
				Name));
			return;
		}
		TestEqual(
			*FString::Printf(TEXT("%s == %d"), Name, Expected),
			Actual, Expected);
		AddInfo(FString::Printf(TEXT("    %s = %d"), Name, Actual));
	};

	// ---------------------------------------------------------------- GI, SW
	Settings->SetGIMode(EGN_GIMode::LumenSW);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
	ExpectCVar(TEXT("r.Lumen.HardwareRayTracing"), 0);
	ExpectCVar(TEXT("r.Lumen.TraceMeshSDFs.Allow"), 1);

	// ---------------------------------------------------------------- GI, HW
	// THE MOVE. Everything above is identical in both branches except this cvar,
	// so it is the only one of the three that can distinguish a working GI row
	// from a GI row that only ever wrote DynamicGlobalIlluminationMethod.
	Settings->SetGIMode(EGN_GIMode::LumenHW);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.DynamicGlobalIlluminationMethod"), 1);
	ExpectCVar(TEXT("r.Lumen.HardwareRayTracing"), 1);
	ExpectCVar(TEXT("r.Lumen.HardwareRayTracing.LightingMode"), 0);
	ExpectCVar(TEXT("r.Lumen.TraceMeshSDFs.Allow"), 1);

	// ------------------------------------------------------ REFLECTIONS, SSR
	Settings->SetReflectionsMode(EGN_Reflections::ScreenSpace);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.ReflectionMethod"), 2);
	ExpectCVar(TEXT("r.Lumen.Reflections.Allow"), 0);
	ExpectCVar(TEXT("r.Lumen.Reflections.HardwareRayTracing"), 0);

	// ----------------------------------------------------- REFLECTIONS, RT
	Settings->SetReflectionsMode(EGN_Reflections::RayTraced);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.ReflectionMethod"), 1);
	ExpectCVar(TEXT("r.Lumen.Reflections.Allow"), 1);
	ExpectCVar(TEXT("r.Lumen.Reflections.HardwareRayTracing"), 1);

	// ------------------------------------------------------------ SHADOWS, CSM
	Settings->SetShadowsMode(EGN_Shadows::CSM);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.Shadow.Virtual.Enable"), 0);
	ExpectCVar(TEXT("r.RayTracing.Shadows"), 0);

	// -------------------------------------------------------- SHADOWS, RAYTRACED
	Settings->SetShadowsMode(EGN_Shadows::RayTraced);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.Shadow.Virtual.Enable"), 0);
	ExpectCVar(TEXT("r.RayTracing.Shadows"), 1);

	// ------------------------------------------------------------------- NANITE
	// ⛔ THIS ROW IS GATED, AND THE GATE IS THE OBSERVABLE. ApplyNanite writes
	// r.Nanite only when IsNaniteHardwareAvailable() (:1380-1384), and logs
	// "[GNLog] settings nanite SKIPPED" when it does not (:1387-1388). So on a
	// population with no RHI the honest result is that r.Nanite does NOT move,
	// and the line that says so is in the log.
	//
	// Both branches are asserted, so this is never vacuous: a skipped row is
	// caught by the SKIPPED line being present AND r.Nanite unchanged, and a
	// written row is caught by the line being absent AND r.Nanite holding the
	// requested value. Asserting only the requested value would fail the nullrhi
	// population for a reason that is the FIXTURE's environment and not the
	// product's behaviour; asserting nothing would pass on both and prove less
	// than the run is worth.
	{
		FScopedSink Scoped;

		bool bNaniteRegistered = false;
		const int32 NaniteBefore = ReadCVar(TEXT("r.Nanite"), bNaniteRegistered);
		Scoped.Sink.Reset();

		Settings->SetNaniteEnabled(false);
		Settings->ApplyGraphicsSettings();

		const bool bWasSkipped = Scoped.Sink.AnyContaining(TEXT("settings nanite SKIPPED"));
		bool bStillRegistered = false;
		const int32 NaniteAfter = ReadCVar(TEXT("r.Nanite"), bStillRegistered);

		TestTrue(TEXT("r.Nanite is registered in this build"), bNaniteRegistered);

		if (bWasSkipped)
		{
			TestEqual(
				TEXT("Nanite was SKIPPED for want of hardware, so r.Nanite did not move"),
				NaniteAfter, NaniteBefore);
			AddInfo(TEXT("r.Nanite row SKIPPED on this population (no Nanite hardware) - ")
				TEXT("the log line the apply emits was found, and r.Nanite held its value. ")
				TEXT("This is the documented gate at GNGameUserSettings.cpp:1380, not a defect."));
		}
		else
		{
			TestEqual(TEXT("r.Nanite was asked to go to 0 and is 0"),
				NaniteAfter, 0);

			Settings->SetNaniteEnabled(true);
			Settings->ApplyGraphicsSettings();
			ExpectCVar(TEXT("r.Nanite"), 1);
		}
	}

	return true;
}

// ===========================================================================
// TEST 5 - the receipt helper LOGS. The positive control for TEST 4's premise.
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuLogRefusalReachesTheCapture,
	"NightWithGrandpa.Settings.Log.MenuRefusalReachesTheCapture",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuLogRefusalReachesTheCapture::RunTest(const FString& Parameters)
{
	FScopedSink Scoped;
	Scoped.Sink.Reset();

	UGNMenuSystem* const Menu = MakeMenuSystem();
	if (!TestNotNull(TEXT("a menu system was constructed"), Menu))
	{
		return false;
	}

	// PathTracing is the row that is UNREACHABLE BY CONSTRUCTION - DescribeSetting
	// sets bSelectable = false unconditionally (GNMenuSystem.cpp, the PathTracing
	// case), so SelectSetting refuses at its row-unavailable guard whatever the
	// settings object says. Which makes it the one row whose refusal is
	// guaranteed in every population, including one where ResolveSettings()
	// happens to succeed.
	Menu->SelectSetting(EGNSettingKind::PathTracing, 0);

	VerifyCaptureIsLive(*this, Scoped.Sink, TEXT("menu REFUSED"));

	// THE REFUSAL IS NAMED, and naming is what makes this a receipt rather than a
	// log line. A capture that matched "[GNLog]" alone could be satisfied by any
	// unrelated traffic in the process; this requires the row name AND the reason
	// the switch writes for it.
	TestTrue(TEXT("the capture holds a refusal that names this row"),
		Scoped.Sink.AnyContaining(TEXT("what=PathTracing")));
	TestTrue(TEXT("the capture holds the row-unavailable reason"),
		Scoped.Sink.AnyContaining(TEXT("row-unavailable")));

	// AND THE POSITIVE CONTROL ON ITSELF: the number of captured lines must be
	// non-zero AND at least one must be this test's. Zero captured lines with zero
	// assertions would be a green test that measured nothing, which is the failure
	// this whole fixture exists to make impossible.
	TestTrue(TEXT("the capture is non-empty"),
		Scoped.Sink.NumCaptured() > 0);
	AddInfo(FString::Printf(TEXT("captured %d [GNLog] lines"), Scoped.Sink.NumCaptured()));

	return true;
}

// ===========================================================================
// TEST 6 - the RECEIPT, driven through the real menu, and CROSS-CHECKED
// ===========================================================================
//
// THIS IS THE TEST THAT CLOSES THE REGISTER'S FOUR UNVERIFIED ROWS.
//
// Tests 3 and 5 prove the log sink works. Test 4 proves the four rows write
// their cvars, by calling the settings class directly. Neither proves that a
// PLAYER toggling the row produces a log line - which is the actual gap, and
// the reason the prior lane could not close it: SetGNCVarInt logs only on
// refusal, so the four rows had no positive evidence and no amount of reading
// the log could produce any.
//
// GNMenuSystem::CommitRow now logs one line per cvar per row, carrying before
// and after. This test drives all four rows through UGNMenuSystem::SelectSetting
// - the exact call the settings screen makes - and then does the one thing that
// turns "a line appeared" into evidence:
//
//   ⛔ IT PARSES THE `after=` NUMBER THE PRODUCTION CODE WROTE AND COMPARES IT
//   TO WHAT THE CVAR ACTUALLY HOLDS. A receipt that logs a plausible-looking
//   number nobody checked is exactly the kind of false claim this project has
//   retracted nine times. If LogRowCVarEffect were reading the wrong cvar, or
//   reporting its own argument instead of the engine's value, or writing the
//   before value into the after field, this fails.
//
// Two rows are expected to be grey under -nullrhi and are handled by NAME
// rather than by index, so the test does not depend on which rows this machine
// can render.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuRowsEmitCVarReceipts,
	"NightWithGrandpa.Settings.CVars.MenuRowsEmitCVarReceipts",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuRowsEmitCVarReceipts::RunTest(const FString& Parameters)
{
	// The disk guard goes FIRST, before anything can write. ApplySettings saves.
	FUserConfigGuard ConfigGuard;

	FScopedSink Scoped;
	Scoped.Sink.Reset();

	UGNMenuSystem* const Menu = MakeMenuSystem();
	if (!TestNotNull(TEXT("a menu system was constructed"), Menu))
	{
		return false;
	}

	// THE POSITIVE CONTROL COMES FIRST, and it is the same control the other two
	// tests use: a refusal this project's own code emits on purpose. If the sink
	// cannot hold that line, nothing below it means anything - and saying so here
	// means one diagnostic instead of four rows of "expected a line, got nothing".
	Menu->SelectSetting(EGNSettingKind::PathTracing, 0);
	VerifyCaptureIsLive(*this, Scoped.Sink, TEXT("menu REFUSED"));

	struct FReceiptUnderTest
	{
		EGNSettingKind Kind;
		const TCHAR* RowLogName;
		const TCHAR* ProbeCVar;
	};

	const FReceiptUnderTest Rows[] = {
		{ EGNSettingKind::GlobalIllumination, TEXT("GlobalIllumination"),
			TEXT("r.DynamicGlobalIlluminationMethod") },
		{ EGNSettingKind::Reflections,		TEXT("Reflections"),
			TEXT("r.ReflectionMethod") },
		{ EGNSettingKind::Shadows,			TEXT("Shadows"),
			TEXT("r.RayTracing.Shadows") },
		{ EGNSettingKind::Nanite,			TEXT("Nanite"),
			TEXT("r.Nanite") },
	};

	int32 RowsProven = 0;

	for (const FReceiptUnderTest& Row : Rows)
	{
		const FGNSettingsRow Described = Menu->DescribeSetting(Row.Kind);

		if (!Described.bSelectable)
		{
			// Reported, not skipped silently, and not counted as proven. A grey
			// row is the honest state on a machine that cannot render the feature,
			// and pretending otherwise is the move this project keeps retracting.
			AddInfo(FString::Printf(
				TEXT("row %s is GREY here (blocker enum %d), so no receipt can be asked of it"),
				Row.RowLogName, static_cast<int32>(Described.Blocker)));
			continue;
		}

		// Choose the option the row is NOT on, so the apply has something to do.
		// Selecting the current value would produce a receipt with changed=0 on
		// every cvar, which is a valid log line and a useless test.
		int32 TargetOption = 0;
		for (int32 Index = 0; Index < Described.OptionValues.Num(); ++Index)
		{
			if (Index != Described.SelectedIndex
				&& Described.OptionValues[Index] != Described.UnavailableIndex)
			{
				TargetOption = Index;
				break;
			}
		}

		const bool bCommitted = Menu->SelectSetting(Row.Kind, TargetOption);
		TestTrue(
			*FString::Printf(TEXT("row %s commits option %d"), Row.RowLogName, TargetOption),
			bCommitted);

		// THE RECEIPT MUST BE THERE, one line per cvar the row owns.
		const FString Needle = FString::Printf(TEXT("menu setting cvar row=%s"), Row.RowLogName);
		const int32 ReceiptLines = Scoped.Sink.NumContaining(Needle);
		TestTrue(
			*FString::Printf(TEXT("row %s emitted at least one per-cvar receipt line"), Row.RowLogName),
			ReceiptLines > 0);

		if (ReceiptLines == 0)
		{
			continue;
		}

		// AND THE TRUTHFULNESS CROSS-CHECK. Find the receipt line for the probe
		// cvar and read the number the production code put in `after=`.
		int32 Verified = 0;
		for (const FString& Line : Scoped.Sink.LinesContaining(Needle))
		{
			if (!Line.Contains(FString::Printf(TEXT("name=%s"), Row.ProbeCVar)))
			{
				continue;
			}

			FString AfterToken;
			TArray<FString> Tokens;
			Line.ParseIntoArray(Tokens, TEXT(" "), false);
			for (const FString& Token : Tokens)
			{
				if (Token.StartsWith(TEXT("after=")))
				{
					AfterToken = Token;
					break;
				}
			}
			if (AfterToken.IsEmpty())
			{
				continue;
			}

			const int32 Logged = FCString::Atoi(*AfterToken.RightChop(6));

			bool bRegistered = false;
			const int32 Live = ReadCVar(Row.ProbeCVar, bRegistered);

			AddInfo(FString::Printf(
				TEXT("row=%s %s : receipt after=%d, cvar holds %d (registered=%d)"),
				Row.RowLogName, Row.ProbeCVar, Logged, Live, bRegistered ? 1 : 0));

			// ⛔ THE ASSERTION. The receipt's own number, against the engine's.
			TestEqual(
				*FString::Printf(
					TEXT("row %s receipt reports the value %s ACTUALLY holds after the apply"),
					Row.RowLogName, Row.ProbeCVar),
				Logged, Live);
			++Verified;
		}

		TestTrue(
			*FString::Printf(
				TEXT("row %s produced a cross-checkable receipt for %s"),
				Row.RowLogName, Row.ProbeCVar),
			Verified > 0);

		if (Verified > 0)
		{
			++RowsProven;
		}
	}

	// THE HEADLINE. Not "some rows" - a number, and a floor that would fail if
	// the receipt regressed to logging nothing. Three is the floor rather than
	// four because one of the four (Nanite) is hardware-gated and the machine
	// this suite runs on is not guaranteed to have the hardware; GI, reflections
	// and shadows are gated on nothing.
	AddInfo(FString::Printf(TEXT("rows with a proven before/after receipt: %d of 4"), RowsProven));
	TestTrue(
		TEXT("at least three of the four rows produced a truthful before/after receipt"),
		RowsProven >= 3);

	return true;
}

} // namespace GNReflexRowTests

#endif // WITH_DEV_AUTOMATION_TESTS
