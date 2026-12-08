// Night with Grandpa - the Reflex row, and the four cvar receipts nobody had.
//
// WHY THIS FILE EXISTS
// ====================
// Two gaps, one file, because they share an instrument.
//
// 1. THE ROW. EGNSettingKind::Reflex is ordinal 14 (GNMenuSystem.h:248) and the
//    entire surface behind it existed and worked - IsReflexAvailable,
//    GetSupportedReflexModes, GetReflexMode, SetReflexMode, GetAppliedReflexMode,
//    ApplyReflexSettings (GNGameUserSettings.h:859-932). GNSettingKindName even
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
//    mismatch (GNGameUserSettings.cpp:699-741). On SUCCESS it returns true and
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
#include "CoreGlobals.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/Paths.h"
#include "Engine/GameInstance.h"

#include "GNGameUserSettings.h"
#include "GNMenuSystem.h"
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage())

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
				// (GNGameUserSettings.cpp:1788-1789), and the surface becomes owned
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

/**
 * Puts the LIVE settings object's fields back, which neither guard above touches.
 *
 * ⛔ THE INI IS NOT THE OBJECT, AND THE CVARS ARE NOT THE OBJECT EITHER.
 * UGNMenuSystem::SelectSetting commits through UGNGameUserSettings::GetGNSettings()
 * (GNMenuSystem.cpp:1497-1503), and CommitRow writes the in-memory fields
 * (GIMode / ReflectionsMode / ShadowsMode / bNaniteEnabled) before it applies and
 * saves. FUserConfigGuard puts the FILE back and FCVarRestorer puts the CVARS
 * back; without this guard the process keeps the choices this test made, and the
 * next menu/settings test - in another file, later in the same run - reads state
 * it never set up. That is the same defect shape as the cvar leak FCVarRestorer
 * was written for, one layer up.
 *
 * Restoring the FIELD is enough for what a later test reads (DescribeSetting's
 * SelectedIndex comes from the field), and no apply is run here: an apply would
 * rewrite the cvars AFTER FCVarRestorer has already restored them.
 *
 * ⚠ RESIDUE THAT CANNOT BE RESTORED: SetNaniteEnabled also marks the Nanite
 * SURFACE as project-owned (`bGNNaniteSurfaceOwned`), and that flag is private
 * with no setter. It is left as the commit set it. The value it changes - which
 * priority the next r.Nanite write uses - is a legitimate state for a player's
 * machine to be in, and the direct-write test at :847-870 already accepts the
 * same residue.
 */
struct FUserSettingsFieldGuard
{
	FUserSettingsFieldGuard()
	{
		UGNGameUserSettings* const Live = UGNGameUserSettings::GetGNSettings();
		if (Live == nullptr)
		{
			return;
		}
		Settings = Live;
		GIMode = Live->GetGIMode();
		ReflectionsMode = Live->GetReflectionsMode();
		ShadowsMode = Live->GetShadowsMode();
		bNaniteEnabled = Live->IsNaniteEnabled();
		bValid = true;
	}

	~FUserSettingsFieldGuard()
	{
		if (!bValid)
		{
			return;
		}
		Settings->SetGIMode(GIMode);
		Settings->SetReflectionsMode(ReflectionsMode);
		Settings->SetShadowsMode(ShadowsMode);
		Settings->SetNaniteEnabled(bNaniteEnabled);
	}

private:
	UGNGameUserSettings* Settings = nullptr;
	EGN_GIMode GIMode = EGN_GIMode::LumenSW;
	EGN_Reflections ReflectionsMode = EGN_Reflections::ScreenSpace;
	EGN_Shadows ShadowsMode = EGN_Shadows::CSM;
	bool bNaniteEnabled = true;
	bool bValid = false;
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
	//
	// ⛔ THE EXPECTED MEMBERS COME FROM THE REFLECTED ENUM, NOT FROM A HAND COPY.
	// The previous version listed the 17 names in an AllKinds[] array, which is
	// this exact defect one level up: a new EGNSettingKind member would be missing
	// from BOTH the row list and the copy, the loop would never look for it, and
	// the test would stay green while the player lost a setting. Reflection cannot
	// drift from the enum because it IS the enum.
	const UEnum* const KindEnum = StaticEnum<EGNSettingKind>();
	if (!TestNotNull(TEXT("EGNSettingKind is reflected"), KindEnum))
	{
		return false;
	}

