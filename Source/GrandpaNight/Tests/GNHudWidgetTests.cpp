// Night with Grandpa - the night HUD's formatting rules, pinned.
//
// WHY THIS FILE EXISTS
// ====================
// The 2026-11-03 playtest complaint ("where is the gameplay?") was answered by
// measuring that the game put NOTHING on screen: no clock, no objective, no copy
// of any kind. GNHudWidget.h now builds the two widgets Research/UI_SPEC.md
// already specified - WBP_NightClock (§3.2) and WBP_ObjectiveLine (§5.2) - and
// this file pins the rules those sections state as numbers, because every one of
// them is a rule a future edit can silently break while the widget still renders:
//
//   * the clock's format is hand-rolled `%02d:%02d`, NOT FText::AsNumber, so RU
//     and EN show the same digits (§3.2 - a clock is not a sentence);
//   * the clock turns amber ONLY past hour 5 (§3.2);
//   * the objective line fades in 0.6 / holds 2.8 / fades out 0.6 and then is
//     gone - never a persistent tracker (§5.2);
//   * the objective line carries NO digits, because §1.2 permits numerals in the
//     HUD only in the clock and the settings menu.
//
// The tests call the production static helpers rather than restating the
// constants, so a change in the .cpp is what these tests see.
//
// NO VACUOUS ASSERTIONS: nothing here hides a check behind a condition. The
// class-flag test asserts the one flag whose absence is fatal (the subtitle lane
// already shipped a widget that returned nullptr from CreateWidget because it
// carried CLASS_Abstract - GNSubtitleWidget.h:98-103).

#include "Misc/AutomationTest.h"

#include "GNHudWidget.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNHudTestsPrivate
{
	/** #C8C2B4 and #D8C89A, restated as the SPEC's hex so a colour edit in the
	 *  .cpp has to disagree with this file to pass. ⛔ THE HEX BYTES ARE THE
	 *  SOURCE, NOT 200/194/180 RAW FLOATS: Slate encodes an element colour
	 *  linear->sRGB on output, so a raw fraction renders ~229, not 200. The
	 *  product decodes once with FromSRGBColor (GNHudWidget.cpp:20-35), and
	 *  these fixtures take the same path from the same bytes. A one-byte edit
	 *  to any channel moves the linear value by at least ~0.0046, so the 0.002
	 *  tolerance below still fails it. */
	static const FLinearColor SpecBone =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0xC2, 0xB4, 0xFF));
	static const FLinearColor SpecAmber =
		FLinearColor::FromSRGBColor(FColor(0xD8, 0xC8, 0x9A, 0xFF));

	static bool ColoursAgree(const FLinearColor& A, const FLinearColor& B)
	{
		return FMath::IsNearlyEqual(A.R, B.R, 0.002f)
			&& FMath::IsNearlyEqual(A.G, B.G, 0.002f)
			&& FMath::IsNearlyEqual(A.B, B.B, 0.002f);
	}
}

