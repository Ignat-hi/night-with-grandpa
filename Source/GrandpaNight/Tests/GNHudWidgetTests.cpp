// Night with Grandpa - the night HUD's formatting rules, pinned.
//
// WHY THIS FILE EXISTS
// ====================
// The 2026-11-03 playtest complaint ("where is the gameplay?") was answered by
// measuring that the game put NOTHING on screen: no clock, no objective, no copy
// of any kind. GNHudWidget.h now builds the clock and the objective line that
// Research/UI_SPEC.md already specified - WBP_NightClock (§3.2) and
// WBP_ObjectiveLine (§5.2) - plus the one shared stamina/breath bar of §3.3,
// and this file pins the rules those sections state as numbers, because every
// one of them is a rule a future edit can silently break while the widget still
// renders:
//
//   * the clock's format is hand-rolled `%02d:%02d`, NOT FText::AsNumber, so RU
//     and EN show the same digits (§3.2 - a clock is not a sentence);
//   * the clock turns amber ONLY past hour 5 (§3.2);
//   * the objective line fades in 0.6 / holds 2.8 / fades out 0.6 and then is
//     gone - never a persistent tracker (§5.2);
//   * the objective line carries NO digits, because §1.2 permits numerals in the
//     HUD only in the clock and the settings menu;
//   * the stamina bar exists only during a chase or a hide (never in the base
//     loop, where sprint does not exist), flips its band colour at exactly 0.2
//     and 0.5, and pulses at 2 Hz only while a held breath is below 0.2
//     (§3.3:131-149; GAMEPLAY_LOOP.md:590; design_defend.md §3.4).
//
// The G-2 spec-gap widgets (owner ruling #7) are pinned the same way and with
// the same numbers: the flashlight gauge hides only at "100 % AND light off",
// fills five cells by ceiling, and strobes at 7/12 Hz only in the low/critical
// bands (UI_SPEC.md §3.4:159-165); the listen vignette engages in 0.18 s,
// releases in 0.30 s, letterboxes 12 % of height and pulses ONE centred ring at
// 0.55 Hz with no directional term anywhere (§4:187-190, :219-230); the crouch
// line exists exactly while IsCrouched() and is bilingual (§5.1:238-241).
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
// For the EGNBatteryBand enumerators the gauge helpers take. GNHudWidget.h
// carries only an opaque declaration of the enum (its own file must not need
// the whole character header); the tests need the values.
#include "Character/GNCharacter.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNHudTestsPrivate
{
	/** #C8C2B4 and #D8C89A, restated as the SPEC's hex so a colour edit in the
	 *  .cpp has to disagree with this file to pass. ⛔ THE HEX BYTES ARE THE
	 *  SOURCE, NOT 200/194/180 RAW FLOATS: Slate encodes an element colour
	 *  linear->sRGB on output, so a raw fraction renders ~229, not 200. The
	 *  product decodes once with FromSRGBColor (GNHudWidget.cpp:28-33), and
	 *  these fixtures take the same path from the same bytes. A one-byte edit
	 *  to any channel moves the linear value by at least ~0.0046, so the 0.002
	 *  tolerance below still fails it. */
	static const FLinearColor SpecBone =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0xC2, 0xB4, 0xFF));
	static const FLinearColor SpecAmber =
		FLinearColor::FromSRGBColor(FColor(0xD8, 0xC8, 0x9A, 0xFF));

	/** The bar's third band, #C8442F - the "dirty red" GNHudWidget.cpp:55-64
	 *  adds to the clock's pair. UI_SPEC.md §3.3:144 names other hexes, and G6
	 *  records the divergence as an owner decision not yet written into the
	 *  spec, so this fixture pins the SHIPPED palette: a decision to adopt the
	 *  spec's hexes must change the .cpp and this file together. */
	static const FLinearColor BarRed =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0x44, 0x2F, 0xFF));

	/** WBP_FlashlightBattery's three bytes, straight from UI_SPEC.md §3.4:159
	 *  and :165: charged #C89A3C, spent #2A2620, critical last cell #A32B1E.
	 *  Restated as the SPEC hex, so a channel edit in the .cpp has to disagree
	 *  with this file to pass (the same argument as the clock pair above). */
	static const FLinearColor BatteryCharged =
		FLinearColor::FromSRGBColor(FColor(0xC8, 0x9A, 0x3C, 0xFF));
	static const FLinearColor BatterySpent =
		FLinearColor::FromSRGBColor(FColor(0x2A, 0x26, 0x20, 0xFF));
	static const FLinearColor BatteryCritical =
		FLinearColor::FromSRGBColor(FColor(0xA3, 0x2B, 0x1E, 0xFF));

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
 * One bar, two verbs, and NO bar in the base loop.
 *
 * UI_SPEC.md:133 states the one-bar rule ("one pool ... no second bar, no
 * second widget") and GDD.md:166 keeps sprint out of the base loop, so a
 * sprint meter on screen outside a chase would advertise a verb the player
 * does not have. UI_SPEC.md:523 calls this gating the single most important
 * assertion about the bar.
 *
 * SABOTAGE: GNHudWidget.cpp:784 `return bChaseActive || bHiding;` -> `&&`
 * makes the chase-only and hide-only cases red (both-true stays green);
 * returning a constant false makes all three positive cases red. Note that
 * DELETING UpdateStaminaBar()'s Collapsed branch (:756-760) does NOT turn
 * this test red - the helper still answers correctly, and the base-loop
 * absence that branch owns needs a widget-level (PIE) test this hermetic
 * file cannot provide.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudStaminaBarVisibility,
	"GrandpaNight.Hud.StaminaBar.VisibleOnlyDuringAChaseOrAHide",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudStaminaBarVisibility::RunTest(const FString& Parameters)
{
	if (!TestFalse(TEXT("the base loop shows no bar - sprint must not be advertised"),
		UGNHudWidget::ShouldShowStaminaBar(false, false)))
	{
		return false;
	}
	if (!TestTrue(TEXT("a chase shows the bar"),
		UGNHudWidget::ShouldShowStaminaBar(true, false)))
	{
		return false;
	}
	if (!TestTrue(TEXT("a hide shows the same one bar"),
		UGNHudWidget::ShouldShowStaminaBar(false, true)))
	{
		return false;
	}
	// OR, not XOR: both verbs at once must still show it.
	if (!TestTrue(TEXT("a chase and a hide together still show it once"),
		UGNHudWidget::ShouldShowStaminaBar(true, true)))
	{
		return false;
	}

	return true;
}

/**
 * The three bands flip at exact edges: <0.2 the low red, 0.2..0.5 the amber,
 * >0.5 the bone.
 *
 * GAMEPLAY_LOOP.md:590 states the bands as ranges. The inputs that matter are
 * the four numbers sitting on the seams, because a `<` / `<=` typo moves an
 * edge by exactly one value and is invisible at every other input. The low
 * edge is also where the breath pulse starts (GNHudWidget.cpp:806), so 0.199
 * and 0.2 are the two most load-bearing floats in this widget.
 *
 * SABOTAGE: GNHudWidget.cpp:789 `<` -> `<=` sends 0.2 into the red band;
 * :793 `<=` -> `<` sends 0.5 into the bone band. Either turns this test red
 * and leaves 0.1 / 0.35 / 0.9 green - which is why the edges are pinned here
 * and not only sampled inside the bands.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudStaminaBarColourEdges,
	"GrandpaNight.Hud.StaminaBar.ColourBandsFlipExactlyAtTheirEdges",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudStaminaBarColourEdges::RunTest(const FString& Parameters)
{
	const FLinearColor Low = UGNHudWidget::StaminaBarColour(0.1f);
	const FLinearColor Mid = UGNHudWidget::StaminaBarColour(0.35f);
	const FLinearColor High = UGNHudWidget::StaminaBarColour(0.9f);

	if (!TestTrue(TEXT("the three bands are three distinct colours"),
		!GNHudTestsPrivate::ColoursAgree(Low, Mid)
		&& !GNHudTestsPrivate::ColoursAgree(Mid, High)
		&& !GNHudTestsPrivate::ColoursAgree(Low, High)))
	{
		return false;
	}

	if (!TestTrue(TEXT("0.199 is still the low band"),
		GNHudTestsPrivate::ColoursAgree(UGNHudWidget::StaminaBarColour(0.199f), Low)))
	{
		return false;
	}
	if (!TestTrue(TEXT("exactly 0.2 is the middle band, not the low one"),
		GNHudTestsPrivate::ColoursAgree(UGNHudWidget::StaminaBarColour(0.2f), Mid)))
	{
		return false;
	}
	if (!TestTrue(TEXT("exactly 0.5 is still the middle band"),
		GNHudTestsPrivate::ColoursAgree(UGNHudWidget::StaminaBarColour(0.5f), Mid)))
	{
		return false;
	}
	if (!TestTrue(TEXT("0.501 is the high band"),
		GNHudTestsPrivate::ColoursAgree(UGNHudWidget::StaminaBarColour(0.501f), High)))
	{
		return false;
	}

	// The extremes, so a clamp or an inverted comparison cannot survive on the
	// edges alone.
	if (!TestTrue(TEXT("an empty bar is the low band"),
		GNHudTestsPrivate::ColoursAgree(UGNHudWidget::StaminaBarColour(0.0f), Low)))
	{
		return false;
	}
	if (!TestTrue(TEXT("a full bar is the high band"),
		GNHudTestsPrivate::ColoursAgree(UGNHudWidget::StaminaBarColour(1.0f), High)))
	{
		return false;
	}

	return true;
}

/**
 * The pulse is a warning, not decoration: exactly 2 Hz, and only while a held
 * breath is below 0.2 (UI_SPEC.md §3.3:145,149; GAMEPLAY_LOOP.md:590).
 *
 * The production waveform is `Lerp(0.45, 1.0, 0.5 + 0.5*sin(4*pi*t))`
 * (GNHudWidget.cpp:811-812), so a 2 Hz pulse peaks at t = 0.125 s, troughs at
 * t = 0.375 s, and repeats every 0.5 s. Those three facts are what "2 Hz"
 * means operationally: the coarser GrandpaNight.Defend.Hud.OneBarTwoSkins
 * only checks that two phases differ, which any waveform at any rate passes.
 *
 * SABOTAGE: drop `!bHoldingBreath` from the gate (:806) -> the not-held
 * assertion red; drop `Normalized >= StaminaLowEdge` -> the 0.5 and 0.2
 * assertions red; change the rate constant `2.0f` (:811) to anything else ->
 * the peak/trough positions and the 0.5 s period all move, and the exact
 * phase assertions go red.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudStaminaBarPulse,
	"GrandpaNight.Hud.StaminaBar.PulsesAtTwoHertzOnlyWhenLowAndHeld",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudStaminaBarPulse::RunTest(const FString& Parameters)
{
	// Not held: fully opaque even at the trough phase, where a running pulse
	// would be dimmest. This is the `!bHoldingBreath` half of the gate.
	if (!TestEqual(TEXT("a low bar that is not held is fully opaque at the trough phase"),
		UGNHudWidget::StaminaBarOpacity(0.1f, false, 0.375f), 1.0f))
	{
		return false;
	}

	// Held, but not low: no pulse. 0.5 is a mid bar; 0.2 is the exact edge,
	// and the spec's pulse window is `<0.2`, so the edge itself is opaque.
	if (!TestEqual(TEXT("holding a mid bar does not pulse it"),
		UGNHudWidget::StaminaBarOpacity(0.5f, true, 0.375f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("holding at exactly 0.2 is outside the pulse window (<0.2)"),
		UGNHudWidget::StaminaBarOpacity(0.2f, true, 0.375f), 1.0f))
	{
		return false;
	}

	// Held and low: the exact extrema of the 2 Hz waveform.
	const float Trough = UGNHudWidget::StaminaBarOpacity(0.199f, true, 0.375f);
	const float Peak = UGNHudWidget::StaminaBarOpacity(0.199f, true, 0.125f);
	if (!TestTrue(FString::Printf(TEXT("the trough at 0.375 s is 0.45 (got %.4f)"), Trough),
		FMath::IsNearlyEqual(Trough, 0.45f, 0.001f)))
	{
		return false;
	}
	if (!TestTrue(FString::Printf(TEXT("the peak at 0.125 s is 1.0 (got %.4f)"), Peak),
		FMath::IsNearlyEqual(Peak, 1.0f, 0.001f)))
	{
		return false;
	}

	// 2 Hz means a 0.5 s period: the value at t and at t + 0.5 s must agree.
	const float PeriodProbes[] = { 0.05f, 0.17f, 0.31f };
	for (const float T : PeriodProbes)
	{
		const float AtT = UGNHudWidget::StaminaBarOpacity(0.199f, true, T);
		const float AtNext = UGNHudWidget::StaminaBarOpacity(0.199f, true, T + 0.5f);
		if (!TestTrue(FString::Printf(
				TEXT("the pulse repeats after 0.5 s at t=%.2f (%.4f vs %.4f)"),
				T, AtT, AtNext),
			FMath::IsNearlyEqual(AtT, AtNext, 0.001f)))
		{
			return false;
		}
	}

	// And it never leaves the authored [0.45, 1.0] band, at either low value.
	const float LowValues[] = { 0.0f, 0.199f };
	for (const float Normalized : LowValues)
	{
		for (float T = 0.0f; T < 1.0f; T += 0.01f)
		{
			const float Value = UGNHudWidget::StaminaBarOpacity(Normalized, true, T);
			if (!TestTrue(FString::Printf(
					TEXT("the pulse stays inside [0.45, 1.0] at value %.3f, t=%.2f (got %.6f)"),
					Normalized, T, Value),
				Value >= 0.45f - 1.0e-3f && Value <= 1.0f + 1.0e-3f))
			{
				return false;
			}
		}
	}

	return true;
}

/**
 * The bar speaks the clock's palette plus one: bone, amber, and a dirty red.
 *
 * GNHudWidget.cpp:55-64 states the choice and its reason (one flat tint per
 * band, and pure #FF0000 on a night scene reads as a debug overlay, which
 * UI_SPEC.md §1.4 bans). This is a CHARACTERISATION test: G6 records the
 * palette as a deliberate divergence from UI_SPEC.md §3.3:144's hexes, and the
 * owner decision to amend the spec or change the code is still open. Until
 * that decision lands this test keeps the shipped palette from drifting; if
 * the decision is to adopt the spec hexes, both files change together. The
 * reuse of the clock's own pair is the "one HUD, one palette" rule, so it is
 * cross-checked against NightClockColour, not only against the hex fixtures.
 *
 * SABOTAGE: change any channel byte in GNHudWidget.cpp:55-64 -> red; point
 * StaminaColourHigh at the mid amber or vice versa -> red even though both
 * are legal hexes, because the cross-check names which band owns which colour.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudStaminaBarPalette,
	"GrandpaNight.Hud.StaminaBar.PaletteIsTheClockPairPlusOneDirtyRed",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudStaminaBarPalette::RunTest(const FString& Parameters)
{
	const FLinearColor Low = UGNHudWidget::StaminaBarColour(0.1f);
	const FLinearColor Mid = UGNHudWidget::StaminaBarColour(0.35f);
	const FLinearColor High = UGNHudWidget::StaminaBarColour(0.9f);

	if (!TestTrue(TEXT("the high band is #C8C2B4, the clock's dirty bone"),
		GNHudTestsPrivate::ColoursAgree(High, GNHudTestsPrivate::SpecBone)))
	{
		return false;
	}
	if (!TestTrue(TEXT("and it is the colour NightClockColour itself uses before hour five"),
		GNHudTestsPrivate::ColoursAgree(High, UGNHudWidget::NightClockColour(0.0f))))
	{
		return false;
	}

	if (!TestTrue(TEXT("the middle band is #D8C89A, the clock's sodium amber"),
		GNHudTestsPrivate::ColoursAgree(Mid, GNHudTestsPrivate::SpecAmber)))
	{
		return false;
	}
	if (!TestTrue(TEXT("and it is the colour the clock uses in its last hour"),
		GNHudTestsPrivate::ColoursAgree(Mid, UGNHudWidget::NightClockColour(1.0f))))
	{
		return false;
	}

	if (!TestTrue(TEXT("the low band is #C8442F, the dirty red"),
		GNHudTestsPrivate::ColoursAgree(Low, GNHudTestsPrivate::BarRed)))
	{
		return false;
	}
	// The reason #C8442F exists rather than #FF0000, asserted: a pure red is
	// the debug-overlay look UI_SPEC.md §1.4 bans.
	if (!TestTrue(TEXT("the red is deliberately dirty, not pure #FF0000"),
		!GNHudTestsPrivate::ColoursAgree(Low,
			FLinearColor::FromSRGBColor(FColor(0xFF, 0x00, 0x00, 0xFF)))))
	{
		return false;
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

// ===========================================================================
// WBP_FlashlightBattery (UI_SPEC.md §3.4) — G-2, owner ruling #7
// ===========================================================================

/**
 * When the gauge exists at all (UI_SPEC.md §3.4:162).
 *
 * "hidden - 100 % and light off" is the ONLY hidden state. Every other pair
 * shows the gauge: the beam is on (charge is being spent and the reserve must
 * be readable), or the cell is below full (a recovering battery under a
 * switched-off beam is exactly the state to check before re-arming). The full
 * truth table is asserted, so inverting one branch cannot pass.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudBatteryVisibility,
	"GrandpaNight.Hud.Battery.GaugeHidesOnlyAtFullWithTheLightOff",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudBatteryVisibility::RunTest(const FString& Parameters)
{
	if (!TestFalse(TEXT("100 % with the light off hides the gauge"),
		UGNHudWidget::ShouldShowBatteryGauge(/*bFlashlightOn=*/false, 1.0f)))
	{
		return false;
	}
	if (!TestTrue(TEXT("one fraction below full shows it even with the light off"),
		UGNHudWidget::ShouldShowBatteryGauge(false, 0.999f)))
	{
		return false;
	}
	if (!TestTrue(TEXT("a half-drained cell under a dead beam is visible"),
		UGNHudWidget::ShouldShowBatteryGauge(false, 0.5f)))
	{
		return false;
	}
	if (!TestTrue(TEXT("a full cell with the beam ON is visible - charge is being spent"),
		UGNHudWidget::ShouldShowBatteryGauge(true, 1.0f)))
	{
		return false;
	}
	if (!TestTrue(TEXT("no combination with the light on ever hides the gauge"),
		UGNHudWidget::ShouldShowBatteryGauge(true, 0.0f)))
	{
		return false;
	}

	return true;
}