	// No _MAX sentinel exists for this enum (the generated FOREACH_ENUM_ list has
	// 17 entries and no trailing MAX), but skip one defensively rather than
	// assume: a future UHT change must not turn this loop into a false failure.
	int32 ReflectedKinds = 0;
	for (int32 Index = 0; Index < KindEnum->NumEnums(); ++Index)
	{
		const FString Name = KindEnum->GetNameStringByIndex(Index);
		if (Name.EndsWith(TEXT("_MAX")))
		{
			continue;
		}
		++ReflectedKinds;
		const EGNSettingKind Kind = static_cast<EGNSettingKind>(KindEnum->GetValueByIndex(Index));
		const int32 Count = Rows.FilterByPredicate(
			[Kind](const EGNSettingKind Row) { return Row == Kind; }).Num();
		TestEqual(
			*FString::Printf(TEXT("row %s appears exactly once"), *Name),
			Count, 1);
	}

	// The other direction: a row that is not a reflected member cannot be caught by
	// a loop OVER the enum, so the totals must match. Together with "each member
	// exactly once" this leaves no room for an extra or duplicated row.
	TestEqual(TEXT("the row list has one entry per reflected enum member"),
		Rows.Num(), ReflectedKinds);

	// ⛔ THE ORDINAL IS A CONTRACT, NOT AN INCIDENT. EGNSettingKind's ordinals are
	// serialised into configs already on player disks - GNMenuSystem.h:241-248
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
			TEXT("GNGameUserSettings.h:833-835."),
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
			TEXT("load-order caveat at GNGameUserSettings.h:833-835."),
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
//   GI          the GI switch in ApplyGraphicsSettings
//   Reflections the reflections switch in the same function
//   Shadows     the shadows switch there (after the VSM substitution)
//   Nanite      the Nanite block there (GATED - see below)
//
// Each row is driven to TWO branches whose cvars DIFFER, and the branch pair is
// chosen from the write sites, not for convenience:
//
//   GI          LumenSW / LumenHW differ only in r.Lumen.HardwareRayTracing
//               (0 vs 1) - DynamicGlobalIlluminationMethod is 1 in both, so
//               asserting that one proves nothing about the branch.
//   Reflections ScreenSpace / RayTraced differ in r.ReflectionMethod (2 vs 1)
//               and r.Lumen.Reflections.Allow (0 vs 1). 5.9 has no per-reflection
//               hardware cvar: the backend is the SHARED r.Lumen.HardwareRayTracing,
//               and the RT block below proves the row still delivers hardware by
//               racing a GI LumenSW write against it in the SAME apply: the
//               reconciliation coerces the GI row to LumenHW (the row touched
//               last wins) and the GI arm writes 1. The RayTraced arm writes no
//               backend switch itself — D3 removed its duplicate write, which
//               was guaranteed redundant by that same reconciliation.
//   Shadows     CSM / RayTraced differ only in r.RayTracing.Shadows (0 vs 1).
//               ⛔ VSM IS DELIBERATELY NOT ONE OF THE TWO. ApplyShadowsMode
//               substitutes CSM for VSM when the quality tier does not ask for
//               Nanite-class hardware (:1486-1489), so under -nullrhi a VSM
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
	// ⛔ PIN REFLECTIONS TO Lumen FIRST. Two independent reasons, and the second
	// one is newer than the comment this replaced:
	//   1. The production RayTraced arm writes the SHARED
	//      r.Lumen.HardwareRayTracing=1 (the RayTraced arm of the reflections
	//      switch). Without a pin it can re-assert the backend AFTER the GI arm
	//      wrote 0 — the same-apply race the RT block below is about.
	//   2. The reconciliation at the top of ApplyGraphicsSettings resolves
	//      GI=LumenSW + RayTraced in favour of whichever row was touched LAST.
	//      This block touches GI last, so leaving Reflections on RayTraced would
	//      make the apply coerce the REFLECTIONS field (and log it) instead of
	//      exercising the GI-SW arm these assertions are about.
	// The Lumen arm writes no backend switch, so the value the GI arm left is the
	// one that survives.
	Settings->SetReflectionsMode(EGN_Reflections::Lumen);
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
	// ⛔ THE ASSERTION IS THAT THE SHARED SWITCH STILL HOLDS 1. The GI-HW block
	// above left it at 1, and the GI row rewrites it to 1 again in this apply.
	// SSR writes no backend switch at all, so 1 is what the reflections row
	// leaves behind — evidence it did not touch the backend. If the SSR arm
	// wrote 0, it would land after the GI arm and this assertion would catch it.
	Settings->SetReflectionsMode(EGN_Reflections::ScreenSpace);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.ReflectionMethod"), 2);
	ExpectCVar(TEXT("r.Lumen.Reflections.Allow"), 0);
	ExpectCVar(TEXT("r.Lumen.HardwareRayTracing"), 1);