/**
 * The clock string, at every hour boundary that matters.
 *
 * The three interesting inputs are 5.999 (must NOT read 06:00 - the night is not
 * over), exactly 6.0 (must read 06:00), and a negative or over-range hour (must
 * clamp rather than print "-1:-5").
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudClockFormatsWithoutLocalisation,
	"GrandpaNight.Hud.NightClock.FormatsEveryHourWithoutLocalisation",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudClockFormatsWithoutLocalisation::RunTest(const FString& Parameters)
{
	struct FCase
	{
		float Hour;
		const TCHAR* Expected;
	};
	const FCase Cases[] =
	{
		{ 0.0f,     TEXT("00:00") },
		{ 0.5f,     TEXT("00:30") },
		{ 1.0f,     TEXT("01:00") },
		{ 2.5f,     TEXT("02:30") },
		{ 3.25f,    TEXT("03:15") },
		{ 5.0f,     TEXT("05:00") },
		{ 5.999f,   TEXT("05:59") },
		{ 6.0f,     TEXT("06:00") },
		{ -1.0f,    TEXT("00:00") },   // clamps, never a negative clock
		{ 9.0f,     TEXT("06:00") },   // clamps at sunrise
	};

	for (const FCase& Case : Cases)
	{
		const FString Got = UGNHudWidget::FormatNightClock(Case.Hour);
		if (!TestEqual(FString::Printf(TEXT("hour %.3f formats as %s"), Case.Hour, Case.Expected),
			Got, FString(Case.Expected)))
		{
			return false;
		}

		// The shape is a rule too: five characters, a colon at index 2, digits
		// everywhere else. FText::AsNumber would break this on a locale that
		// groups thousands or uses non-ASCII digits.
		if (!TestTrue(TEXT("the clock is five characters"), Got.Len() == 5))
		{
			return false;
		}
		if (!TestTrue(TEXT("the separator sits at index 2"), Got[2] == TCHAR(':')))
		{
			return false;
		}
		for (int32 i = 0; i < 5; ++i)
		{
			if (i == 2)
			{
				continue;
			}
			if (!TestTrue(FString::Printf(TEXT("character %d is an ASCII digit"), i),
				FChar::IsDigit(Got[i]) && Got[i] < 128))
			{
				return false;
			}
		}
	}

	// The minute must be floored, never rounded: 5.9999 is still 05:59.
	if (!TestEqual(TEXT("floored minutes never round up into the next hour"),
		UGNHudWidget::FormatNightClock(5.9999f), FString(TEXT("05:59"))))
	{
		return false;
	}

	return true;
}

/**
 * The clock is dirty bone all night and sodium amber only in the last hour.
 * UI_SPEC.md §3.2 calls this "the only colour change the clock ever makes".
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudClockTurnsAmberInTheLastHour,
	"GrandpaNight.Hud.NightClock.TurnsAmberOnlyPastHourFive",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudClockTurnsAmberInTheLastHour::RunTest(const FString& Parameters)
{
	const FLinearColor AtMidnight = UGNHudWidget::NightClockColour(0.0f);
	const FLinearColor AtHourFour = UGNHudWidget::NightClockColour(4.0f / 6.0f);
	const FLinearColor JustBeforeHourFive = UGNHudWidget::NightClockColour(4.99f / 6.0f);
	const FLinearColor AtHourFive = UGNHudWidget::NightClockColour(5.0f / 6.0f);
	const FLinearColor AtDawn = UGNHudWidget::NightClockColour(1.0f);

	if (!TestTrue(TEXT("midnight is #C8C2B4 (dirty bone)"),
		GNHudTestsPrivate::ColoursAgree(AtMidnight, GNHudTestsPrivate::SpecBone)))
	{
		return false;
	}
	if (!TestTrue(TEXT("hour 4 is still bone"),
		GNHudTestsPrivate::ColoursAgree(AtHourFour, GNHudTestsPrivate::SpecBone)))
	{
		return false;
	}
	// Exactly hour 5.0 IS the last hour (05:00-06:00), so it is amber; a hair
	// before it is still bone. The spec writes the threshold as "> 0.833 (hour
	// 5)" and 0.833 is 4.998 h - the production constant is the exact 5/6, so
	// this pair is what keeps the boundary from drifting.
	if (!TestTrue(TEXT("a hair before hour five is still bone"),
		GNHudTestsPrivate::ColoursAgree(JustBeforeHourFive, GNHudTestsPrivate::SpecBone)))
	{
		return false;
	}
	if (!TestTrue(TEXT("exactly hour five is #D8C89A (sodium amber)"),
		GNHudTestsPrivate::ColoursAgree(AtHourFive, GNHudTestsPrivate::SpecAmber)))
	{
		return false;
	}
	if (!TestTrue(TEXT("dawn is amber"),
		GNHudTestsPrivate::ColoursAgree(AtDawn, GNHudTestsPrivate::SpecAmber)))
	{
		return false;
	}

	// The two colours must actually differ, or the whole rule is a no-op.
	if (!TestFalse(TEXT("the two clock colours are distinguishable"),
		GNHudTestsPrivate::ColoursAgree(GNHudTestsPrivate::SpecBone, GNHudTestsPrivate::SpecAmber)))
	{
		return false;
	}

	return true;
}

/**
 * The objective line's 4 s life: fade in 0.6, hold 2.8, fade out 0.6, then gone.
 * UI_SPEC.md §5.2 forbids a persistent objective tracker, and this is the
 * assertion that fails if someone makes it permanent.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudObjectiveFadesInHoldsAndLeaves,
	"GrandpaNight.Hud.Objective.FadesInHoldsThenDisappears",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudObjectiveFadesInHoldsAndLeaves::RunTest(const FString& Parameters)
{
	// Outside its life: nothing, in both directions.
	if (!TestEqual(TEXT("before it is asked for, opacity is 0"),
		UGNHudWidget::ObjectiveOpacityAt(-0.1f), 0.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("at the end of its life, opacity is 0"),
		UGNHudWidget::ObjectiveOpacityAt(4.0f), 0.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("long after its life, opacity is 0"),
		UGNHudWidget::ObjectiveOpacityAt(60.0f), 0.0f))
	{
		return false;
	}

	// Fade in: 0 at t=0, half-way at t=0.3, full at t=0.6.
	if (!TestEqual(TEXT("fade-in starts at 0"), UGNHudWidget::ObjectiveOpacityAt(0.0f), 0.0f))
	{
		return false;
	}
	if (!TestTrue(TEXT("half-way through the fade-in it is half opaque"),
		FMath::IsNearlyEqual(UGNHudWidget::ObjectiveOpacityAt(0.3f), 0.5f, 0.01f)))
	{
		return false;
	}
	if (!TestEqual(TEXT("the fade-in is complete at 0.6 s"),
		UGNHudWidget::ObjectiveOpacityAt(0.6f), 1.0f))
	{
		return false;
	}

	// Hold: full opacity from 0.6 s to 3.4 s.
	if (!TestEqual(TEXT("still full at 3.0 s"), UGNHudWidget::ObjectiveOpacityAt(3.0f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("still full at 3.39 s"),
		UGNHudWidget::ObjectiveOpacityAt(3.39f), 1.0f))
	{
		return false;
	}

	// Fade out: half-way at 3.7, zero at 4.0.
	if (!TestTrue(TEXT("half-way through the fade-out it is half opaque"),
		FMath::IsNearlyEqual(UGNHudWidget::ObjectiveOpacityAt(3.7f), 0.5f, 0.01f)))
	{
		return false;
	}

	// Monotonic rise then monotonic fall - a curve that wobbles would read as a
	// flicker on screen.
	float Previous = -1.0f;
	for (float T = 0.0f; T < 0.6f; T += 0.05f)
	{
		const float Now = UGNHudWidget::ObjectiveOpacityAt(T);
		if (!TestTrue(FString::Printf(TEXT("fade-in is monotonic at %.2f s"), T), Now >= Previous))
		{
			return false;
		}
		Previous = Now;
	}
	Previous = 2.0f;
	for (float T = 3.4f; T < 4.0f; T += 0.05f)
	{
		const float Now = UGNHudWidget::ObjectiveOpacityAt(T);
		if (!TestTrue(FString::Printf(TEXT("fade-out is monotonic at %.2f s"), T), Now <= Previous))
		{
			return false;
		}
		Previous = Now;
	}

	return true;
}

/**
 * The line waits for the CUTSCENE as well as for the clock.
 *
 * UI_SPEC.md 5.2 says "past the intro cutscene", and the first implementation
 * read that as a delay. It is not the same thing: measured in the packaged
 * build, `CS_01_Gate` reported FINISHED at frame 710 while an 8.0 s delay
 * revealed the line at frame 649 - 61 frames early, on top of the cutscene's
 * last shot (`_staging/w84_hud.log:1936` vs `:1942`). A delay cannot express
 * "after the cutscene" because the cutscene's length is not a constant, so this
 * predicate takes both and the delay is only a floor.
 *
 * Load-bearing: dropping the `bCutscenePlaying` veto makes the second and
 * fourth assertions below fail, and no other test covers this combination.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudObjectiveWaitsForTheCutscene,
	"GrandpaNight.Hud.Objective.WaitsForTheCutsceneNotJustTheDelay",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudObjectiveWaitsForTheCutscene::RunTest(const FString& Parameters)
{
	constexpr float Delay = 8.0f;

	// The floor still holds: no cutscene, but the night is too young.
	if (!TestFalse(TEXT("before the delay, no cutscene, the line is not revealed"),
		UGNHudWidget::ShouldRevealObjective(Delay - 0.1f, Delay, false)))
	{
		return false;
	}

	// Past the floor, cutscene still running: veto. This is the case that
	// shipped wrong.
	if (!TestFalse(TEXT("at the delay, while the cutscene runs, the line waits"),
		UGNHudWidget::ShouldRevealObjective(Delay, Delay, true)))
	{
		return false;
	}

	// A cutscene that overruns the delay by a long way still vetoes: a second
	// guessed constant would have failed here.
	if (!TestFalse(TEXT("a cutscene running 6 s past the delay still vetoes"),
		UGNHudWidget::ShouldRevealObjective(Delay + 6.0f, Delay, true)))
	{
		return false;
	}

	// The reveal: floor passed, cutscene over.
	if (!TestTrue(TEXT("past the delay with no cutscene, the line is revealed"),
		UGNHudWidget::ShouldRevealObjective(Delay + 0.1f, Delay, false)))
	{
		return false;
	}

	return true;
}

/**
 * The objective copy is bilingual and carries no numerals.
 *
 * §1.2: "The only numerals permitted in the HUD are the night clock and the
 * settings menu." A countdown on the objective line would be the easiest way to
 * break that, so the rule is asserted on the strings themselves.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudObjectiveIsBilingualAndHasNoNumerals,
	"GrandpaNight.Hud.Objective.IsBilingualAndCarriesNoNumerals",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudObjectiveIsBilingualAndHasNoNumerals::RunTest(const FString& Parameters)
{
	const FText Russian = UGNHudWidget::ObjectiveTextForLanguage(/*bRussian*/ true);
	const FText English = UGNHudWidget::ObjectiveTextForLanguage(/*bRussian*/ false);

	if (!TestFalse(TEXT("the Russian objective is not empty"), Russian.IsEmpty()))
	{
		return false;
	}
	if (!TestFalse(TEXT("the English objective is not empty"), English.IsEmpty()))
	{
		return false;
	}
	if (!TestFalse(TEXT("the two languages differ"), Russian.EqualTo(English)))
	{
		return false;
	}

	// Cyrillic present in RU, absent in EN.
	bool bRussianHasCyrillic = false;
	const FString RussianString = Russian.ToString();
	for (const TCHAR Ch : RussianString)
	{
		if (Ch >= 0x0400 && Ch <= 0x04FF)
		{
			bRussianHasCyrillic = true;
			break;
		}
	}
	if (!TestTrue(TEXT("the Russian objective actually contains Cyrillic"), bRussianHasCyrillic))
	{
		return false;
	}

	// No digits in either language. §1.2, and the reason a countdown is banned.
	for (const TCHAR Ch : RussianString)
	{
		if (!TestFalse(TEXT("the Russian objective carries no digits"), FChar::IsDigit(Ch)))
		{
			return false;
		}
	}
	for (const TCHAR Ch : English.ToString())
	{
		if (!TestFalse(TEXT("the English objective carries no digits"), FChar::IsDigit(Ch)))
		{
			return false;
		}
	}

	return true;
}