/**
 * Five discrete cells, filled by ceiling, in the spec's three bytes.
 *
 * Ceil and not round (UI_SPEC.md §3.4:159-165): a gauge that reads "empty"
 * while the cell still holds a fraction of charge lies at the one moment the
 * player is watching it. The colour half pins the palette to the SPEC hex.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudBatteryCells,
	"GrandpaNight.Hud.Battery.FiveCellsFillByCeilingAndShareTheSpecPalette",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudBatteryCells::RunTest(const FString& Parameters)
{
	if (!TestEqual(TEXT("a dead cell lights none of the five"),
		UGNHudWidget::BatteryCellCount(0.0f), 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("any fraction of a cell lights it - ceil, not round"),
		UGNHudWidget::BatteryCellCount(0.01f), 1))
	{
		return false;
	}
	if (!TestEqual(TEXT("exactly 20 % is one cell, not two"),
		UGNHudWidget::BatteryCellCount(0.2f), 1))
	{
		return false;
	}
	if (!TestEqual(TEXT("just past 20 % lights the second cell"),
		UGNHudWidget::BatteryCellCount(0.2001f), 2))
	{
		return false;
	}
	if (!TestEqual(TEXT("half the battery is three cells"),
		UGNHudWidget::BatteryCellCount(0.5f), 3))
	{
		return false;
	}
	if (!TestEqual(TEXT("full lights all five"),
		UGNHudWidget::BatteryCellCount(1.0f), 5))
	{
		return false;
	}
	if (!TestEqual(TEXT("below zero clamps to none"),
		UGNHudWidget::BatteryCellCount(-1.0f), 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("above one clamps to five"),
		UGNHudWidget::BatteryCellCount(2.0f), 5))
	{
		return false;
	}

	if (!TestTrue(TEXT("a charged cell is #C89A3C"),
		GNHudTestsPrivate::ColoursAgree(
			UGNHudWidget::BatteryCellColour(EGNBatteryBand::Full, /*bLit=*/true),
			GNHudTestsPrivate::BatteryCharged)))
	{
		return false;
	}
	if (!TestTrue(TEXT("a spent cell is #2A2620 in every band"),
		GNHudTestsPrivate::ColoursAgree(
			UGNHudWidget::BatteryCellColour(EGNBatteryBand::Full, false),
			GNHudTestsPrivate::BatterySpent)
		&& GNHudTestsPrivate::ColoursAgree(
			UGNHudWidget::BatteryCellColour(EGNBatteryBand::Critical, false),
			GNHudTestsPrivate::BatterySpent)))
	{
		return false;
	}
	if (!TestTrue(TEXT("the low band keeps the charged amber"),
		GNHudTestsPrivate::ColoursAgree(
			UGNHudWidget::BatteryCellColour(EGNBatteryBand::Low, true),
			GNHudTestsPrivate::BatteryCharged)))
	{
		return false;
	}
	if (!TestTrue(TEXT("the critical band's lit cell is #A32B1E"),
		GNHudTestsPrivate::ColoursAgree(
			UGNHudWidget::BatteryCellColour(EGNBatteryBand::Critical, true),
			GNHudTestsPrivate::BatteryCritical)))
	{
		return false;
	}
	if (!TestTrue(TEXT("critical red is not the charged amber"),
		!GNHudTestsPrivate::ColoursAgree(GNHudTestsPrivate::BatteryCritical,
			GNHudTestsPrivate::BatteryCharged)))
	{
		return false;
	}
	if (!TestTrue(TEXT("an empty band lights nothing even when asked to"),
		GNHudTestsPrivate::ColoursAgree(
			UGNHudWidget::BatteryCellColour(EGNBatteryBand::Empty, true),
			GNHudTestsPrivate::BatterySpent)))
	{
		return false;
	}

	return true;
}

