// Night with Grandpa - tests for the menu rows' animation and palette.
//
// WHY A SEPARATE FILE, AND WHY IT IS ROOTED GrandpaNight.*
// =======================================================
// ⛔ The command that runs this suite is
//     Automation RunTests GrandpaNight+NightWithGrandpa
//     and the `+` IS LOAD-BEARING. `RunTests` is a PREFIX filter, so the
//     un-prefixed form silently skips every test rooted at the other name, does
//     not warn, does not fail, and still exits 0. That is how a suite was
//     reported as 68/68 while 16 tests had never executed. These are rooted
//     GrandpaNight.* to match the other pure-logic suites (8 in
//     GNAudioDirectorTests.cpp, 8 in GNSubtitleTests.cpp).
//
//     ⛔⛔ AND A GREEN RUN IS A STATEMENT ABOUT THE TESTS THAT WERE FOUND, NEVER
//     ABOUT THE TESTS THAT EXIST. The engine's own "Found N automation tests"
//     line is the count. A regex over source is a claim about source.
//
// WHAT IS ASSERTED HERE AND WHY IT IS NOT IN GNMenuWidgetTests.cpp
// ================================================================
// Every test below has a specific failure it catches, and the specific failure
// is named in its comment. Two of them exist ONLY because of a measurement that
// disagreed with an earlier version of this code:
//
//   * LabelContrastOnScreen exists because the existing cross-lane contrast test
//     (NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG) compares Look.Label
//     against Look.Slab and never mixes the HOVER WASH in - and the wash is a
//     full-row overlay painted under the text (UGNMenuRowWidget adds it to the
//     overlay before the accent and the label). So its hovered 7.05:1
//     is a number about a field that is never painted. The composited figure is
//     6.37:1, and before the palette change in this lane it was 4.63:1 - which
//     passes AA by 2.9% and fails on any palette nudge.
//   * SpringsAreExactInDeltaTime exists because AdvanceAppearance(0.6f, 30) is
//     what the RENDER test photographs and AdvanceAppearance(0.6f) is what the
//     UNIT tests assert. If those two disagree, the render gate is photographing
//     a state that no test holds.
//
// ⛔ NO TEST HERE WEAKENS AN EXISTING EXPECTATION. Where an existing cross-lane
// assertion and this lane's design disagreed, the palette moved, not the
// assertion: NightWithGrandpa.Menu.Widget.RowAppearanceFollowsItsState wants a
// hovered wash alpha above 0.2 and WashStrength is 0.28, which clears it with
// 40% headroom. No file this lane does not own was edited.

#include "Misc/AutomationTest.h"

#include "GNMenuButtonAnim.h"
#include "GNMenuStyle.h"
#include "GNMenuWidget.h"	// GetDefault<UGNMenuWidget>() - the page's own backdrop member

namespace GNMenuButtonAnimTestsPrivate
{
	/** WCAG AA for body text. The floor this suite holds, and the floor the
	 *  brief names. */
	constexpr float AAFloor = 4.5f;

	/** AAA, held for the RESTING state only, because that is the state a player
	 *  looks at for as long as they read the menu. */
	constexpr float AAARestFloor = 7.0f;

	/** Tolerance for "these two integrations of the same closed form agree".
	 *  float has ~7 decimal digits, and the sweep runs to 300 s, so 1e-5 is
	 *  generous by two orders of magnitude while still being far tighter than
	 *  any integration error would be. */
	constexpr float ExactTolerance = 1e-5f;

	/** Drive a fresh row to `State`, settled, with `bDestructive` as its band.
	 *
	 *  ⛔ The RAW INPUT FLAGS ARE SET AS WELL AS THE CHANNELS, and that is not
	 *  tidiness. UGNMenuWidget::ApplySlab-equivalent logic - the painted-slab
	 *  choice, and therefore every composited contrast number - is resolved from
	 *  ResolveState, which reads the INPUTS. A helper that set only the channels
	 *  would measure a hovered row on the resting slab and report a number 2:1
	 *  too good, which is the exact class of error this file exists to remove. */
	FGNMenuButtonAnim Settled(EGNMenuRowVisualState State, bool bDestructive = false)
	{
		FGNMenuButtonAnim Anim;
		Anim.bReducedMotion = true;
		Anim.Entrance = 1.0f;
		Anim.Band = bDestructive ? EGNMenuButtonBand::Destructive
			: EGNMenuButtonBand::Primary;
		Anim.bEnabled = (State != EGNMenuRowVisualState::Refused);
		Anim.bPressInput = (State == EGNMenuRowVisualState::Press);
		Anim.bFocusInput = (State == EGNMenuRowVisualState::Focus);
		Anim.bHoverInput = (State == EGNMenuRowVisualState::Hover);
		Anim.Press = Anim.bPressInput ? 1.0f : 0.0f;
		Anim.Focus = Anim.bFocusInput ? 1.0f : 0.0f;
		Anim.Hover = Anim.bHoverInput ? 1.0f : 0.0f;
		return Anim;
	}

	/** State names, so a failure reads "hovered" and not "4". */
	const TCHAR* NameOf(EGNMenuRowVisualState State)
	{
		switch (State)
		{
		case EGNMenuRowVisualState::Hover:   return TEXT("hovered");
		case EGNMenuRowVisualState::Press:   return TEXT("pressed");
		case EGNMenuRowVisualState::Focus:   return TEXT("focused");
		case EGNMenuRowVisualState::Refused: return TEXT("refused");
		case EGNMenuRowVisualState::Rest:
		default:                             return TEXT("resting");
		}
	}

	/** The slab Slate paints under a row in `State`. Duplicated here rather than
	 *  taken from the row widget deliberately: this suite must not need a widget,
	 *  a world or a tree to ask a colour question. */
	FLinearColor PaintedSlab(const FGNMenuButtonPalette& Palette,
		EGNMenuRowVisualState State)
	{
		switch (State)
		{
		case EGNMenuRowVisualState::Refused: return Palette.SlabDisabled;
		case EGNMenuRowVisualState::Press:  return Palette.SlabPressed;
		case EGNMenuRowVisualState::Hover:  return Palette.SlabHovered;
		default:                              return Palette.Slab;
		}
	}

	/** Every state, in the order the state machine ranks them. */
	struct FCase
	{
		const TCHAR* Name;
		EGNMenuRowVisualState State;
		float Floor;
	};

	const FCase Cases[] = {
		{ TEXT("resting"),                EGNMenuRowVisualState::Rest,    AAARestFloor },
		{ TEXT("hovered"),                EGNMenuRowVisualState::Hover,   AAFloor },
		{ TEXT("pressed"),                EGNMenuRowVisualState::Press,   AAFloor },
		{ TEXT("keyboard focused"),       EGNMenuRowVisualState::Focus,   AAFloor },
		{ TEXT("refused (not selectable)"), EGNMenuRowVisualState::Refused, AAFloor },
	};
}