	// ----------------------------------------------------- REFLECTIONS, RT
	// ⛔ THE ROW TOUCHED LAST WINS THE SHARED BACKEND, and this block pins the
	// assertion to that rule. SetReflectionsMode runs AFTER SetGIMode here, so
	// bGILumenBackendChosen is false at the apply and the reconciliation at the
	// top of ApplyGraphicsSettings resolves GI=LumenSW + RayTraced by coercing
	// GIMode to LumenHW. The coerced GI arm then writes the shared switch to 1 —
	// the RayTraced arm writes no backend switch at all (D3) — so the assertion
	// records the rule's outcome (the reflections row's hardware intent
	// survives) rather than a race between two writers. Swap the two setters and
	// the other branch runs: Reflections is coerced to Lumen and this cvar ends
	// at 0. 5.9 has no per-reflection backend cvar, so the shared switch is the
	// only place this row's hardware intent can exist.
	Settings->SetGIMode(EGN_GIMode::LumenSW);
	Settings->SetReflectionsMode(EGN_Reflections::RayTraced);
	Settings->ApplyGraphicsSettings();

	ExpectCVar(TEXT("r.ReflectionMethod"), 1);
	ExpectCVar(TEXT("r.Lumen.Reflections.Allow"), 1);
	ExpectCVar(TEXT("r.Lumen.HardwareRayTracing"), 1);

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
	// r.Nanite only when IsNaniteHardwareAvailable() (:1474-1478), and logs
	// "[GNLog] settings nanite SKIPPED" when it does not (:1481-1482). So on a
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
				TEXT("This is the documented Nanite gate in ApplyGraphicsSettings, not a defect."));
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

	// ⛔ AND SO DO THE OTHER TWO. This test does not merely read the receipt: it
	// commits four rows, which writes the LIVE settings fields, the cvars and then
	// SAVES. Without these guards the rest of the process inherits this test's GI,
	// reflections, shadows and Nanite choices. Remembered before the first write,
	// restored at scope exit. (The old version had the disk guard only, because the
	// cvar leak was fixed in test 4 and never carried over here.)
	FUserSettingsFieldGuard FieldGuard;
	FCVarRestorer Restorer;
	for (const TCHAR* Name : {
		TEXT("r.DynamicGlobalIlluminationMethod"),
		TEXT("r.Lumen.HardwareRayTracing"),
		TEXT("r.Lumen.HardwareRayTracing.LightingMode"),
		TEXT("r.Lumen.TraceMeshSDFs.Allow"),
		TEXT("r.ReflectionMethod"),
		TEXT("r.Lumen.Reflections.Allow"),
		TEXT("r.Shadow.Virtual.Enable"),
		TEXT("r.RayTracing.Shadows"),
		TEXT("r.Nanite") })
	{
		Restorer.Remember(Name);
	}

	// What the QUALITY TIER substitution does to the shadows row, sampled once:
	// below Low, ApplyGraphicsSettings rewrites a VSM request as CSM
	// (the EffectiveShadows coercion in ApplyGraphicsSettings), so selecting VSM while CSM is current
	// legitimately produces changed=0 on every shadows cvar. That is the ONE
	// documented no-op this test must accept, and only on a Low-tier machine.
	const UGNGameUserSettings* const LiveSettings = UGNGameUserSettings::GetGNSettings();
	const bool bLowTier = LiveSettings != nullptr
		&& LiveSettings->GetQualityTier() == EGN_QualityTier::Low;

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
		// Selecting the current value produces a receipt with changed=0 on every
		// cvar, which is a valid log line and a useless test.
		//
		// ⛔ AND THE OPTION MUST EXIST, which the old version never checked: it
		// defaulted TargetOption to 0, so a row already on option 0 selected ITSELF
		// and the test accepted the resulting changed=0 receipt as proof. INDEX_NONE
		// plus an assertion turns "no other option" into a failure of this test
		// rather than into a silently vacuous row.
		int32 TargetOption = INDEX_NONE;
		for (int32 Index = 0; Index < Described.OptionValues.Num(); ++Index)
		{
			if (Index != Described.SelectedIndex
				&& Described.OptionValues[Index] != Described.UnavailableIndex)
			{
				TargetOption = Index;
				break;
			}
		}
		if (!TestTrue(
			*FString::Printf(TEXT("row %s offers an available option it is not already on"),
				Row.RowLogName),
			TargetOption != INDEX_NONE))
		{
			continue;
		}

		const int32 SelectedValue = Described.OptionValues.IsValidIndex(Described.SelectedIndex)
			? Described.OptionValues[Described.SelectedIndex]
			: -1;
		const int32 TargetValue = Described.OptionValues[TargetOption];

		// The quality-tier substitution: on a Low-tier machine ApplyGraphicsSettings
		// rewrites a VSM request as CSM (the EffectiveShadows coercion in ApplyGraphicsSettings), so
		// selecting VSM while CSM is current writes the value that is already there.
		// The receipt then truthfully reads changed=0 on every line, and that is not
		// a defect - it is the substitution. Narrow on purpose: only Shadows, only on
		// Low, and only when neither side is RayTraced.
		const bool bShadowSubstitutionNoOp = Row.Kind == EGNSettingKind::Shadows && bLowTier
			&& SelectedValue != static_cast<int32>(EGN_Shadows::RayTraced)
			&& TargetValue != static_cast<int32>(EGN_Shadows::RayTraced)
			&& (SelectedValue == static_cast<int32>(EGN_Shadows::VSM)
				|| TargetValue == static_cast<int32>(EGN_Shadows::VSM));

		// The Nanite skip is the other documented no-op: when the hardware probe
		// fails, ApplyNanite logs "settings nanite SKIPPED" and writes nothing
		// (the nanite SKIPPED path in ApplyGraphicsSettings). Sampled on the sink BEFORE the commit,
		// so only a skip emitted by THIS row counts.
		const int32 NaniteSkipsBefore =
			Scoped.Sink.NumContaining(TEXT("settings nanite SKIPPED"));

		const bool bCommitted = Menu->SelectSetting(Row.Kind, TargetOption);
		TestTrue(
			*FString::Printf(TEXT("row %s commits option %d"), Row.RowLogName, TargetOption),
			bCommitted);
		const bool bNaniteSkippedDuringRow = Row.Kind == EGNSettingKind::Nanite
			&& Scoped.Sink.NumContaining(TEXT("settings nanite SKIPPED")) > NaniteSkipsBefore;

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
		// cvar and read the number the production code put in `after=` — and, over
		// every line the row emitted, whether the apply actually MOVED anything.
		//
		// ⛔ `changed=` WAS NEVER ASSERTED BEFORE, and that was the hole. A receipt
		// that logs before == after == live passed this test while the setting did
		// nothing — and the shipped run's GI probe IS that line (before=1 after=1
		// changed=0). The fix has two halves: the cross-check below stays, and the
		// row must additionally show at least one changed=1 line, unless the machine
		// makes the row a documented no-op.
		auto TokenInt = [](const FString& Line, const TCHAR* Prefix) -> int32
		{
			TArray<FString> Tokens;
			Line.ParseIntoArray(Tokens, TEXT(" "), false);
			for (const FString& Token : Tokens)
			{
				if (Token.StartsWith(Prefix))
				{
					return FCString::Atoi(*Token.RightChop(FCString::Strlen(Prefix)));
				}
			}
			return 0;
		};

		int32 Verified = 0;
		int32 ChangedLines = 0;
		for (const FString& Line : Scoped.Sink.LinesContaining(Needle))
		{
			if (TokenInt(Line, TEXT("changed=")) != 0)
			{
				++ChangedLines;
			}
			if (!Line.Contains(FString::Printf(TEXT("name=%s"), Row.ProbeCVar)))
			{
				continue;
			}
			if (!Line.Contains(TEXT("after=")))
			{
				continue;
			}

			const int32 Logged = TokenInt(Line, TEXT("after="));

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

		const bool bDocumentedNoOp = bShadowSubstitutionNoOp || bNaniteSkippedDuringRow;
		AddInfo(FString::Printf(
			TEXT("row=%s changed-lines=%d of %d%s"),
			Row.RowLogName, ChangedLines, ReceiptLines,
			bDocumentedNoOp ? TEXT(" (documented no-op on this machine)") : TEXT("")));
		TestTrue(
			*FString::Printf(
				TEXT("row %s actually moved a cvar it owns%s"),
				Row.RowLogName,
				bDocumentedNoOp ? TEXT(", or is a documented no-op on this machine") : TEXT("")),
			ChangedLines > 0 || bDocumentedNoOp);

		if (Verified > 0 && (ChangedLines > 0 || bDocumentedNoOp))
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

// ===========================================================================
// TEST 7 — THE BOOT SEQUENCE (BUG-1)
// ===========================================================================
//
// THE DEFECT THIS REPLAYS, end to end. UEngine::CreateGameUserSettings
// (UnrealEngine.cpp:17353-17355) constructs the object, calls SetToDefaults()
// and then LoadSettings(). LoadSettings is LoadConfig only (GameUserSettings.cpp
// :628), and LoadConfig imports a key ONLY when the ini contains it
// (Obj.cpp:3187-3194) — an absent key keeps whatever the object already holds.
// Before the ownership fix SetToDefaults() wrote bGNDLSSSurfaceOwned=true on
// EVERY boot, so a pre-fix GameUserSettings.ini (which has no such key) kept
// that true. The profile loaded PLAYER-owned, the owner branch applied its
// stale AA row, and SaveConfig persisted the handover.
//
// The fix has two halves, and this test pins both:
//
//   * The LATCH is mid-session only. SetToDefaults runs at boot with
//     GIsRunning false (LaunchEngineLoop.cpp:5068 sets it after every module
//     phase), and a menu Restore Defaults runs with it true.
//   * A persisted `true` needs GNDLSSOwnershipSchema to be current, because
//     the pre-fix build wrote `true` from SetToDefaults on every boot and that
//     value therefore proves nothing.
//
// The replay is the engine's own call order on a fresh object and a temp ini:
//
//   construct -> SetToDefaults() -> LoadConfig(GetClass(), *TempIni)
//
// Four cases, and the first two are the required pair:
//
//   A  no ownership key at all (a real pre-fix profile)        -> CONFIG-owned
//   B  ownership key + current schema (a real player choice)   -> PLAYER-owned
//   C  ownership key WITHOUT the schema (what the pre-fix
//      build wrote on every boot)                              -> CONFIG-owned
//   D  a mid-session Restore Defaults (GIsRunning true)        -> PLAYER-owned
//
// ⛔ ON THE PRE-FIX CODE, A AND C FAIL ON THEIR `GetAAMode()` ASSERTIONS: the
// owner branch returns the persisted TSR row instead of the live cvar (TAA).
// That is the fail-first property of this test, and it is behavioural rather
// than a compile-time one — the flag getter is new API, so the raw-flag
// assertions could not have existed before the fix.
//
// The temp ini has to be loaded into GConfig first: LoadConfig is a SILENT
// no-op for a filename that is not already a branch (Obj.cpp:3285 returns early
// when `ConfigSystem->Find(ConfigFilename) == nullptr`). A test that skipped
// that step would compare SetToDefaults' own values with themselves.
//
// The live state is forced to DLSS off + engine-native TAA (r.AntiAliasingMethod
// = 2), which is what ReadLiveAAState maps to EGN_AAMode::TAA. The persisted
// rows are TSR (A, C) and Off (B), so "read the live cvars" and "read the
// persisted row" can never be confused.

namespace
{
	/** The boot/session boundary SetToDefaults keys on, swapped for one scope.
	 *  The test is not lying to the product about the world: the engine's own
	 *  boot construction really does run before LaunchEngineLoop.cpp:5068 sets
	 *  this, and automation tests run after it. */
	struct FScopedGIsRunning
	{
		bool bSaved = false;
		explicit FScopedGIsRunning(bool bInValue) : bSaved(GIsRunning) { GIsRunning = bInValue; }
		~FScopedGIsRunning() { GIsRunning = bSaved; }
	};

	/** A temp GameUserSettings ini that is a real GConfig branch for its scope. */
	struct FScopedTempGameUserSettingsIni
	{
		FString Path;
		bool bLoaded = false;

		explicit FScopedTempGameUserSettingsIni(const FString& Body)
		{
			Path = FPaths::CreateTempFilename(*FPaths::ProjectSavedDir(), TEXT("GNOwnership"), TEXT(".ini"));
			// FPaths::CreateTempFilename only RESERVES a path — it does not create
			// the file (Paths.cpp:1704 loops while the file exists). Write it.
			if (!FFileHelper::SaveStringToFile(Body, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
			{
				return;
			}
			GConfig->LoadFile(Path);
			bLoaded = (GConfig->Find(Path) != nullptr);
		}

		~FScopedTempGameUserSettingsIni()
		{
			if (!Path.IsEmpty())
			{
				GConfig->UnloadFile(Path);
				IFileManager::Get().Delete(*Path, false, true, true);
			}
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDLSSOwnershipBootSequence,
	"NightWithGrandpa.Settings.Ownership.PreFixProfileLoadsConfigOwned",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNDLSSOwnershipBootSequence::RunTest(const FString& Parameters)
{
	FCVarRestorer Restorer;
	Restorer.Remember(TEXT("r.AntiAliasingMethod"));
	Restorer.Remember(TEXT("r.NGX.DLSS.Enable"));

	// The live state the config-owned branch must report. 2 = TAA in
	// EAntiAliasingMethod (SceneUtils.h:44), which ReadLiveAAState maps to
	// EGN_AAMode::TAA. DLSS's enable switch must read 0 first, or
	// ReadLiveAAState returns the representative DLSS row instead.
	if (IConsoleVariable* const Enable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.Enable")))
	{
		Enable->Set(0, ECVF_SetByCode);
	}
	IConsoleVariable* const Method = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod"));
	if (!TestNotNull(TEXT("r.AntiAliasingMethod is registered, so live AA state is measurable"), Method))
	{
		return false;
	}
	Method->Set(2, ECVF_SetByCode);
	TestEqual(TEXT("the live AA method the config-owned path reads is TAA"), Method->GetInt(), 2);

	auto ReplayBoot = [this](const TCHAR* Label, const FString& IniBody) -> UGNGameUserSettings*
	{
		UGNGameUserSettings* const Settings = NewObject<UGNGameUserSettings>();
		if (!TestNotNull(*FString::Printf(TEXT("%s: a settings object was constructed"), Label), Settings))
		{
			return nullptr;
		}

		FScopedTempGameUserSettingsIni Ini(IniBody);
		if (!TestTrue(*FString::Printf(TEXT("%s: the temp ini is a live GConfig branch"), Label), Ini.bLoaded))
		{
			return nullptr;
		}

		// The engine's own order, and its own GIsRunning value.
		// Access is checked on the STATIC type of the call: UGNGameUserSettings's
		// override is protected (the engine hook and Restore Defaults are its two
		// callers), but UGameUserSettings's own SetToDefaults is public
		// (GameUserSettings.h:333, public section at :42), and virtual dispatch
		// still reaches the override through the base pointer.
		FScopedGIsRunning BootBoundary(false);
		static_cast<UGameUserSettings*>(Settings)->SetToDefaults();
		Settings->LoadConfig(Settings->GetClass(), *Ini.Path);

		return Settings;
	};

	// ---------------------------------------------------------------- CASE A
	// A real pre-fix profile: the section exists (it carries the AA row the old
	// build wrote) but there is no ownership key.
	const FString PreFixIni = TEXT(
		"[/Script/GrandpaNight.GNGameUserSettings]\n"
		"AAMode=TSR\n"
		"bRayReconstruction=False\n");

	if (UGNGameUserSettings* const A = ReplayBoot(TEXT("A"), PreFixIni))
	{
		TestFalse(
			TEXT("A: a pre-fix profile with no ownership key loads CONFIG-owned"),
			A->IsDLSSSurfaceOwnedByPlayer());
		TestEqual(
			TEXT("A: config-owned GetAAMode reports the live cvar (TAA), not the stale persisted TSR row"),
			static_cast<int32>(A->GetAAMode()), static_cast<int32>(EGN_AAMode::TAA));
		AddInfo(FString::Printf(TEXT("A: owned=%d AAMode=%d (2 = TAA)"),
			A->IsDLSSSurfaceOwnedByPlayer() ? 1 : 0, static_cast<int32>(A->GetAAMode())));
	}

	// ---------------------------------------------------------------- CASE B
	// The control: the same key the pre-fix build wrote, but backed by the
	// schema a player action writes. This one MUST stay player-owned.
	const FString PlayerChoiceIni = TEXT(
		"[/Script/GrandpaNight.GNGameUserSettings]\n"
		"bGNDLSSSurfaceOwned=True\n"
		"GNDLSSOwnershipSchema=1\n"
		"AAMode=Off\n");

	if (UGNGameUserSettings* const B = ReplayBoot(TEXT("B"), PlayerChoiceIni))
	{
		TestTrue(
			TEXT("B: a schema-backed ownership key loads PLAYER-owned"),
			B->IsDLSSSurfaceOwnedByPlayer());
		TestEqual(
			TEXT("B: player-owned GetAAMode reports the persisted row (Off), not the live one"),
			static_cast<int32>(B->GetAAMode()), static_cast<int32>(EGN_AAMode::Off));
		AddInfo(FString::Printf(TEXT("B: owned=%d AAMode=%d (0 = Off)"),
			B->IsDLSSSurfaceOwnedByPlayer() ? 1 : 0, static_cast<int32>(B->GetAAMode())));
	}

	// ---------------------------------------------------------------- CASE C
	// What the shipped pre-fix BUILD left on disk: the key set to true by
	// SetToDefaults, with no schema. The value does not prove intent.
	const FString PollutedIni = TEXT(
		"[/Script/GrandpaNight.GNGameUserSettings]\n"
		"bGNDLSSSurfaceOwned=True\n"
		"AAMode=TSR\n");

	if (UGNGameUserSettings* const C = ReplayBoot(TEXT("C"), PollutedIni))
	{
		TestFalse(
			TEXT("C: a pre-schema `true` written by the pre-fix boot does not prove intent"),
			C->IsDLSSSurfaceOwnedByPlayer());
		TestEqual(
			TEXT("C: therefore the row reports the live cvar (TAA), not the persisted TSR row"),
			static_cast<int32>(C->GetAAMode()), static_cast<int32>(EGN_AAMode::TAA));
		AddInfo(FString::Printf(TEXT("C: owned=%d AAMode=%d (2 = TAA)"),
			C->IsDLSSSurfaceOwnedByPlayer() ? 1 : 0, static_cast<int32>(C->GetAAMode())));
	}

	// ---------------------------------------------------------------- CASE D
	// The OTHER caller of SetToDefaults: a mid-session Restore Defaults. It must
	// still take the surface, or a reset would write nothing over the player's
	// earlier 0x0E writes and the menu would lie (the :3078-3092 rationale).
	{
		UGNGameUserSettings* const D = NewObject<UGNGameUserSettings>();
		if (TestNotNull(TEXT("D: a settings object was constructed"), D))
		{
			FScopedGIsRunning MidSession(true);
			static_cast<UGameUserSettings*>(D)->SetToDefaults();

			TestTrue(
				TEXT("D: a mid-session Restore Defaults still takes the DLSS surface"),
				D->IsDLSSSurfaceOwnedByPlayer());
			TestEqual(
				TEXT("D: ... and states the shipped DLSS row"),
				static_cast<int32>(D->GetAAMode()), static_cast<int32>(EGN_AAMode::DLSSQuality));
		}
	}

	return true;
}

} // namespace GNReflexRowTests

#endif // WITH_DEV_AUTOMATION_TESTS