/**
 * The flicker strip: square wave, low and critical only, at the given rates.
 *
 * The two rates are PARAMETERS rather than baked literals because the character
 * owns them (GNCharacter.h:1116/:1120) and the widget currently carries copies;
 * a future GetBatteryFlickerHz() must be able to feed DIFFERENT values through
 * this helper without touching it. Sample times are interior points of each
 * half period, never the exact boundary, so float dust cannot make the square
 * wave flaky.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudBatteryStrobe,
	"GrandpaNight.Hud.Battery.FlickerStripStrobesOnlyLowAndCriticalAtTheGivenRates",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudBatteryStrobe::RunTest(const FString& Parameters)
{
	// Full is healthy and Empty is over: neither is the "failing bulb" signal
	// (UI_SPEC.md §3.4:163-165).
	for (int32 Index = 0; Index < 12; ++Index)
	{
		const float T = 0.017f * Index;
		if (!TestEqual(TEXT("the full band never strobes"),
			UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Full, T, 7.0f, 12.0f), 0.0f))
		{
			return false;
		}
		if (!TestEqual(TEXT("the empty band never strobes"),
			UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Empty, T, 7.0f, 12.0f), 0.0f))
		{
			return false;
		}
	}

	// 7 Hz: ON for 1/14 s, OFF for 1/14 s. 0.02 / 0.09 / 0.16 are interior
	// samples of the first ON, first OFF, and second ON halves respectively.
	if (!TestEqual(TEXT("the low band starts ON"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Low, 0.0f, 7.0f, 12.0f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the low band is OFF after half a 7 Hz period"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Low, 0.09f, 7.0f, 12.0f), 0.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the low band is ON again a period later"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Low, 0.16f, 7.0f, 12.0f), 1.0f))
	{
		return false;
	}

	// 12 Hz: the same square wave, faster. 0.02 -> 0.24 (ON), 0.05 -> 0.60
	// (OFF), 0.09 -> 1.08 -> 0.08 (ON).
	if (!TestEqual(TEXT("the critical band starts ON"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Critical, 0.0f, 7.0f, 12.0f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the critical band is OFF after half a 12 Hz period"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Critical, 0.05f, 7.0f, 12.0f), 0.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the critical band is ON again a period later"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Critical, 0.09f, 7.0f, 12.0f), 1.0f))
	{
		return false;
	}

	// The two bands must actually use DIFFERENT rates, not one shared literal:
	// at t = 0.05 s the 7 Hz strip is mid-ON (phase 0.35) and the 12 Hz strip
	// is mid-OFF (phase 0.60).
	if (!TestEqual(TEXT("at t=0.05 the 7 Hz band is in its ON half"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Low, 0.05f, 7.0f, 12.0f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("at t=0.05 the 12 Hz band is in its OFF half"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Critical, 0.05f, 7.0f, 12.0f), 0.0f))
	{
		return false;
	}

	// The supplied rates are honoured, not ignored in favour of the defaults.
	if (!TestEqual(TEXT("a supplied 3 Hz low rate is honoured"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Low, 0.1f, 3.0f, 5.0f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("a supplied 5 Hz critical rate is honoured"),
		UGNHudWidget::BatteryBandStrobe(EGNBatteryBand::Critical, 0.12f, 3.0f, 5.0f), 0.0f))
	{
		return false;
	}

	return true;
}

// ===========================================================================
// WBP_ListenVignette (UI_SPEC.md §4) — G-2, owner ruling #7
// ===========================================================================

/**
 * The envelope's two durations (UI_SPEC.md §4:221-230).
 *
 * Engage 0.18 s to cross 0 -> 0.82; release 0.30 s to cross 0.82 -> 0. The
 * release is DELIBERATELY slower (§4:230): it is the moment the player is most
 * vulnerable, and a snap-off reads as a camera cut. A mid-flight reversal must
 * fade from where the value actually is, not jump to an endpoint.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudListenTiming,
	"GrandpaNight.Hud.Listen.EnvelopeEngagesIn018AndReleasesIn030",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudListenTiming::RunTest(const FString& Parameters)
{
	if (!TestEqual(TEXT("a full engage takes 0.18 s"),
		UGNHudWidget::ListenVignetteStep(0.0f, /*bListening=*/true, 0.18f), 0.82f, 1e-4f))
	{
		return false;
	}
	if (!TestEqual(TEXT("half an engage window reaches half the envelope"),
		UGNHudWidget::ListenVignetteStep(0.0f, true, 0.09f), 0.41f, 1e-4f))
	{
		return false;
	}
	if (!TestEqual(TEXT("a full release takes 0.30 s"),
		UGNHudWidget::ListenVignetteStep(0.82f, /*bListening=*/false, 0.30f), 0.0f, 1e-4f))
	{
		return false;
	}
	if (!TestEqual(TEXT("half a release window leaves half the envelope"),
		UGNHudWidget::ListenVignetteStep(0.82f, false, 0.15f), 0.41f, 1e-4f))
	{
		return false;
	}

	// Interrupted engage: one 60 fps frame of release from 0.5 must land at
	// 0.5 - (1/60) * (0.82/0.30), not at 0 or at 0.41.
	const float Interrupted = UGNHudWidget::ListenVignetteStep(0.5f, false, 1.0f / 60.0f);
	if (!TestEqual(TEXT("a mid-flight reversal fades from the current value"),
		Interrupted, 0.5f - (1.0f / 60.0f) * (0.82f / 0.30f), 1e-4f))
	{
		return false;
	}
	if (!TestTrue(TEXT("and the reversed frame moves DOWN, not up"),
		Interrupted < 0.5f && Interrupted > 0.4f))
	{
		return false;
	}

	if (!TestEqual(TEXT("a zero frame leaves the envelope untouched"),
		UGNHudWidget::ListenVignetteStep(0.4f, true, 0.0f), 0.4f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("a negative frame leaves it untouched too"),
		UGNHudWidget::ListenVignetteStep(0.4f, true, -1.0f), 0.4f, 1e-5f))
	{
		return false;
	}

	return true;
}