// ===========================================================================
// THE CURVE
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpringsAreExactInDeltaTime,
	"GrandpaNight.Menu.ButtonAnim.SpringsAreExactInDeltaTime",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNSpringsAreExactInDeltaTime::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHES: the closed-form critically damped spring being replaced by
	// a numerically integrated one, or by any per-frame constant step. A naive
	// Euler spring at omega 35 with a 60 Hz step is already visibly wrong - it
	// gains energy and rings - and a per-frame lerp is a function of FRAME COUNT,
	// so the same hover would take 60 ms at 240 fps and 200 ms at 30 fps.
	//
	// WHY IT MATTERS HERE SPECIFICALLY: AdvanceAppearance(0.6f, 30) is what the
	// render test photographs and AdvanceAppearance(0.6f) is what the unit tests
	// assert. If those two do not land on the same number then the render gate is
	// photographing a state that no assertion holds, which is the failure mode
	// GNMenuWidgetRenderTests.cpp exists to avoid.
	const FGNMenuButtonPalette Palette;
	// Subdivisions are compared AGAINST EACH OTHER, not against a literal. The
	// first one becomes the reference and every other one has to match it, which
	// is a claim about the integrator rather than about a number someone typed.
	float ReferenceHover = -1.0f;
	float ReferenceWash = -1.0f;
	for (int32 Steps : { 1, 2, 8, 30, 240 })
	{
		FGNMenuButtonAnim Anim;
		Anim.bHoverInput = true;
		const float Dt = 0.6f / static_cast<float>(Steps);
		for (int32 Index = 0; Index < Steps; ++Index)
		{
			GNMenuButtonAnim::Step(Anim, Dt);
		}
		const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::Evaluate(Palette, Anim);
		AddInfo(FString::Printf(
			TEXT("%3d steps: hover %.7f, velocity %.7f, wash %.7f, entrance %.7f"),
			Steps, Anim.Hover, Anim.HoverVelocity, Look.Wash.A, Anim.Entrance));

		if (ReferenceHover < 0.0f)
		{
			ReferenceHover = Anim.Hover;
			ReferenceWash = Look.Wash.A;
		}
		else
		{
			TestTrue(FString::Printf(
				TEXT("%d steps lands on the same hover value as one step (%.7f vs %.7f)"),
				Steps, Anim.Hover, ReferenceHover),
				FMath::Abs(Anim.Hover - ReferenceHover)
					< GNMenuButtonAnimTestsPrivate::ExactTolerance);
			TestTrue(FString::Printf(
				TEXT("%d steps lands on the same wash alpha as one step (%.7f vs %.7f)"),
				Steps, Look.Wash.A, ReferenceWash),
				FMath::Abs(Look.Wash.A - ReferenceWash)
					< GNMenuButtonAnimTestsPrivate::ExactTolerance);
		}
		// The row must actually have ARRIVED, or every subdivision trivially agrees
		// on "still at zero" and the whole comparison says nothing.
		TestTrue(FString::Printf(TEXT("%d steps actually got the row there"), Steps),
			Anim.Hover > 0.99f);
	}
	// ⛔ NO COUNTER ASSERTIONS HERE (RV25-12). `Compared` was incremented once per
	// trip of a fixed `{ 1, 2, 8, 30, 240 }` loop, so `Compared >= 5` and
	// `Compared == 5` were tautologies that could not fail for any product. The
	// assertions inside the loop - each subdivision lands on the one-step value,
	// and each actually arrives - are the real content and are unchanged.

	// Velocity too, not just the value. A scheme that matches the value and not
	// the derivative agrees with the assertion above and disagrees with the NEXT
	// frame, which is the harder half to notice.
	//
	// ⛔ MEASURED AT 0.15 s AND NOT AT 0.5 s, DELIBERATELY. At 0.5 s the hover
	// channel is at 0.99999953 and its residual velocity is 1.5e-5 - the two
	// subdivisions differ by 1.5e-5 in VELOCITY because one of them has rounded
	// the residual away entirely and the other has not. Both are correct; neither
	// is a useful place to measure an integrator, because the quantity under test
	// has already decayed below the tolerance. At 0.15 s the value is ~0.967 and
	// the velocity is O(1), so a 1e-5 disagreement really would be an error.
	float Value = 0.0f;
	float Velocity = 0.0f;
	GNMenuButtonAnim::SpringStep(Value, Velocity, 1.0f, GNMenuButtonAnim::HoverInOmega, 0.15f);
	const float ValueOne = Value;
	const float VelocityOne = Velocity;
	Value = 0.0f;
	Velocity = 0.0f;
	for (int32 Index = 0; Index < 30; ++Index)
	{
		GNMenuButtonAnim::SpringStep(Value, Velocity, 1.0f,
			GNMenuButtonAnim::HoverInOmega, 0.15f / 30.0f);
	}
	AddInfo(FString::Printf(
		TEXT("0.15 s: one step %.9f / vel %.9f | thirty steps %.9f / vel %.9f"),
		ValueOne, VelocityOne, Value, Velocity));
	TestTrue(TEXT("one step of 0.15 s equals thirty steps of 1/200 s, in value"),
		FMath::Abs(ValueOne - Value) < GNMenuButtonAnimTestsPrivate::ExactTolerance);
	TestTrue(TEXT("and in velocity, which is the half a value-only check misses"),
		FMath::Abs(VelocityOne - Velocity) < GNMenuButtonAnimTestsPrivate::ExactTolerance);
	TestTrue(TEXT("and the quantities under test are big enough for that tolerance to "
		"mean something"), ValueOne > 0.5f && FMath::Abs(VelocityOne) > 0.1f);

	// A zero or negative step is a still frame, not a division by zero.
	float Still = 0.42f;
	float StillVelocity = 3.0f;
	TestEqual(TEXT("a zero step moves the value"), GNMenuButtonAnim::SpringStep(
		Still, StillVelocity, 1.0f, 35.0f, 0.0f), 0.42f);
	TestEqual(TEXT("a zero step leaves the velocity"), StillVelocity, 3.0f);
	TestEqual(TEXT("a negative step moves the value"), GNMenuButtonAnim::SpringStep(
		Still, StillVelocity, 1.0f, 35.0f, -1.0f), 0.42f);

	// ? AND THE RESTING SPRING. The assertion below reads "a spring at its
	// target with NO VELOCITY does not move", and the line above it left
	// StillVelocity at 3.0 - so it was asserting the claim against a spring
	// travelling at 3, and it failed with 0.447902 against 0.42.
	//
	// 0.447902 is not a defect. It is the closed form at GNMenuButtonAnim.cpp:50-56
	// for exactly the state it was handed, and by hand:
	//   Y = 0.42 - 0.42 = 0;  B = 3.0 + 35*0 = 3.0;  E = exp(-35/60) = 0.5580379
	//   NextY = (0 + 3.0 * (1/60)) * E = 0.0279019;  value = 0.42 + that = 0.4479019
	// which is the measured 0.447902 to seven figures. The integrator is right;
	// the setup was not the state the sentence described. The velocity is zeroed
	// now, which is what makes the sentence and the call the same claim.
	StillVelocity = 0.0f;
	TestEqual(TEXT("a spring at its target with no velocity does not move - this is "
				   "what keeps eight idle rows from drifting apart over a session"),
		GNMenuButtonAnim::SpringStep(Still, StillVelocity, 0.42f, 35.0f, 1.0f / 60.0f),
		0.42f);
	TestEqual(TEXT("and it is still at rest afterwards, velocity included"),
		StillVelocity, 0.0f);

	// ? AND THE COMPLEMENT, WHICH NOTHING ASSERTED. "At rest, it stays at rest"
	// is half a property; the other half is that a spring which is AT its target
	// but still MOVING keeps moving rather than being frozen by the target
	// matching the value. That is the bug a naive implementation has - a spring
	// that snaps whenever error is zero - and the assertion above would have
	// passed over it, because at zero velocity the two implementations agree.
	//
	// So this is asserted from the closed form rather than from a literal: with
	// y0 = 0 and v0 > 0, NextY = v0 * dt * exp(-w*dt), which is strictly positive
	// and strictly less than v0 * dt.
	float MovingValue = 0.42f;
	float MovingVelocity = 3.0f;
	const float Moved = GNMenuButtonAnim::SpringStep(
		MovingValue, MovingVelocity, 0.42f, 35.0f, 1.0f / 60.0f);
	TestTrue(FString::Printf(
			TEXT("a spring sitting ON its target but still moving keeps moving in "
				 "the direction it was going (%.6f, want > %.6f)"),
			Moved, 0.42f),
		Moved > 0.42f);
	TestTrue(TEXT("and by the closed form's own bound, less than v0*dt"),
		Moved < 0.42f + 3.0f * (1.0f / 60.0f));
	TestTrue(TEXT("while its velocity is still falling toward the target"),
		MovingVelocity < 3.0f && MovingVelocity > 0.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpringsCarryMomentumAcrossAReversal,
	"GrandpaNight.Menu.ButtonAnim.SpringsCarryMomentumAcrossAReversal",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNSpringsCarryMomentumAcrossAReversal::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHES: any regression from a second-order model to a stateless
	// one - exponential smoothing, a lerp, a SmoothAlpha. Those have no memory of
	// direction: the frame after a release they are already moving the new way.
	//
	// MEASURED on this curve, released mid-flight. TWO quantities, because they
	// are different claims and conflating them is how the first version of this
	// test ended up asserting a number it had not measured:
	//
	//     how much LONGER the channel keeps rising after the release, and
	//     how much longer it stays ABOVE the value it was released at.
	//
	//         released 10 ms in, value 0.049  ->  rises 44 ms more, +0.147
	//         released 30 ms in, value 0.283  ->  rises 34 ms more, +0.180
	//         released 50 ms in, value 0.522  ->  rises 24 ms more, +0.114
	//         released 80 ms in, value 0.769  ->  rises 13 ms more, +0.038
	//         exponential smoothing, every case                     ->  rises  0 ms
	//
	// The 30 ms case is the one that matters. A player sweeping a pointer across
	// a menu interrupts nearly every hover before it finishes, so that is the case
	// the player actually sees: the channel peaks at 0.462, a tenth of the way
	// from rest to fully lit, while an exponential smoother on the same channel
	// is at 0.241 thirty milliseconds later - BELOW where it started.
	FGNMenuButtonAnim Anim;
	Anim.bHoverInput = true;
	for (int32 Index = 0; Index < 30; ++Index)   // 30 ms at 1 kHz
	{
		GNMenuButtonAnim::Step(Anim, 0.001f);
	}
	const float AtRelease = Anim.Hover;
	const float VelocityAtRelease = Anim.HoverVelocity;
	TestTrue(TEXT("the channel is genuinely mid-flight when it is released"),
		AtRelease > 0.2f && AtRelease < 0.4f);

	// The target goes to zero. A stateless model reverses here.
	Anim.bHoverInput = false;
	GNMenuButtonAnim::Step(Anim, 0.001f);
	TestTrue(TEXT("the release does not reverse the channel on the very first step"),
		Anim.Hover > AtRelease);
	// ⛔ NOT `Velocity < 0` HERE, and the first version of this test asserted
	// exactly that and was wrong. One millisecond after the release the velocity
	// is still +12.2 per second - the channel is still being carried outward, and
	// that is the whole claim. It turns negative around 12 ms in. Asserting a
	// sign on the wrong frame would have produced a test that passed for the
	// wrong reason the moment the constants were retuned.
	TestTrue(TEXT("and the velocity is still driving it outward one millisecond in"),
		Anim.HoverVelocity > 0.0f);
	TestTrue(TEXT("but it is decaying, because the target has moved underneath it"),
		Anim.HoverVelocity < VelocityAtRelease);

	// Measure how long it keeps RISING, and require a margin under the measured
	// 34 ms rather than sitting on it.
	//
	// ⛔ THE 60 ms VALUE IS SAMPLED INSIDE THE LOOP, NOT READ AFTER IT. The first
	// version of this test looped 400 ms to find the peak and then asserted
	// "still above where it was released" on the value the loop left behind -
	// which is 400 ms of settling later, and therefore the opposite. It passed the
	// simulation and would have failed in the editor. A sample taken outside the
	// loop that produced it is a sample of the wrong time.
	float Peak = Anim.Hover;
	float PeakAtMs = 0.0f;
	float ValueAt60Ms = -1.0f;
	for (int32 Index = 0; Index < 400; ++Index)   // 400 ms at 1 kHz
	{
		GNMenuButtonAnim::Step(Anim, 0.001f);
		if (Anim.Hover > Peak)
		{
			Peak = Anim.Hover;
			PeakAtMs = static_cast<float>(Index + 1);
		}
		if ((Index + 1) == 60)
		{
			ValueAt60Ms = Anim.Hover;
		}
	}
	AddInfo(FString::Printf(
		TEXT("released at %.5f (velocity %.3f/s); peaks %.5f, %+.4f, at %.0f ms; "
			"still %.5f at 60 ms; now %.5f"),
		AtRelease, VelocityAtRelease, Peak, Peak - AtRelease, PeakAtMs,
		ValueAt60Ms, Anim.Hover));
	TestTrue(TEXT("the channel keeps rising well past the release, with a margin "
		"under the measured 34 ms"), PeakAtMs > 20.0f);
	TestTrue(TEXT("and it rises by a tenth of the way from rest to fully lit, which "
		"is not a rounding error"),
		(Peak - AtRelease) > 0.10f);
	TestTrue(TEXT("and the excursion has width - it is still above where it was "
		"released 60 ms later, against a measured 100 ms"),
		ValueAt60Ms > AtRelease);
	TestTrue(TEXT("and the 60 ms sample was taken rather than inferred"),
		ValueAt60Ms > 0.0f);
	TestTrue(TEXT("and it is on its way back down by now"), Anim.HoverVelocity < 0.0f);

	// And it really does come back down, rather than coasting. A momentum claim
	// that also passed for "this never settles" would be a worse defect.
	for (int32 Index = 0; Index < 900; ++Index)
	{
		GNMenuButtonAnim::Step(Anim, 0.001f);
	}
	TestTrue(TEXT("and it settles back to rest within a second"),
		Anim.Hover < 0.01f);
	TestTrue(TEXT("with no residual velocity"), FMath::Abs(Anim.HoverVelocity) < 0.01f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSpringsDoNotOvershoot,
	"GrandpaNight.Menu.ButtonAnim.SpringsDoNotOvershoot",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNSpringsDoNotOvershoot::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHES: the damping ratio being changed. zeta = 1 is the fastest
	// approach that does not cross the target; anything under it rings, and a
	// menu that rings past its own resting colour and comes back looks like a
	// physics toy rather than a control. This is the assertion that pins the
	// choice of zeta, because a spring with damping merely specified - rather
	// than stated as "none" - has no reason to keep it.
	float Value = 0.0f;
	float Velocity = 0.0f;
	float Highest = 0.0f;
	int32 Samples = 0;
	for (int32 Index = 0; Index < 4000; ++Index)   // 2 s at 2 kHz
	{
		GNMenuButtonAnim::SpringStep(Value, Velocity, 1.0f,
			GNMenuButtonAnim::HoverInOmega, 1.0f / 2000.0f);
		Highest = FMath::Max(Highest, Value);
		++Samples;
	}
	AddInfo(FString::Printf(TEXT("highest value over 2 s at 2 kHz: %.8f, target 1.0, %d samples"),
		Highest, Samples));
	TestTrue(TEXT("the spring never crosses its target"),
		Highest <= 1.0f + 1e-5f);
	TestTrue(TEXT("the sweep examined the curve rather than nothing"), Samples > 1000);

	// Monotone approach, which is the same statement from the other side and is
	// what "critically damped" means operationally.
	Value = 0.0f;
	Velocity = 0.0f;
	float Previous = -1.0f;
	bool bMonotone = true;
	for (int32 Index = 0; Index < 1000 && bMonotone; ++Index)
	{
		GNMenuButtonAnim::SpringStep(Value, Velocity, 1.0f, 35.0f, 0.002f);
		bMonotone = Value >= Previous;
		Previous = Value;
	}
	TestTrue(TEXT("the approach to the target is monotone"), bMonotone);

	return true;
}

// ===========================================================================
// THE LOOK
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNEveryReachableStateMeetsWCAAG,
	"GrandpaNight.Menu.ButtonAnim.EveryReachableStateMeetsWCAAG",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNEveryReachableStateMeetsWCAAG::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHES: any palette, wash-alpha or hue change that pushes a real
	// state under AA. It measures the COMPOSITED row - the Slate slab with the
	// wash already mixed in - in every state, on both bands, because the wash is
	// a full-row overlay painted UNDER the text and a number that does not mix it
	// in is a number about a field that is never painted.
	//
	// MEASURED, before and after this lane's palette change:
	//
	//     state      before    after     (composited label on the painted slab)
	//     resting    5.31:1    8.80:1
	//     hovered    4.63:1    6.37:1
	//     pressed    5.91:1   11.79:1
	//
	// "Before" is the shipped wash: Palette.Accent - a dried-blood red - at 0.34.
	// The hovered figure passed AA by 2.9%, which is not a margin, it is a
	// coincidence.
	const FGNMenuButtonPalette Palette;
	for (int32 Band = 0; Band < 2; ++Band)
	{
		const bool bDestructive = (Band == 1);
		const TCHAR* BandName = bDestructive ? TEXT("destructive") : TEXT("primary");
		for (const GNMenuButtonAnimTestsPrivate::FCase& Case :
			GNMenuButtonAnimTestsPrivate::Cases)
		{
			const FGNMenuButtonAnim Anim = GNMenuButtonAnimTestsPrivate::Settled(
				Case.State, bDestructive);
			const float Label = GNMenuButtonAnim::LabelContrastOnScreen(Palette, Anim);
			const float Value = GNMenuButtonAnim::ValueContrastOnScreen(Palette, Anim);
			AddInfo(FString::Printf(
				TEXT("%s %s: label %.2f:1, value %.2f:1, wash alpha %.3f"),
				BandName, Case.Name, Label, Value,
				GNMenuButtonAnim::EvaluateSettled(Palette, Case.State,
					bDestructive ? EGNMenuButtonBand::Destructive
					: EGNMenuButtonBand::Primary).Wash.A));
			TestTrue(FString::Printf(TEXT("a %s %s row's label reaches %.1f:1 (got %.2f:1)"),
				BandName, Case.Name, Case.Floor, Label), Label >= Case.Floor);
			TestTrue(FString::Printf(TEXT("a %s %s row's VALUE reaches %.1f:1 (got %.2f:1)"),
				BandName, Case.Name, Case.Floor, Value), Value >= Case.Floor);
		}
	}

	// The page title, over the backdrop the page actually composites onto.
	//
	// ⛔ AND IT IS READ, NOT RETYPED (RV25-3). This used to be
	// `const FLinearColor Backdrop(0.02f, 0.02f, 0.03f, 0.88f)` under a comment
	// claiming it was "taken from UGNMenuWidget::BackdropColor, GNMenuWidget.h:716"
	// - both halves wrong. The value was a constant typed here, the pointer landed
	// on GetObjectiveLineCount(), and the live member is
	// `UGNMenuWidget::BackdropColor`, which IS `GNMenuButtonAnim::BackdropColor`.
	// That constant is the one production copy every reader uses, and its
	// declaration asks the test lane to read it rather than carry a literal - so
	// this is that read. A change to the backdrop now moves the painted page and
	// this measurement together instead of leaving a test certifying a colour no
	// code draws.
	const FLinearColor Backdrop = GNMenuButtonAnim::BackdropColor;
	// ⛔ AND THE PAGE'S MEMBER IS STILL THAT CONSTANT (RV25-3, second half).
	// Reading the constant fixes the "second palette" half; this closes the other
	// one, which the finding named explicitly: change the member's initialiser at
	// GNMenuWidget.h:905 and the page repaints while this measurement keeps
	// certifying the old colour. The CDO is enough - BackdropColor is a plain
	// member with a default initialiser and GetBackdropColor() is inline, so no
	// world, widget or Slate is involved.
	const UGNMenuWidget* const PageCDO = GetDefault<UGNMenuWidget>();
	if (TestNotNull(TEXT("the menu widget class default object exists"), PageCDO))
	{
		// Exact equality, NOT Equals(..., 0.0f): FLinearColor::Equals compares with
		// a STRICT `<` against its tolerance (Color.h:342-345), so a zero tolerance
		// is false even for identical colours - that form can never pass. operator==
		// is the per-channel exact comparison this check means (Color.h:332-335).
		TestTrue(TEXT("the page's own backdrop is the constant this ratio is measured against"),
			PageCDO->GetBackdropColor() == GNMenuButtonAnim::BackdropColor);
	}
	const FLinearColor Composited(Backdrop.R * Backdrop.A, Backdrop.G * Backdrop.A,
		Backdrop.B * Backdrop.A, 1.0f);
	const float TitleRatio = GNMenuButtonAnim::ContrastRatio(Palette.Title, Composited);
	AddInfo(FString::Printf(TEXT("title on the composited backdrop: %.2f:1"), TitleRatio));
	TestTrue(TEXT("the page title reaches AAA against the backdrop"), TitleRatio >= 7.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheHoverWashIsNotTheAccentColour,
	"GrandpaNight.Menu.ButtonAnim.TheHoverWashIsNotTheAccentColour",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheHoverWashIsNotTheAccentColour::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHES: THE NAMED DEFECT. The wash used to BE Palette.Accent - a
	// dried-blood red - at 0.34, over a full row, and it composited to sRGB
	// #926366, which is brick. Two structural facts made that the wash's problem
	// rather than a taste call:
	//
	//   1. UGNMenuRowWidget::ApplyAppearance paints only Accent, HoverWash, Label
	//      and Value. The SLAB is a static FButtonStyle installed once when the
	//      row is built, so the slab-lift term in FAppearance::Slab reached no
	//      widget at all.
	//   2. The wash border is added FIRST to the row's overlay - before the accent
	//      and before the label - so it paints behind them, and its hue is seen
	//      across the whole width of the row, not as a three-pixel mark.
	//
	// Together: the wash was the ONLY animated hover signal the row had, and it
	// was red. This asserts it is not, by measuring warmth rather than by
	// comparing two palette constants - a constant comparison would pass if
	// somebody set WashBase to a different brick.
	const FGNMenuButtonPalette Palette;
	// A LOCAL three-state list, deliberately not the namespace's five: this test is
	// about the wash hue on the states a player actually hovers; pressed and
	// refused are covered by their own assertions below. Reusing the shared FCase
	// would also drag in its Floor field, which has no meaning here.
	struct FWashCase
	{
		const TCHAR* Name;
		EGNMenuRowVisualState State;
	};
	const FWashCase Cases[] = {
		{ TEXT("resting"),  EGNMenuRowVisualState::Rest },
		{ TEXT("hovered"),  EGNMenuRowVisualState::Hover },
		{ TEXT("focused"),  EGNMenuRowVisualState::Focus },
	};
	for (const FWashCase& Case : Cases)
	{
		const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::EvaluateSettled(
			Palette, Case.State, EGNMenuButtonBand::Primary);
		const FLinearColor Back = GNMenuButtonAnim::ComposeOver(Palette.Slab,
			Look.Wash, Look.Wash.A);
		const float Warmth = Back.R - Back.B;
		AddInfo(FString::Printf(
			TEXT("%s primary row composites to R %.4f, G %.4f, B %.4f (warmth %+.4f)"),
			Case.Name, Back.R, Back.G, Back.B, Warmth));
		// The old wash measured +0.1537 here. 0.02 is an order of magnitude below
		// anything that reads as a warm cast and still above the +0.0 of a
		// perfectly neutral slab, so this floor is about "not brick", not "grey".
		TestTrue(FString::Printf(TEXT("a %s primary row is not warm (warmth %+.4f, limit +0.02)"),
			Case.Name, Warmth), Warmth <= 0.02f);
	}

	// And the specific old value, restated as a regression guard so the failure
	// message names what it used to be rather than just a number.
	const FLinearColor LegacyBack = GNMenuButtonAnim::ComposeOver(Palette.SlabHovered,
		FLinearColor(0.640f, 0.145f, 0.120f, 1.0f), 0.34f);
	AddInfo(FString::Printf(
		TEXT("the legacy wash would composite a hovered row to warmth %+.4f"),
		LegacyBack.R - LegacyBack.B));
	TestTrue(TEXT("the legacy wash was warm enough to be the defect that was reported"),
		LegacyBack.R - LegacyBack.B > 0.10f);

	// The wash is not simply the accent under another name either - the two
	// differ in hue, so the bar can keep all the colour on this row.
	const FGNMenuButtonAnim::FAppearance Hovered = GNMenuButtonAnim::EvaluateSettled(
		Palette, EGNMenuRowVisualState::Hover, EGNMenuButtonBand::Primary);
	TestTrue(TEXT("the wash hue is not the accent hue"),
		FMath::Abs(Hovered.Wash.R - Palette.Accent.R) > 0.2f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDestructiveIsDistinguishableAtRest,
	"GrandpaNight.Menu.ButtonAnim.DestructiveIsDistinguishableAtRest",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNDestructiveIsDistinguishableAtRest::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: "first-class state" being true only while the pointer is
	// over the row. This was MEASURED and failed: with the wash gated entirely on
	// hover and focus, a resting primary row and a resting destructive row
	// composited to the IDENTICAL slab, both #3E4046, and the only difference
	// between "Quit" and "Play Settings" was a three-pixel bar at 42% alpha. The
	// one row on the page that ends the game was the hardest one to find.
	const FGNMenuButtonPalette Palette;
	const FGNMenuButtonAnim::FAppearance Primary = GNMenuButtonAnim::EvaluateSettled(
		Palette, EGNMenuRowVisualState::Rest, EGNMenuButtonBand::Primary);
	const FGNMenuButtonAnim::FAppearance Destructive = GNMenuButtonAnim::EvaluateSettled(
		Palette, EGNMenuRowVisualState::Rest, EGNMenuButtonBand::Destructive);

	const FLinearColor PrimaryBack = GNMenuButtonAnim::ComposeOver(Palette.Slab,
		Primary.Wash, Primary.Wash.A);
	const FLinearColor DestructiveBack = GNMenuButtonAnim::ComposeOver(Palette.Slab,
		Destructive.Wash, Destructive.Wash.A);
	AddInfo(FString::Printf(
		TEXT("at rest: primary composes to %.4f/%.4f/%.4f, destructive to %.4f/%.4f/%.4f"),
		PrimaryBack.R, PrimaryBack.G, PrimaryBack.B,
		DestructiveBack.R, DestructiveBack.G, DestructiveBack.B));
	TestTrue(TEXT("a resting destructive row composites differently from a primary one"),
		FMath::Abs(DestructiveBack.R - PrimaryBack.R) > 0.01f);
	TestTrue(TEXT("and differs in warmth, not only in overall level"),
		(DestructiveBack.R - DestructiveBack.B) > (PrimaryBack.R - PrimaryBack.B) + 0.01f);

	// The bar is different in HUE, not only in brightness, so the two bands are
	// separable by someone who cannot compare intensities.
	const float PrimaryHue = Primary.Accent.G / FMath::Max(Primary.Accent.R, KINDA_SMALL_NUMBER);
	const float DestructiveHue = Destructive.Accent.G / FMath::Max(Destructive.Accent.R, KINDA_SMALL_NUMBER);
	AddInfo(FString::Printf(TEXT("bar G/R at rest: primary %.4f, destructive %.4f"),
		PrimaryHue, DestructiveHue));
	TestTrue(TEXT("the destructive bar is a different hue, not just a different level"),
		FMath::Abs(DestructiveHue - PrimaryHue) > 0.15f);

	// And the row is still a first-class ROW: its text is unchanged, because one
	// fact does not need three signals.
	TestEqual(TEXT("a destructive row's label is the ordinary label"),
		Destructive.Label.R, Primary.Label.R);
	TestEqual(TEXT("a destructive row's value is the ordinary value"),
		Destructive.Value.B, Primary.Value.B);

	// Every destructive state still has to be legible, not just the resting one.
	for (const GNMenuButtonAnimTestsPrivate::FCase& Case : GNMenuButtonAnimTestsPrivate::Cases)
	{
		const FGNMenuButtonAnim Anim = GNMenuButtonAnimTestsPrivate::Settled(
			Case.State, true);
		const float Ratio = GNMenuButtonAnim::LabelContrastOnScreen(Palette, Anim);
		AddInfo(FString::Printf(TEXT("destructive %s: %.2f:1"), Case.Name, Ratio));
		TestTrue(FString::Printf(
			TEXT("a destructive %s row reaches %.1f:1 (got %.2f:1)"),
			Case.Name, Case.Floor, Ratio), Ratio >= Case.Floor);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheAccentBarIsReportedHonestly,
	"GrandpaNight.Menu.ButtonAnim.TheAccentBarIsReportedHonestly",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheAccentBarIsReportedHonestly::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: a palette change that quietly puts the accent bar out of
	// reach as a boundary, and - the reason this test exists rather than a
	// contrast assertion - the temptation to raise AccentRestAlpha until the bar
	// clears 3:1 and a lit up the whole menu to fix it.
	//
	// The honest arithmetic, asserted rather than described:
	//   * Palette.Accent at FULL opacity reaches 3.39:1 against Palette.Slab, so
	//     3:1 is reachable for this mark in principle.
	//   * At the resting alpha of 0.32 it lands at 1.77:1, and it is asserted at
	//     that number rather than at a flattering one.
	//
	// WCAG 1.4.11 asks 3:1 of a graphical object only where that object is
	// REQUIRED TO UNDERSTAND THE CONTENT. This bar is decorative - the row is
	// understood by its label, which is measured at 8.80:1 - so 1.4.11 does not
	// bind here. What binds is that the claim is stated, because the project's
	// own light boundary element (FGNMenuStyle::Rule, 4.96:1 against the live
	// composited backdrop - see the rule test) shows it knows how to make a
	// boundary visible, and the bar is not that element.
	const FGNMenuButtonPalette Palette;
	const float AtFull = GNMenuButtonAnim::ContrastRatio(Palette.Accent, Palette.Slab);
	const FLinearColor AtRest = GNMenuButtonAnim::ComposeOver(Palette.Slab, Palette.Accent,
		GNMenuButtonAnim::AccentRestAlpha);
	const float RestRatio = GNMenuButtonAnim::ContrastRatio(AtRest, Palette.Slab);
	AddInfo(FString::Printf(
		TEXT("accent bar vs the slab: %.2f:1 at full opacity, %.2f:1 at the resting alpha %.2f"),
		AtFull, RestRatio, GNMenuButtonAnim::AccentRestAlpha));
	TestTrue(TEXT("the bar can reach 3:1 as a boundary at full opacity, so a future "
		"resting alpha COULD satisfy 1.4.11"), AtFull >= 3.0f);
	TestTrue(TEXT("the resting alpha is stated, not aspirational"), RestRatio < 3.0f);

	// The resting bar must also be visible as a MARK - three widgets and a
	// measured paint cost for something nobody can see is the failure in the
	// other direction, and it is the one this lane's own predecessor had.
	TestTrue(TEXT("the resting bar is a mark rather than a ghost"),
		GNMenuButtonAnim::AccentRestAlpha >= 0.25f);

	// Hover must be a clear step from rest.
	TestTrue(TEXT("hover is a visible step above rest"),
		GNMenuButtonAnim::AccentHoverAlpha - GNMenuButtonAnim::AccentRestAlpha >= 0.5f);

	// And a hover wash at full hover must clear the existing cross-lane assertion
	// with room. NightWithGrandpa.Menu.Widget.RowAppearanceFollowsItsState wants
	// > 0.2 on a row settled for
	// 0.5 s; the reason it is named here is that WashStrength is the single knob
	// most likely to be turned down again, and this is the number that would stop
	// it.
	const float HoverWash = GNMenuButtonAnim::WashStrength;
	AddInfo(FString::Printf(TEXT("WashStrength %.3f against a cross-lane floor of 0.2"),
		HoverWash));
	TestTrue(TEXT("the hover wash clears the existing cross-lane floor with margin"),
		HoverWash > 0.24f);

	return true;
}

// ===========================================================================
// THE STATE MACHINE
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheStateMachineIsResolvedInOnePlace,
	"GrandpaNight.Menu.ButtonAnim.TheStateMachineIsResolvedInOnePlace",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheStateMachineIsResolvedInOnePlace::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: a new state added as a branch inside Evaluate instead of in
	// ResolveState. "What does hovered-AND-refused mean" has exactly one answer
	// and it used to be settled by whichever branch happened to be written last;
	// this pins the order so it cannot drift silently.
	//
	//     Refused > Press > Focus > Hover > Rest
	//
	// Focus outranks hover because the pad is the deliberate input: a player who
	// navigated to a row and then brushed the pointer across it has not
	// un-decided anything.
	struct FCase
	{
		const TCHAR* What;
		bool bHover;
		bool bPress;
		bool bFocus;
		bool bEnabled;
		EGNMenuRowVisualState Expected;
	};
	const FCase Cases[] = {
		{ TEXT("nothing set"),                     false, false, false, true,  EGNMenuRowVisualState::Rest },
		{ TEXT("hover only"),                      true,  false, false, true,  EGNMenuRowVisualState::Hover },
		{ TEXT("press only"),                      false, true,  false, true,  EGNMenuRowVisualState::Press },
		{ TEXT("focus only"),                      false, false, true,  true,  EGNMenuRowVisualState::Focus },
		{ TEXT("hover and press"),                 true,  true,  false, true,  EGNMenuRowVisualState::Press },
		{ TEXT("hover and focus"),                 true,  false, true,  true,  EGNMenuRowVisualState::Focus },
		{ TEXT("press and focus"),                 false, true,  true,  true,  EGNMenuRowVisualState::Press },
		{ TEXT("all three, enabled"),              true,  true,  true,  true,  EGNMenuRowVisualState::Press },
		{ TEXT("hover only, refused"),             true,  false, false, false, EGNMenuRowVisualState::Refused },
		{ TEXT("all three, refused"),              true,  true,  true,  false, EGNMenuRowVisualState::Refused },
		{ TEXT("nothing set, refused"),            false, false, false, false, EGNMenuRowVisualState::Refused },
	};
	for (const FCase& Case : Cases)
	{
		FGNMenuButtonAnim Anim;
		Anim.bHoverInput = Case.bHover;
		Anim.bPressInput = Case.bPress;
		Anim.bFocusInput = Case.bFocus;
		Anim.bEnabled = Case.bEnabled;
		// Compared as an integer rather than with TestEqual on the enum: this suite
		// must not depend on the engine having a LexToString for a scoped enum,
		// and a name in the failure text is worth more than a pretty one.
		TestTrue(FString::Printf(TEXT("%s resolves to %s (got %s)"), Case.What,
			GNMenuButtonAnimTestsPrivate::NameOf(Case.Expected),
			GNMenuButtonAnimTestsPrivate::NameOf(
				GNMenuButtonAnim::ResolveState(Anim))),
			GNMenuButtonAnim::ResolveState(Anim) == Case.Expected);
	}

	// ⛔ ResolveState is NOT what Evaluate paints from, and routing it through
	// there would throw away every spring in this file. This asserts the two
	// genuinely differ, so a future refactor that conflates them fails here
	// rather than on screen.
	FGNMenuButtonAnim MidFlight;
	MidFlight.bHoverInput = true;
	GNMenuButtonAnim::Step(MidFlight, 0.03f);
	TestTrue(TEXT("30 ms into a hover the row is truthfully Hover"),
		GNMenuButtonAnim::ResolveState(MidFlight) == EGNMenuRowVisualState::Hover);
	TestTrue(TEXT("but its channels have not arrived, so the two answers differ"),
		MidFlight.Hover < 0.9f);
	// And the look really is in between, which is the thing that is lost.
	const FGNMenuButtonPalette Palette;
	const float RestAccent = GNMenuButtonAnim::Evaluate(Palette, MidFlight).Accent.A;
	TestTrue(TEXT("and the paint is genuinely between the two states"),
		RestAccent > 0.12f && RestAccent < 0.98f);

	return true;
}

// ===========================================================================
// THE REFUSAL
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNARefusedRowRefusesVisiblyAndOnce,
	"GrandpaNight.Menu.ButtonAnim.ARefusedRowRefusesVisiblyAndOnce",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNARefusedRowRefusesVisiblyAndOnce::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: three separate things.
	//
	//   1. THE LATCH. A refusal shake that re-arms on every frame of a HELD press
	//      is a vibration, not a refusal. The latch is what makes the difference
	//      and this asserts it by holding the press.
	//   2. THE ABSENCE OF A CALLER. Step arms the refusal on its own, from the one
	//      signal visible without cooperation from any other file: a press on a
	//      row that cannot be taken. That is deliberate, because a refusal nobody
	//      wired up is a refusal nobody gets.
	//   3. THE COLOUR CHANNEL. ShakeOffsetPx is an offset, and only a row widget
	//      can apply it - and as of this writing nothing reads it. So the refusal
	//      is ALSO carried by the accent bar, and if that flash is ever removed a
	//      refused row would refuse in silence.
	//
	//      ⛔ THE FLASH IS ASSERTED AS A STEP FROM THE SAME ROW, NOT AS AN
	//      ABSOLUTE ALPHA. A refused row's bar is dimmed to 35% before the flash
	//      lands, so the absolute figure is low by design; the claim worth
	//      asserting is that the refusal is visibly louder than the same row
	//      sitting refused and idle. A threshold typed as "above 0.30" would be a
	//      taste number that a retune breaks without breaking anything.
	const FGNMenuButtonPalette Palette;

	// The baseline: this row, refused, not currently refusing.
	// The baseline Evaluate() is given an ANIM, not a state: a row that refuses
	// selection (bEnabled false) and is not currently being refused (RefusalAge 0).
	FGNMenuButtonAnim RefusedBaseline;
	RefusedBaseline.bEnabled = false;
	const float RefusedIdle = GNMenuButtonAnim::Evaluate(Palette, RefusedBaseline).Accent.A;

	FGNMenuButtonAnim Anim;
	Anim.bEnabled = false;
	Anim.bPressInput = true;
	GNMenuButtonAnim::Step(Anim, 1.0f / 60.0f);
	TestTrue(TEXT("Step arms the refusal with no caller cooperation"),
		Anim.RefusalAge < GNMenuButtonAnim::RefusalShakeDuration);

	// Sample the shake, and the flash, over the whole run.
	float Largest = 0.0f;
	int32 Samples = 0;
	float FlashPeak = 0.0f;
	for (int32 Index = 0; Index < 60; ++Index)   // 1 s at 60 Hz
	{
		GNMenuButtonAnim::Step(Anim, 1.0f / 60.0f);
		const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::Evaluate(Palette, Anim);
		Largest = FMath::Max(Largest, FMath::Abs(Look.ShakeOffsetPx));
		FlashPeak = FMath::Max(FlashPeak, Look.Accent.A);
		++Samples;
	}
	AddInfo(FString::Printf(
		TEXT("held press for 1 s: largest shake %.3f px, peak accent alpha %.3f "
			"(same row idle and refused: %.3f), %d samples"),
		Largest, FlashPeak, RefusedIdle, Samples));
	TestTrue(TEXT("the refusal actually moves"), Largest > 1.0f);
	TestTrue(TEXT("the movement is a few pixels, not a slide across the menu"),
		Largest < GNMenuButtonAnim::RefusalShakeAmplitudePx + 0.5f);
	TestTrue(TEXT("the refusal is also a COLOUR change, so it survives a caller that "
		"reads nothing but colours"),
		FlashPeak > RefusedIdle + 0.15f);
	TestTrue(TEXT("the sweep examined the run"), Samples >= 60);

	// The latch: a held press does not keep restarting it.
	TestEqual(TEXT("and it stops at the end of its run rather than running forever"),
		Anim.RefusalAge, GNMenuButtonAnim::RefusalShakeDuration);
	TestEqual(TEXT("with the shake exactly back at zero"),
		GNMenuButtonAnim::Evaluate(Palette, Anim).ShakeOffsetPx, 0.0f);
	TestEqual(TEXT("no refusal is in progress"), GNMenuButtonAnim::RefusalAmount(Anim), 0.0f);

	// And a second, discrete refusal does restart it - otherwise the latch would
	// have swallowed the feature.
	FGNMenuButtonAnim Second;
	Second.bEnabled = false;
	Second.bPressInput = true;
	GNMenuButtonAnim::Step(Second, 1.0f / 60.0f);
	GNMenuButtonAnim::TriggerRefusal(Second);
	TestTrue(TEXT("an explicit refusal re-arms a finished one"),
		GNMenuButtonAnim::RefusalAmount(Second) > 0.5f);

	// The envelope shape itself: 1 at the instant, monotonically gone after.
	TestEqual(TEXT("the refusal is at full strength at age zero"),
		GNMenuButtonAnim::RefusalAmount(Second), 1.0f);
	float Previous = 1.0f;
	bool bMonotone = true;
	for (float Age = 0.01f; Age < GNMenuButtonAnim::RefusalShakeDuration; Age += 0.01f)
	{
		FGNMenuButtonAnim Probe;
		Probe.RefusalAge = Age;
		const float Amount = GNMenuButtonAnim::RefusalAmount(Probe);
		bMonotone = bMonotone && (Amount <= Previous);
		Previous = Amount;
	}
	TestTrue(TEXT("and its envelope only ever decays"), bMonotone);
	TestEqual(TEXT("a refusal past its run is zero, not a negative extrapolation"),
		GNMenuButtonAnim::RefusalShakePx(9.0f, 3.2f), 0.0f);
	TestEqual(TEXT("a negative age is zero"), GNMenuButtonAnim::RefusalShakePx(-1.0f, 3.2f), 0.0f);
	TestEqual(TEXT("and a zero amplitude is zero at every age, which is how reduced "
		"motion reaches it"), GNMenuButtonAnim::RefusalShakePx(0.05f, 0.0f), 0.0f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNReducedMotionRemovesTravelAndKeepsMeaning,
	"GrandpaNight.Menu.ButtonAnim.ReducedMotionRemovesTravelAndKeepsMeaning",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNReducedMotionRemovesTravelAndKeepsMeaning::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: reduced motion implemented as "slower" (which is not what
	// the setting means), or as "no visual change at all" (which would make a
	// refused row look enabled).
	//
	// ⛔ It IS AN EXPLICIT FLAG AND NOTHING MORE, AND THAT IS DELIBERATE. Wiring
	// it to the engine's own accessibility setting needs an API that cannot be
	// verified without the editor, and inventing a cvar name would be worse than
	// a default that is obviously false. Reported as a Phase B wiring item.
	const FGNMenuButtonPalette Palette;

	FGNMenuButtonAnim Anim;
	Anim.bReducedMotion = true;
	Anim.bHoverInput = true;
	GNMenuButtonAnim::Step(Anim, 1.0f / 60.0f);
	AddInfo(FString::Printf(
		TEXT("one 16 ms step under reduced motion: hover %.6f, velocity %.6f"),
		Anim.Hover, Anim.HoverVelocity));
	TestEqual(TEXT("one step lands exactly on the target"), Anim.Hover, 1.0f);
	TestEqual(TEXT("with no residual velocity"), Anim.HoverVelocity, 0.0f);

	// And the destination is the SAME destination the animated path reaches, so
	// reduced motion is not a second, differently-tuned animation.
	const FGNMenuButtonAnim Settled = GNMenuButtonAnimTestsPrivate::Settled(
		EGNMenuRowVisualState::Hover);
	const float Reduced = GNMenuButtonAnim::ContrastRatio(
		GNMenuButtonAnim::Evaluate(Palette, Anim).Label,
		GNMenuButtonAnim::ComposeOver(Palette.SlabHovered,
			GNMenuButtonAnim::Evaluate(Palette, Anim).Wash,
			GNMenuButtonAnim::Evaluate(Palette, Anim).Wash.A));
	const float Normal = GNMenuButtonAnim::LabelContrastOnScreen(Palette, Settled);
	AddInfo(FString::Printf(TEXT("hovered label contrast: reduced %.2f:1, normal %.2f:1"),
		Reduced, Normal));
	TestTrue(TEXT("both land in the same place visually"),
		FMath::Abs(Reduced - Normal) < 0.2f);

	// No idle breath, no shake - but a colour change is not motion, so a refused
	// row still says so.
	TestEqual(TEXT("the idle breath is off"), GNMenuButtonAnim::BreathGain(Anim), 0.0f);
	FGNMenuButtonAnim Refused;
	Refused.bReducedMotion = true;
	Refused.bEnabled = false;
	Refused.bPressInput = true;
	GNMenuButtonAnim::Step(Refused, 1.0f / 60.0f);
	const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::Evaluate(Palette, Refused);
	AddInfo(FString::Printf(TEXT("refused under reduced motion: shake %.4f px, accent %.4f"),
		Look.ShakeOffsetPx, Look.Accent.A));
	TestEqual(TEXT("the refusal does not move"), Look.ShakeOffsetPx, 0.0f);
	TestTrue(TEXT("but it is still visibly different from an enabled row"),
		Look.Accent.A > 0.20f);

	// Reduced motion still WAITS OUT the stagger. It removes travel, not ordering.
	FGNMenuButtonAnim Staggered;
	Staggered.bReducedMotion = true;
	Staggered.EntranceDelay = 0.20f;
	Staggered.EntranceCountdown = 0.20f;
	for (int32 Index = 0; Index < 6; ++Index)
	{
		GNMenuButtonAnim::Step(Staggered, 1.0f / 60.0f);   // 100 ms, less than the delay
	}
	TestEqual(TEXT("a staggered row has not appeared yet under reduced motion"),
		Staggered.Entrance, 0.0f);
	for (int32 Index = 0; Index < 20; ++Index)
	{
		GNMenuButtonAnim::Step(Staggered, 1.0f / 60.0f);   // now past the delay
	}
	TestEqual(TEXT("and appears at once once its turn comes"), Staggered.Entrance, 1.0f);

	return true;
}

// ===========================================================================
// THE IDLE BREATH
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheBreathYieldsToInteraction,
	"GrandpaNight.Menu.ButtonAnim.TheBreathYieldsToInteraction",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheBreathYieldsToInteraction::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: the breath running under a hover. This is the single
	// largest change from the sine and it is NOT a waveform argument - a sine has
	// no state, so it cannot know the player is there, so it keeps breathing
	// under a held hover, and two motions on one 55px element read as noise
	// rather than as a row that notices you.
	// ⛔ "RESTING" HERE MEANS A ROW THAT HAS FINISHED ARRIVING. A
	// default-constructed FGNMenuButtonAnim has Entrance = 0, so it is mid-
	// entrance and is deliberately silent. The first version of this test asked a
	// default row for full breath strength and correctly failed, which is the
	// entrance gate working.
	FGNMenuButtonAnim Rest;
	Rest.Entrance = 1.0f;
	TestEqual(TEXT("a resting row breathes at full strength"),
		GNMenuButtonAnim::BreathGain(Rest), 1.0f);

	// ...and a default row, mid-entrance, is silent - asserted here rather than
	// only in the entrance test, because "rest" is the word that misleads here.
	TestEqual(TEXT("and a row that has not finished arriving does not"),
		GNMenuButtonAnim::BreathGain(FGNMenuButtonAnim()), 0.0f);

	FGNMenuButtonAnim Hover;
	Hover.Entrance = 1.0f;
	Hover.Hover = 1.0f;
	TestEqual(TEXT("a hovered row does not breathe"), GNMenuButtonAnim::BreathGain(Hover), 0.0f);

	FGNMenuButtonAnim Press;
	Press.Entrance = 1.0f;
	Press.Press = 1.0f;
	TestEqual(TEXT("a pressed row does not breathe"), GNMenuButtonAnim::BreathGain(Press), 0.0f);

	FGNMenuButtonAnim Focus;
	Focus.Entrance = 1.0f;
	Focus.Focus = 1.0f;
	TestTrue(TEXT("a focused row does not breathe"), GNMenuButtonAnim::BreathGain(Focus) < 0.01f);

	// A REFUSED row keeps breathing. It is idle, not interacted with - it is the
	// one row a player looks at while deciding NOT to, so it is the one row whose
	// lamp should still be alive.
	FGNMenuButtonAnim Refused;
	Refused.Entrance = 1.0f;
	Refused.bEnabled = false;
	Refused.Focus = 1.0f;
	TestEqual(TEXT("a refused row keeps breathing, because focus is not what dimmed it"),
		GNMenuButtonAnim::BreathGain(Refused), 1.0f);

	// A refusal in progress attenuates it hard, so the shake is not fighting a
	// drift. ⛔ "SILENCED" WOULD BE THE WRONG WORD AND A WRONG ASSERTION: the
	// envelope is 0.81 one frame in, so the gate is 0.19, not 0. It is quiet, not
	// mute, and a test demanding 0.0 here would be demanding a discontinuity the
	// product deliberately does not have.
	FGNMenuButtonAnim Shaking;
	Shaking.Entrance = 1.0f;
	Shaking.bEnabled = false;
	Shaking.bPressInput = true;
	GNMenuButtonAnim::Step(Shaking, 1.0f / 60.0f);
	AddInfo(FString::Printf(TEXT("breath gain during a refusal: %.3f"),
		GNMenuButtonAnim::BreathGain(Shaking)));
	TestTrue(TEXT("a row that is refusing right now is quiet, not breathing"),
		GNMenuButtonAnim::BreathGain(Shaking) < 0.25f);
	TestTrue(TEXT("but not discontinuous"),
		GNMenuButtonAnim::BreathGain(Shaking) > 0.0f);

	// And a row mid-entrance is not breathing either - the entrance is motion and
	// two motions on one element is the thing being avoided.
	FGNMenuButtonAnim Entering;
	Entering.Entrance = 0.0f;
	TestEqual(TEXT("a row mid-entrance does not breathe"),
		GNMenuButtonAnim::BreathGain(Entering), 0.0f);

	// The gate is bounded, so it can never invert a subtraction into a negative
	// amplitude and drive an alpha below zero.
	for (float HoverAmount = 0.0f; HoverAmount <= 1.0f; HoverAmount += 0.05f)
	{
		FGNMenuButtonAnim Probe;
		Probe.Entrance = 1.0f;
		Probe.Hover = HoverAmount;
		const float Gain = GNMenuButtonAnim::BreathGain(Probe);
		if (Gain < 0.0f || Gain > 1.0f)
		{
			AddError(FString::Printf(TEXT("breath gain left 0..1 at hover %.2f: %.4f"),
				HoverAmount, Gain));
			return false;
		}
	}

	// The visible consequence, not just the gate: a settled hover must actually
	// stop moving. Sampled across a full breath period with nothing else changing.
	const FGNMenuButtonPalette Palette;
	FGNMenuButtonAnim Held = GNMenuButtonAnimTestsPrivate::Settled(
		EGNMenuRowVisualState::Hover);
	// Settled() turns reduced motion on to suppress the breath; turn it back off
	// so this measures the GAIN rather than the flag.
	Held.bReducedMotion = false;
	float MinAccent = 1.0f;
	float MaxAccent = 0.0f;
	for (int32 Index = 0; Index < 240; ++Index)   // 4 s, longer than one period
	{
		GNMenuButtonAnim::Step(Held, 1.0f / 60.0f);
		const float Alpha = GNMenuButtonAnim::Evaluate(Palette, Held).Accent.A;
		MinAccent = FMath::Min(MinAccent, Alpha);
		MaxAccent = FMath::Max(MaxAccent, Alpha);
	}
	AddInfo(FString::Printf(TEXT("a held hover: accent alpha %.4f .. %.4f (swing %.4f)"),
		MinAccent, MaxAccent, MaxAccent - MinAccent));
	TestTrue(TEXT("a held hover is still - the bar does not keep breathing"),
		MaxAccent - MinAccent < 1e-4f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheBreathIsBoundedAndAperiodic,
	"GrandpaNight.Menu.ButtonAnim.TheBreathIsBoundedAndAperiodic",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheBreathIsBoundedAndAperiodic::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: two things, one of them a named weakness of the sine this
	// replaced.
	//
	//   1. A WEIGHT CHANGE THAT BREAKS THE RANGE. The weights sum to 1, so the
	//      weighted sum of three partials is inside -1..1 and the result is inside
	//      0..1 with no second clamp. Reweight them without renormalising and this
	//      fails - which is the point of having the bound asserted rather than
	//      assumed.
	//   2. A RETURN TO A SINGLE PARTIAL. One sine of period 3.6 s completes 33
	//      cycles in two minutes: a player who looks away for ten seconds comes
	//      back to the IDENTICAL frame. 1 : 1/phi : 1/phi^2 has no common period,
	//      because phi is irrational. The assertion below cannot be satisfied by
	//      any single partial, and it is the assertion that says so.
	int32 Samples = 0;
	float Minimum = 1.0f;
	float Maximum = 0.0f;
	for (float Time = 0.0f; Time < 300.0f; Time += 0.37f)
	{
		const float Value = GNMenuButtonAnim::ShimmerValue(Time, 0.37f);
		Minimum = FMath::Min(Minimum, Value);
		Maximum = FMath::Max(Maximum, Value);
		++Samples;
		if (Value < 0.0f || Value > 1.0f)
		{
			AddError(FString::Printf(TEXT("the breath left 0..1 at t=%.2f: %.5f"),
				Time, Value));
			return false;
		}
	}
	AddInfo(FString::Printf(
		TEXT("%d samples over 300 s: min %.5f, max %.5f"), Samples, Minimum, Maximum));
	TestTrue(TEXT("the sweep actually examined the curve rather than nothing"), Samples > 500);
	TestTrue(TEXT("the breath uses its whole range, so it is not a near-flat drift"),
		Maximum - Minimum > 0.5f);

	// ⛔ THE A PERIODICITY ASSERTION. This is the one a single sine cannot pass.
	double LargestRepeat = 0.0f;
	for (float Time = 0.0f; Time < 20.0f; Time += 0.05f)
	{
		LargestRepeat = FMath::Max(LargestRepeat, FMath::Abs(
			GNMenuButtonAnim::ShimmerValue(Time, 0.0f)
			- GNMenuButtonAnim::ShimmerValue(
				Time + GNMenuButtonAnim::BreathPeriod, 0.0f)));
	}
	AddInfo(FString::Printf(
		TEXT("largest difference between the curve now and one period from now: %.5f"),
		LargestRepeat));
	TestTrue(TEXT("the breath does NOT repeat after one period - a single sine would"),
		LargestRepeat > 0.05f);

	// A row's phase must actually change what it does, or the de-synchronisation
	// the menu relies on is not happening.
	const float PhaseA = GNMenuButtonAnim::ShimmerValue(1.234f, 0.0f);
	const float PhaseB = GNMenuButtonAnim::ShimmerValue(1.234f, 0.618034f);
	AddInfo(FString::Printf(TEXT("phase 0.000 -> %.5f, phase 0.618 -> %.5f"), PhaseA, PhaseB));
	TestTrue(TEXT("two rows with different phases are genuinely out of step"),
		FMath::Abs(PhaseA - PhaseB) > 0.05f);

	// ⛔ THE PROJECTION (RV25-10). The block that used to be here never called
	// ShimmerValue at all: it synthesised its own three sines at the three
	// authored periods and counted how many swung above 0.5, which is 3 for ANY
	// plausible BreathPeriod. Zeroing the third weight in ShimmerValue left it
	// green, because the two-block composite assertion that followed
	// ((High-Low) > 0.5) passes for a single sine, which swings 1.0.
	//
	// What follows projects the PRODUCT's own waveform onto each partial over
	// 300 s: (2/N) * sum((S(t)-0.5) * sin(2*pi*t/T_i)). For incommensurate sines
	// the cross-talk is O(1/(T*df)) - about 0.001 here - so a partial dropped to
	// zero weight collapses its own coefficient to a few thousandths while the
	// other two stay near their authored values. Expected coefficients are
	// 0.25 / 0.15 / 0.10, half the authored 0.50/0.30/0.20 weights because
	// ShimmerValue's outer 0.5 maps the weighted sum into 0..1.
	//
	// The floor is 0.02 - a fifth of the smallest authored weight and an order of
	// magnitude above the cross-talk. It is deliberately NOT the exact weight:
	// this test asks "present", and the exact weights are a taste decision that a
	// future reweight may change without making a partial disappear.
	struct FShimmerPartial
	{
		double Period;
		const TCHAR* Name;
	};
	const FShimmerPartial ShimmerPartials[3] = {
		{ GNMenuButtonAnim::BreathPeriod, TEXT("base (BreathPeriod)") },
		{ GNMenuButtonAnim::BreathPeriod * GNMenuButtonAnim::Golden,
			TEXT("golden-ratio detune") },
		{ GNMenuButtonAnim::BreathPeriod * GNMenuButtonAnim::Golden * GNMenuButtonAnim::Golden,
			TEXT("golden^2 detune") } };
	constexpr double ShimmerWindow = 300.0;
	constexpr int32 ShimmerSamples = 3000;
	for (const FShimmerPartial& Partial : ShimmerPartials)
	{
		double Coefficient = 0.0;
		for (int32 Sample = 0; Sample < ShimmerSamples; ++Sample)
		{
			// Midpoint sampling, so the 300 s window is symmetric about 0.
			const double Time = (Sample + 0.5) * (ShimmerWindow / ShimmerSamples);
			const double Breath = static_cast<double>(GNMenuButtonAnim::ShimmerValue(
				static_cast<float>(Time), 0.0f)) - 0.5;
			Coefficient += Breath * FMath::Sin(2.0 * PI * Time / Partial.Period);
		}
		Coefficient *= 2.0 / ShimmerSamples;
		AddInfo(FString::Printf(
			TEXT("projection onto the %s partial: %.4f (authored 0.25 / 0.15 / 0.10)"),
			Partial.Name, static_cast<float>(Coefficient)));
		TestTrue(FString::Printf(
				TEXT("the %s partial is present in the product's own waveform "
					 "(projection %.4f, needed >= 0.02)"),
				Partial.Name, static_cast<float>(Coefficient)),
			Coefficient >= 0.02);
	}

	return true;
}

// ===========================================================================
// THE ENTRANCE
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheEntranceStaggersInOrderAndIsExact,
	"GrandpaNight.Menu.ButtonAnim.TheEntranceStaggersInOrderAndIsExact",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheEntranceStaggersInOrderAndIsExact::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: the stagger delay being SUBTRACTED from the step every
	// frame instead of consumed. That bug only shows up as a row which never
	// arrives, and it is invisible on a two-row page - which is why it needs an
	// assertion about the total rather than a screenshot.
	//
	// It also catches the window growing with the row count: nineteen settings
	// rows at 55 ms each would open the menu with a one-second wait, which is lag
	// rather than choreography.
	for (int32 Count : { 1, 2, 4, 9, 19, 30 })
	{
		const float First = GNMenuButtonAnim::EntranceDelayFor(0, Count);
		const float Last = GNMenuButtonAnim::EntranceDelayFor(Count - 1, Count);
		AddInfo(FString::Printf(TEXT("%2d rows: first %.3f s, last %.3f s, window %.3f s"),
			Count, First, Last, Last - First));
		TestEqual(TEXT("the first row always starts immediately"), First, 0.0f);
		TestTrue(FString::Printf(TEXT("a %d-row page finishes staggering within the cap"),
			Count), Last <= GNMenuButtonAnim::MaxEntranceWindow + KINDA_SMALL_NUMBER);

		bool bMonotone = true;
		for (int32 Index = 1; Index < Count; ++Index)
		{
			bMonotone = bMonotone
				&& (GNMenuButtonAnim::EntranceDelayFor(Index, Count)
					>= GNMenuButtonAnim::EntranceDelayFor(Index - 1, Count));
		}
		TestTrue(FString::Printf(
			TEXT("a %d-row page arrives in INDEX order - a page that assembles top to "
				"bottom is what a reader expects"), Count), bMonotone);

		// No two adjacent rows share a delay on any of these page sizes, so the
		// stagger cannot collapse into two groups.
		if (Count > 2)
		{
			bool bDistinct = true;
			for (int32 Index = 1; Index < Count; ++Index)
			{
				bDistinct = bDistinct && (GNMenuButtonAnim::EntranceDelayFor(Index, Count)
					> GNMenuButtonAnim::EntranceDelayFor(Index - 1, Count));
			}
			TestTrue(FString::Printf(TEXT("a %d-row page staggers, it does not group"), Count),
				bDistinct);
		}
	}

	// The delay is consumed, so the total entrance clock after any subdivision is
	// max(0, sum(Dt) - Delay). This is what keeps the render test's
	// AdvanceAppearance(0.6f, 30) and the unit tests' AdvanceAppearance(0.6f)
	// showing the same page.
	const float Delay = GNMenuButtonAnim::EntranceDelayFor(3, 9);
	for (int32 Steps : { 1, 8, 30, 240 })
	{
		FGNMenuButtonAnim Anim;
		Anim.EntranceDelay = Delay;
		Anim.EntranceCountdown = Delay;
		for (int32 Index = 0; Index < Steps; ++Index)
		{
			GNMenuButtonAnim::Step(Anim, 0.6f / static_cast<float>(Steps));
		}
		AddInfo(FString::Printf(TEXT("row 3 of 9, 0.6 s in %3d steps: entrance %.8f"),
			Steps, Anim.Entrance));
		TestTrue(FString::Printf(
			TEXT("row 3 of 9 reaches the same entrance in %d steps"), Steps),
			Anim.Entrance > 0.99f);
	}

	// And the delay is real: a row that has not had its turn does not move.
	FGNMenuButtonAnim Waiting;
	Waiting.EntranceDelay = 0.40f;
	Waiting.EntranceCountdown = 0.40f;
	for (int32 Index = 0; Index < 12; ++Index)   // 200 ms, less than the delay
	{
		GNMenuButtonAnim::Step(Waiting, 1.0f / 60.0f);
	}
	TestEqual(TEXT("a row before its turn has not started"), Waiting.Entrance, 0.0f);
	TestTrue(TEXT("and still has delay left"), Waiting.EntranceCountdown > 0.15f);
	TestEqual(TEXT("while the authored delay is untouched, because Step consumes a "
		"countdown rather than mutating the input"), Waiting.EntranceDelay, 0.40f);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNTheEntranceNeverHidesText,
	"GrandpaNight.Menu.ButtonAnim.TheEntranceNeverHidesText",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNTheEntranceNeverHidesText::RunTest(const FString& Parameters)
{
	// ⛔⛔ THE MOST IMPORTANT TEST IN THIS FILE.
//
//	 An entrance that fades text in is an invisible-menu soft-lock waiting for
//	 any tick that does not arrive. It is not a hypothetical: the shipped
//	 settings page shipped as a single row with no Back button, and every
//	 assertion in the suite was green while it did.
//
//	 This lane gates the entrance on the accent bar and the wash. It does NOT gate
//	 it on the label or the value, and this assertion is why that stays true: a
//	 future "let's fade the row in as well" is caught here rather than by a player
//	 staring at an empty menu.
	const FGNMenuButtonPalette Palette;
	for (float Entrance = 0.0f; Entrance <= 1.0f; Entrance += 0.1f)
	{
		FGNMenuButtonAnim Anim;
		Anim.Entrance = Entrance;
		const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::Evaluate(Palette, Anim);
		TestTrue(FString::Printf(
			TEXT("at entrance %.1f the label is fully opaque (got alpha %.3f)"),
			Entrance, Look.Label.A), Look.Label.A >= 1.0f - KINDA_SMALL_NUMBER);
		TestTrue(FString::Printf(
			TEXT("at entrance %.1f the value is fully opaque (got alpha %.3f)"),
			Entrance, Look.Value.A), Look.Value.A >= 1.0f - KINDA_SMALL_NUMBER);
	}

	// The gate does something, though - otherwise the test above would pass for a
	// lane that had quietly removed the entrance.
	FGNMenuButtonAnim NotYet;
	NotYet.Entrance = 0.0f;
	FGNMenuButtonAnim Fully = NotYet;
	Fully.Entrance = 1.0f;
	const FGNMenuButtonAnim::FAppearance Early = GNMenuButtonAnim::Evaluate(Palette, NotYet);
	const FGNMenuButtonAnim::FAppearance Late = GNMenuButtonAnim::Evaluate(Palette, Fully);
	AddInfo(FString::Printf(
		TEXT("entrance 0.0: accent alpha %.3f, wash %.3f | entrance 1.0: accent %.3f, wash %.3f"),
		Early.Accent.A, Early.Wash.A, Late.Accent.A, Late.Wash.A));
	// ⛔ NOT A MAGNITUDE FLOOR (RV25-12). The old form was
	// `Late.Accent.A > Early.Accent.A + 0.2f`, which leaves a margin of 0.008 at
	// the authored values (0.32 - 0.32 x 0.35 = 0.208). Retuning EntranceFloor to
	// 0.40 - a legal floor - gives 0.192 and reddens the test while the property
	// it is named for (the bar ramps in, and the text never moves) still holds.
	// What is asserted instead is the shape: a strict increase, and that at a full
	// entrance the bar lands exactly on the authored resting alpha (the breath is
	// zero at Time 0, so the arithmetic is exact).
	TestTrue(TEXT("the accent bar does ramp in"), Late.Accent.A > Early.Accent.A);
	TestTrue(FString::Printf(
			TEXT("and at a full entrance it lands on the authored resting alpha "
				 "(%.4f vs %.4f)"), Late.Accent.A, GNMenuButtonAnim::AccentRestAlpha),
		FMath::IsNearlyEqual(Late.Accent.A, GNMenuButtonAnim::AccentRestAlpha,
			KINDA_SMALL_NUMBER));
	// ⛔ THE FLOOR IS ON THE GATE, NOT ON THE ALPHA. The resting accent alpha is
	// 0.32 and the entrance gate at Entrance = 0 is EntranceFloor = 0.35, so the
	// resting painted alpha is 0.112 - not 0.35. The first version of this test
	// compared the alpha against the floor constant and failed by 0.238, which
	// said nothing about the product; the claim is about the product of the two.
	TestTrue(TEXT("but from a floor, not from nothing - a bar that starts at zero "
		"looks broken for the first frames"),
		Early.Accent.A >= GNMenuButtonAnim::AccentRestAlpha * GNMenuButtonAnim::EntranceFloor
			- KINDA_SMALL_NUMBER);
	TestTrue(TEXT("and a row that has never ticked is still visible"),
		Early.Accent.A > 0.05f);
	TestEqual(TEXT("the entrance is exposed for a caller that wants a render transform"),
		Early.Entrance, 0.0f);

	return true;
}

// ===========================================================================
// THE MEASUREMENT ITSELF
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNContrastIsMeasuredOnTheCompositedRow,
	"GrandpaNight.Menu.ButtonAnim.ContrastIsMeasuredOnTheCompositedRow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNContrastIsMeasuredOnTheCompositedRow::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: a contrast number taken against the slab alone, which is
	// what NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG does - it compares
	// Look.Label against Look.Slab and never mixes the hover wash in. The wash is
	// a full-row overlay painted UNDER the text (the row's overlay adds it
	// first), so that test's 7.05:1 for a
	// hovered row is a number about a field that is never painted.
	//
	// This asserts that the two numbers genuinely DIFFER and that the composited
	// one is the LOWER, so a future "fix" which quietly measures the easy field
	// fails here instead of shipping a false pass. Nothing in this lane may edit
	// that test; this is the note explaining what it does not measure.
	const FGNMenuButtonPalette Palette;
	FGNMenuButtonAnim Hovered = GNMenuButtonAnimTestsPrivate::Settled(
		EGNMenuRowVisualState::Hover);
	const FGNMenuButtonAnim::FAppearance Look = GNMenuButtonAnim::Evaluate(Palette, Hovered);

	const float Naive = GNMenuButtonAnim::ContrastRatio(Look.Label, Look.Slab);
	const float Composited = GNMenuButtonAnim::LabelContrastOnScreen(Palette, Hovered);
	AddInfo(FString::Printf(
		TEXT("a hovered row: label vs Slab %.2f:1, label vs the COMPOSITED row %.2f:1"),
		Naive, Composited));
	TestTrue(TEXT("the two measurements are not the same number"),
		FMath::Abs(Naive - Composited) > 0.2f);
	TestTrue(TEXT("and the composited one is the lower, as it must be - the wash is "
		"between the text and the slab"), Composited < Naive);

	// The reason, stated as an assertion: Look.Slab is a field no widget reads.
	// UGNMenuRowWidget::ApplyAppearance sets Accent, HoverWash, Label and Value
	// and nothing else; the slab is a static FButtonStyle installed once when the
	// row is built. So Look.Slab is NOT what is painted - the painted slab is
	// Slate's own brush for the state, chosen by the raw inputs.
	const FLinearColor Painted = GNMenuButtonAnimTestsPrivate::PaintedSlab(Palette,
		EGNMenuRowVisualState::Hover);
	TestTrue(TEXT("the painted slab for a hovered row is Slate's SlabHovered, not the "
		"animation's Slab field"), Painted.R == Palette.SlabHovered.R);
	TestTrue(TEXT("and the animation's Slab field is something else entirely"),
		FMath::Abs(Look.Slab.R - Painted.R) > 1e-4f);

	// And the composited helper agrees with a hand-composed background, so the
	// helper is not quietly doing its own thing.
	const FLinearColor ByHand = GNMenuButtonAnim::ComposeOver(Painted, Look.Wash, Look.Wash.A);
	TestTrue(TEXT("the composited background matches a hand composition"),
		FMath::Abs(GNMenuButtonAnim::ContrastRatio(Look.Label, ByHand) - Composited)
			< 1e-4f);

	// ComposeOver must not destroy the wash's own alpha, which is the one number
	// a caller is most likely to want back.
	const FLinearColor Composed = GNMenuButtonAnim::ComposeOver(Palette.Slab,
		Palette.WashBase, 0.28f);
	TestEqual(TEXT("compositing yields an opaque result"), Composed.A, 1.0f);
	TestTrue(TEXT("and it actually moved off the base"),
		FMath::Abs(Composed.R - Palette.Slab.R) > 1e-4f);
	TestEqual(TEXT("a zero alpha returns the base untouched"),
		GNMenuButtonAnim::ComposeOver(Palette.Slab, Palette.WashBase, 0.0f).R, Palette.Slab.R);
	TestEqual(TEXT("a full alpha returns the wash itself"),
		GNMenuButtonAnim::ComposeOver(Palette.Slab, Palette.WashBase, 1.0f).R, Palette.WashBase.R);

	// ContrastRatio's own contract: identical colours are 1:1, and alpha is
	// ignored by design.
	TestTrue(TEXT("identical colours are 1:1"),
		FMath::IsNearlyEqual(GNMenuButtonAnim::ContrastRatio(Palette.Slab, Palette.Slab),
			1.0f, 1e-5f));
	TestTrue(TEXT("the ratio is symmetric"),
		FMath::IsNearlyEqual(
			GNMenuButtonAnim::ContrastRatio(Palette.Label, Palette.Slab),
			GNMenuButtonAnim::ContrastRatio(Palette.Slab, Palette.Label), 1e-5f));
	const FLinearColor Faded(Palette.Label.R, Palette.Label.G, Palette.Label.B, 0.1f);
	TestTrue(TEXT("alpha does not change the measured ratio, which is why the wash "
		"has to be composited rather than passed through"),
		FMath::IsNearlyEqual(GNMenuButtonAnim::ContrastRatio(Faded, Palette.Slab),
			GNMenuButtonAnim::ContrastRatio(Palette.Label, Palette.Slab), 1e-5f));

	// And a value/label palette that cannot be told apart is legible and useless.
	TestTrue(TEXT("the value colour is distinguishable from the label colour"),
		GNMenuButtonAnim::ContrastRatio(Palette.Value, Palette.Label) < 4.0f);

	return true;
}

// ===========================================================================
// THE SECOND PALETTE, RESOLVED
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMenuStyleIsADerivationNotASecondPalette,
	"GrandpaNight.Menu.ButtonAnim.MenuStyleIsADerivationNotASecondPalette",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMenuStyleIsADerivationNotASecondPalette::RunTest(const FString& Parameters)
{
	// WHAT IT CATCHS: FGNMenuStyle growing back into a palette.
	//
	// MEASURED: `FGNMenuStyle` had ZERO C++ consumers. Not one call site outside
	// its own header and .cpp, for any of FGNMenuStyle, EGNMenuTextRole,
	// EGNMenuFontSize or EGNMenuRowState - and 0 WidgetBlueprint assets, so no
	// asset could hold a reference to its enums either. It was a second source
	// for one screen, holding a second type scale (34/18/18/14 against
	// FGNMenuTypeScale's 13/46/19/21/18) and slabs that were twenty times darker
	// in linear light than FGNMenuButtonPalette's.
	//
	// Deleting it was rejected: _staging/build/author_ui_style.py emits the file
	// (includes it at :52, palette at :370, emit at :605, :617, :633) and
	// Research/ui_style_assets_2026-09-30.md documents it, and neither belongs to
	// the lane that would have to fix the reference. So the palette moved OUT and
	// every accessor became a DERIVATION. That is assertable, and asserting it is
	// the only thing that stops the literals creeping back.
	const FGNMenuButtonPalette Palette;

	struct FRowCase { EGNMenuRowState State; const FLinearColor* From; const TCHAR* Name; };
	const FRowCase Rows[] = {
		{ EGNMenuRowState::Normal,  &Palette.Slab,         TEXT("Normal") },
		{ EGNMenuRowState::Hovered, &Palette.SlabHovered,  TEXT("Hovered") },
		{ EGNMenuRowState::Pressed,  &Palette.SlabPressed,  TEXT("Pressed") },
		{ EGNMenuRowState::Disabled, &Palette.SlabDisabled, TEXT("Disabled") },
	};
	for (const FRowCase& Row : Rows)
	{
		const FLinearColor Got = FGNMenuStyle::RowFill(Row.State);
		TestTrue(FString::Printf(TEXT("RowFill(%s) IS FGNMenuButtonPalette's colour, "
			"not a second copy of it"), Row.Name),
			Got == *Row.From);
	}

	struct FTextCase { EGNMenuTextRole Role; const FLinearColor* From; const TCHAR* Name; };
	const FTextCase Texts[] = {
		{ EGNMenuTextRole::Title,         &Palette.Title,         TEXT("Title") },
		{ EGNMenuTextRole::Label,         &Palette.Label,         TEXT("Label") },
		{ EGNMenuTextRole::Value,         &Palette.Value,         TEXT("Value") },
		{ EGNMenuTextRole::LabelDisabled, &Palette.LabelDisabled, TEXT("LabelDisabled") },
	};
	for (const FTextCase& Text : Texts)
	{
		const FLinearColor Got = FGNMenuStyle::Text(Text.Role);
		TestTrue(FString::Printf(TEXT("Text(%s) IS FGNMenuButtonPalette's colour"),
			Text.Name), Got == *Text.From);
	}

	// THE BACKDROP. Two functions returned a backdrop: this one, opaque sRGB
	// #242830, and UGNMenuWidget::BackdropColor, which is
	// (0.020, 0.020, 0.030) at 0.88 and is the MEASURED one. They were nearly
	// the same colour and the difference was the alpha - the translucent one lets
	// the scene read through behind the panel, which is the whole reason the menu
	// lane left it alone. Reconciled toward the measured value.
	const FLinearColor Backdrop = FGNMenuStyle::Backdrop();
	AddInfo(FString::Printf(
		TEXT("backdrop %.3f/%.3f/%.3f at %.2f"), Backdrop.R, Backdrop.G, Backdrop.B,
		Backdrop.A));
	TestTrue(TEXT("the backdrop is the measured translucent value"),
		FMath::IsNearlyEqual(Backdrop.R, 0.020f, 1e-4f)
		&& FMath::IsNearlyEqual(Backdrop.G, 0.020f, 1e-4f)
		&& FMath::IsNearlyEqual(Backdrop.B, 0.030f, 1e-4f));
	TestTrue(TEXT("and it is translucent, which is what lets the scene read through"),
		Backdrop.A < 1.0f);
	TestTrue(TEXT("the alpha is the measured 0.88, not a rounded 0.9"),
		FMath::IsNearlyEqual(Backdrop.A, 0.88f, 1e-4f));

	// And the title is legible on it - the same assertion the page's own test
	// makes, run here so the two backdrops cannot drift apart unnoticed.
	const FLinearColor Composited(Backdrop.R * Backdrop.A, Backdrop.G * Backdrop.A,
		Backdrop.B * Backdrop.A, 1.0f);
	TestTrue(TEXT("and the title still reaches AAA on it"),
		GNMenuButtonAnim::ContrastRatio(Palette.Title, Composited) >= 7.0f);

	// THE 2px RULE DISAGREEMENT. ApplyToBorder used to set FMargin(1) as padding
	// while treating the brush as a hairline, and the menu lane built the title
	// rule with a USizeBox instead - so mixing the two constructions produced a
	// line two pixels thicker than either alone. The rule is one pixel tall and
	// adds no padding, so both constructions produce the same one pixel.
	TestTrue(TEXT("the rule is one pixel thick, and it is one NUMBER"),
		FMath::IsNearlyEqual(FGNMenuStyle::RuleThickness, 1.0f));

	// ⛔ THE BRUSH FACT, WHICH IS THE WHOLE REASON THIS FILE SURVIVED. The
	// shipped row rendered #A1A1AB (linear 0.356) while the code asked for a
	// 0.10 tint, because SButton::OnPaint (SButton.cpp:182-189, specifically :188)
	// is a PURE MULTIPLY and multiply cannot brighten. So the brush must have no
	// resource to inherit and no procedural fill: TintColor is its only channel.
	const FSlateBrush Brush = FGNMenuStyle::FlatBrush(FLinearColor(0.5f, 0.25f, 0.125f, 1.0f));
	TestTrue(TEXT("the flat brush draws as an image, not as a box or a border"),
		Brush.DrawAs == ESlateBrushDrawType::Image);
	TestTrue(TEXT("and has no image type to look up"),
		Brush.GetImageType() == ESlateBrushImageType::NoImage);
	TestTrue(TEXT("and carries no resource object for an inherited brush to override"),
		Brush.GetResourceObject() == nullptr);
	// ⛔ AND THE FIGURES AN EARLIER VERSION OF THIS COMMENT "CORRECTED" WERE
	// THEMSELVES WRONG (RV25-8). GNMenuStyle.h claimed "measured 4.76:1 against
	// the backdrop". Recomputed with the project's own ContrastRatio, the live
	// composited backdrop gives the figure printed below, 4.96:1 - and 4.76:1 is
	// exactly what the OLD opaque #242830 gives. So the header's number was not
	// irreproducible; it measured a backdrop the style no longer returns, which is
	// a pointer error and not a wrong constant.
	//
	// The retraction that replaced it was worse. "1.73:1 for #242830" is not
	// reproducible: it needs a backdrop luminance of 0.1454, and no colour in this
	// palette has one (1.77:1 is the accent at rest over the slab, a different
	// pair). "12.18:1 against the live backdrop" is IMPOSSIBLE for this colour
	// against ANY backdrop: the maximum is against pure black,
	// (0.2881 + 0.05) / 0.05 = 6.76:1, and 12.18 would need a negative backdrop
	// luminance. The CLAIM the number supported - that this light element carries
	// the boundary on a screen whose fills cannot - survives comfortably at 4.96:1;
	// the numbers did not. This is asserted rather than merely corrected, so the
	// next person to change a colour finds out.
	AddInfo(FString::Printf(TEXT("the rule measures %.2f:1 against the live composited "
		"backdrop (the old opaque #242830 gives 4.76:1; the superseded retraction's "
		"1.73 and 12.18 are both wrong - 6.76 is the maximum possible)"),
		GNMenuButtonAnim::ContrastRatio(FGNMenuStyle::Rule(), Composited)));
	TestTrue(TEXT("and the rule is a real boundary, unlike the accent bar"),
		GNMenuButtonAnim::ContrastRatio(FGNMenuStyle::Rule(), Composited) >= 3.0f);

	// THE TYPE SCALE COLLISION, RESOLVED BY REMOVAL. FGNMenuStyle's FontSize and
	// EGNMenuFontSize are gone; FGNMenuTypeScale is the only type scale any code
	// calls. There is nothing to compare here at runtime
	// because there is nothing left to compare - and that is the point, so the
	// assertion is that the roles that USED to carry a size still resolve a
	// colour, and resolve the live one.
	TestTrue(TEXT("a role still resolves, so removing the size parameter did not "
		"remove the role"),
		FGNMenuStyle::Text(EGNMenuTextRole::Label).R == Palette.Label.R);

	return true;
}