/**
 * The class must be constructible by CreateWidget.
 *
 * CLASS_Abstract makes CreateInstanceInternal reject the class in every
 * non-shipping build ("Abstract, Deprecated or Replaced classes are not allowed
 * to be used to construct a user widget"), and the rejection is compiled out
 * only under UE_BUILD_SHIPPING / UE_BUILD_TEST. The subtitle lane shipped exactly
 * that defect - CreateWidget returned nullptr and the whole game had zero visible
 * subtitles (GNSubtitleWidget.h:98-103). This test is one line because the defect
 * is one flag, and it is invisible in every screenshot of a HUD that never draws.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudWidgetIsConstructible,
	"GrandpaNight.Hud.Widget.IsNotAbstractSoCreateWidgetCanBuildIt",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudWidgetIsConstructible::RunTest(const FString& Parameters)
{
	const UClass* const Class = UGNHudWidget::StaticClass();
	if (!TestNotNull(TEXT("the HUD class resolves"), Class))
	{
		return false;
	}

	if (!TestFalse(TEXT("the HUD class is not CLASS_Abstract"),
		Class->HasAnyClassFlags(CLASS_Abstract)))
	{
		return false;
	}

	if (!TestTrue(TEXT("the HUD class is a UUserWidget"),
		Class->IsChildOf(UUserWidget::StaticClass())))
	{
		return false;
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