/**
 * A full cycle cannot overshoot, undershoot, or move backwards.
 *
 * The per-frame rates are clamped to [0, 0.82] and a hold must be monotone in
 * each direction; a single frame that reverses inside one hold is the bug this
 * catches, and it is invisible in any single-frame render.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudListenEnvelope,
	"GrandpaNight.Hud.Listen.EnvelopeStaysClampedAndMonotoneAcrossAFullCycle",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudListenEnvelope::RunTest(const FString& Parameters)
{
	float Value = 0.0f;
	float Previous = 0.0f;
	int32 BackwardsSteps = 0;
	int32 OverSteps = 0;

	for (int32 Frame = 0; Frame < 120; ++Frame)
	{
		Previous = Value;
		Value = UGNHudWidget::ListenVignetteStep(Value, /*bListening=*/true, 1.0f / 60.0f);
		if (Value < Previous)
		{
			++BackwardsSteps;
		}
		if (Value > 0.82f + 1e-5f)
		{
			++OverSteps;
		}
	}
	if (!TestEqual(TEXT("no upward step ever moves backwards"), BackwardsSteps, 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("the envelope never exceeds the spec's 0.82"), OverSteps, 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("120 frames of holding reach full envelope"), Value, 0.82f, 1e-4f))
	{
		return false;
	}

	BackwardsSteps = 0;
	int32 UnderSteps = 0;
	for (int32 Frame = 0; Frame < 120; ++Frame)
	{
		Previous = Value;
		Value = UGNHudWidget::ListenVignetteStep(Value, false, 1.0f / 60.0f);
		if (Value > Previous)
		{
			++BackwardsSteps;
		}
		if (Value < -1e-5f)
		{
			++UnderSteps;
		}
	}
	if (!TestEqual(TEXT("no downward step ever moves backwards either"), BackwardsSteps, 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("the envelope never goes below zero"), UnderSteps, 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("120 frames of release reach zero"), Value, 0.0f, 1e-4f))
	{
		return false;
	}

	// Starting above the ceiling clamps on the way in, not on the way out.
	if (!TestEqual(TEXT("an out-of-range start clamps to 0.82"),
		UGNHudWidget::ListenVignetteStep(5.0f, true, 0.0f), 0.82f, 1e-5f))
	{
		return false;
	}

	return true;
}

/**
 * The letterbox fraction and the pulse ring (UI_SPEC.md §4:189-190).
 *
 * Letterbox: two bars of 12 % of viewport height at full envelope, proportional
 * below it. Ring: one sine at 0.55 Hz, scale 0.86 -> 1.0, opacity 0.10 -> 0.0
 * across the phase. 0.55 and not 0.5 is the spec's own choice - "a heartbeat
 * rather than an animation" - so the rate is asserted, not just the endpoints.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudListenLetterboxAndRing,
	"GrandpaNight.Hud.Listen.LetterboxAndRingFollowTheSpecNumbers",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudListenLetterboxAndRing::RunTest(const FString& Parameters)
{
	if (!TestEqual(TEXT("no letterbox at rest"),
		UGNHudWidget::ListenLetterboxFraction(0.0f), 0.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("12 % of height at full envelope"),
		UGNHudWidget::ListenLetterboxFraction(0.82f), 0.12f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("half envelope, half the letterbox"),
		UGNHudWidget::ListenLetterboxFraction(0.41f), 0.06f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("above full clamps to 12 %"),
		UGNHudWidget::ListenLetterboxFraction(2.0f), 0.12f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("negative clamps to no letterbox"),
		UGNHudWidget::ListenLetterboxFraction(-1.0f), 0.0f))
	{
		return false;
	}

	// 0.55 Hz: phase 0.5 at half a period = 0.5/0.55 s, and 1.9 periods in
	// still wraps to 0.9. Both are interior points, so float dust cannot flip
	// a boundary comparison.
	if (!TestEqual(TEXT("the ring starts at phase 0"),
		UGNHudWidget::ListenRingPhase01(0.0f), 0.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("half a 0.55 Hz period is phase 0.5"),
		UGNHudWidget::ListenRingPhase01(0.5f / 0.55f), 0.5f, 1e-3f))
	{
		return false;
	}
	if (!TestEqual(TEXT("1.9 periods of 0.55 Hz wraps to phase 0.9"),
		UGNHudWidget::ListenRingPhase01(1.9f / 0.55f), 0.9f, 1e-3f))
	{
		return false;
	}

	if (!TestEqual(TEXT("the ring starts at scale 0.86"),
		UGNHudWidget::ListenRingScale(0.0f), 0.86f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the ring reaches scale 1.0 at the end of the phase"),
		UGNHudWidget::ListenRingScale(1.0f), 1.0f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("mid-phase the ring is half-way grown"),
		UGNHudWidget::ListenRingScale(0.5f), 0.93f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the ring starts at opacity 0.10"),
		UGNHudWidget::ListenRingOpacity(0.0f), 0.10f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("the ring reaches opacity 0 at the end of the phase"),
		UGNHudWidget::ListenRingOpacity(1.0f), 0.0f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("mid-phase the ring is half faded"),
		UGNHudWidget::ListenRingOpacity(0.5f), 0.05f, 1e-5f))
	{
		return false;
	}

	// Monotone in both directions across the phase, and clamped outside it: a
	// pulse that dims while it grows is a different gesture, not a pulse.
	float LastScale = -1.0f;
	float LastOpacity = 2.0f;
	int32 ScaleBackwards = 0;
	int32 OpacityBackwards = 0;
	for (int32 Index = 0; Index <= 10; ++Index)
	{
		const float Phase = Index / 10.0f;
		const float Scale = UGNHudWidget::ListenRingScale(Phase);
		const float Opacity = UGNHudWidget::ListenRingOpacity(Phase);
		if (Scale < LastScale)
		{
			++ScaleBackwards;
		}
		if (Opacity > LastOpacity)
		{
			++OpacityBackwards;
		}
		LastScale = Scale;
		LastOpacity = Opacity;
	}
	if (!TestEqual(TEXT("the ring only ever grows across its phase"), ScaleBackwards, 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("the ring only ever fades across its phase"), OpacityBackwards, 0))
	{
		return false;
	}
	if (!TestEqual(TEXT("phase below zero clamps to the start scale"),
		UGNHudWidget::ListenRingScale(-1.0f), 0.86f, 1e-5f))
	{
		return false;
	}
	if (!TestEqual(TEXT("phase above one clamps to the end scale"),
		UGNHudWidget::ListenRingScale(2.0f), 1.0f, 1e-5f))
	{
		return false;
	}

	return true;
}

// ===========================================================================
// WBP_CrouchIndicator (UI_SPEC.md §5.1) — G-2, owner ruling #7
// ===========================================================================

/**
 * The line exists exactly while crouched, and exists in both languages.
 *
 * The source is engine state (ACharacter::IsCrouched(), §5.1:238), so the
 * predicate is one bool and its whole rule is "crouched == visible". The copy
 * is [DRAFT] - the spec names no string - which is exactly why it is pinned
 * here: a copy change must be a deliberate edit to product AND test.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudCrouchIndicator,
	"GrandpaNight.Hud.Crouch.VisibleExactlyWhileCrouchedInBothLanguages",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudCrouchIndicator::RunTest(const FString& Parameters)
{
	if (!TestFalse(TEXT("standing shows no crouch line"),
		UGNHudWidget::ShouldShowCrouchIndicator(false)))
	{
		return false;
	}
	if (!TestTrue(TEXT("crouching shows the crouch line"),
		UGNHudWidget::ShouldShowCrouchIndicator(true)))
	{
		return false;
	}

	const FString Russian = UGNHudWidget::CrouchTextForLanguage(/*bRussian=*/true).ToString();
	const FString English = UGNHudWidget::CrouchTextForLanguage(false).ToString();

	if (!TestEqual(TEXT("the Russian line is the draft copy"),
		Russian, FString(TEXT("ПРИСЕЛ"))))
	{
		return false;
	}
	if (!TestEqual(TEXT("the English line is the draft copy"),
		English, FString(TEXT("CROUCH"))))
	{
		return false;
	}
	if (!TestTrue(TEXT("both lines are uppercase, as the spec asks"),
		Russian == Russian.ToUpper() && English == English.ToUpper()))
	{
		return false;
	}
	if (!TestTrue(TEXT("the two languages are actually different strings"),
		Russian != English))
	{
		return false;
	}
	if (!TestTrue(TEXT("neither line is empty"),
		!Russian.IsEmpty() && !English.IsEmpty()))
	{
		return false;
	}

	return true;
}

// ===========================================================================
// The stamina bar's scale half (UI_SPEC.md §3.3:145)
// ===========================================================================

/**
 * The scale pulse and the opacity pulse are ONE waveform.
 *
 * The spec asks for "scale 1.0->1.06, opacity 0.75->1.0" at 2 Hz while a held
 * breath is low. The shipped opacity trough is 0.45 (documented in the class),
 * so the shared thing that must hold is not the absolute values but the PHASE:
 * at every sample of a full 2 Hz period, the phase recovered from the opacity
 * and the phase recovered from the scale must agree. That is the assertion a
 * second, drifting sin() would fail.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNHudStaminaScale,
	"GrandpaNight.Hud.StaminaBar.ScalePulsesInPhaseWithTheOpacity",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNHudStaminaScale::RunTest(const FString& Parameters)
{
	// The gate is the opacity's gate, exactly.
	if (!TestEqual(TEXT("no scale outside a low held breath - not holding"),
		UGNHudWidget::StaminaBarScale(0.1f, /*bHoldingBreath=*/false, 0.3f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("no scale at a healthy value"),
		UGNHudWidget::StaminaBarScale(0.5f, true, 0.3f), 1.0f))
	{
		return false;
	}
	if (!TestEqual(TEXT("no scale exactly at the 0.2 edge - the gate is strict"),
		UGNHudWidget::StaminaBarScale(0.2f, true, 0.3f), 1.0f))
	{
		return false;
	}

	// 2 Hz -> period 0.5 s. t=0.125 is the opacity peak (sin = +1), t=0.375 the
	// trough (sin = -1); the scale must be at 1.06 / 1.0 at those same instants.
	if (!TestEqual(TEXT("at the opacity peak the opacity is 1.0"),
		UGNHudWidget::StaminaBarOpacity(0.1f, true, 0.125f), 1.0f, 1e-4f))
	{
		return false;
	}
	if (!TestEqual(TEXT("at the opacity peak the scale is 1.06"),
		UGNHudWidget::StaminaBarScale(0.1f, true, 0.125f), 1.06f, 1e-4f))
	{
		return false;
	}
	if (!TestEqual(TEXT("at the opacity trough the opacity is 0.45"),
		UGNHudWidget::StaminaBarOpacity(0.1f, true, 0.375f), 0.45f, 1e-4f))
	{
		return false;
	}
	if (!TestEqual(TEXT("at the opacity trough the scale is 1.0"),
		UGNHudWidget::StaminaBarScale(0.1f, true, 0.375f), 1.0f, 1e-4f))
	{
		return false;
	}

	// One full period, sixteen samples: recover the phase from each curve and
	// demand they agree. A scale driven by a second sin() with any offset or
	// inverted sign fails on the first sample where they diverge.
	int32 PhaseMismatches = 0;
	for (int32 Index = 0; Index <= 16; ++Index)
	{
		const float Seconds = (0.5f * Index) / 16.0f;
		const float Opacity = UGNHudWidget::StaminaBarOpacity(0.1f, true, Seconds);
		const float Scale = UGNHudWidget::StaminaBarScale(0.1f, true, Seconds);

		const float PhaseFromOpacity = (Opacity - 0.45f) / 0.55f;
		const float PhaseFromScale = (Scale - 1.0f) / 0.06f;
		if (!FMath::IsNearlyEqual(PhaseFromOpacity, PhaseFromScale, 1e-4f))
		{
			++PhaseMismatches;
		}
	}
	if (!TestEqual(TEXT("the two halves pulse in phase across the whole period"),
		PhaseMismatches, 0))
	{
		return false;
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
