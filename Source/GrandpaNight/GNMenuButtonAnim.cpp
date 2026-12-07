// Night with Grandpa - the menu rows' curve. See GNMenuButtonAnim.h for why
// this is a pure function rather than a UWidgetAnimation, why it is a critically
// damped spring rather than an exponential smoother, and for the four
// measurements (contrast, brush type, engine default colour, composited hover)
// that motivated it.

#include "GNMenuButtonAnim.h"

namespace GNMenuButtonAnim
{
	float SmoothAlpha(float Dt, float Rate)
	{
		// A zero or negative step is not a fast animation, it is no animation.
		// Clamping here rather than at the call site means every caller gets the
		// same guarantee, and a caller that passes a 0 delta gets a still frame
		// instead of a divide by zero or a 1.0 jump.
		if (!(Dt > 0.0f) || !(Rate > 0.0f))
		{
			return 0.0f;
		}
		return 1.0f - FMath::Exp(-Dt * Rate);
	}

	// =========================================================================
	// THE SPRING
	// =========================================================================

	float SpringStep(float& InOutValue, float& InOutVelocity,
		float Target, float Omega, float Dt)
	{
		// Same contract as SmoothAlpha above, and for the same reason: every
		// caller gets the guarantee instead of each one remembering it.
		if (!(Dt > 0.0f))
		{
			return InOutValue;
		}
		if (!(Omega > 0.0f))
		{
			// No spring is a snap, and a snap has no velocity to carry.
			InOutVelocity = 0.0f;
			return Target;
		}

		// Closed form for zeta = 1, unit mass. With y = Value - Target:
		//     y(t)  = (y0 + (v0 + w*y0) * t) * exp(-w*t)
		//     y'(t) = (v0 - w*(v0 + w*y0) * t) * exp(-w*t)
		//
		// B must be formed from the INCOMING velocity, which is why it is a local
		// rather than a second read of InOutVelocity after the assignment below.
		const float Y = InOutValue - Target;
		const float B = InOutVelocity + Omega * Y;
		const float E = FMath::Exp(-Omega * Dt);

		const float NextY = (Y + B * Dt) * E;
		InOutVelocity = (InOutVelocity - Omega * B * Dt) * E;
		InOutValue = Target + NextY;
		return InOutValue;
	}

	namespace Private
	{
		/** Pick the angular frequency by DIRECTION of travel, so attack and
		 *  release are different curves from one expression. Compared against
		 *  the target rather than against zero, so a channel that overshoots its
		 *  own rest (a spring mid-correction) still chooses the release rate. */
		float OmegaToward(float Value, float Target, float InOmega, float OutOmega)
		{
			return (Target > Value) ? InOmega : OutOmega;
		}

		/** Move one channel with one spring. Reduced motion snaps instead, which
		 *  is the whole of what reduced motion means here: the destination is the
		 *  same, the travel is not. */
		void AdvanceChannel(float& Value, float& Velocity, float Target,
			float InOmega, float OutOmega, bool bReducedMotion, float Dt)
		{
			if (bReducedMotion)
			{
				Value = Target;
				Velocity = 0.0f;
				return;
			}
			SpringStep(Value, Velocity, Target,
				OmegaToward(Value, Target, InOmega, OutOmega), Dt);
		}
	}

	// =========================================================================
	// REFUSAL
	// =========================================================================

	float RefusalAmount(const FGNMenuButtonAnim& Anim)
	{
		if (!(Anim.RefusalAge >= 0.0f) || !(Anim.RefusalAge < RefusalShakeDuration))
		{
			return 0.0f;
		}
		const float T = Anim.RefusalAge / RefusalShakeDuration;
		// A SQUARED tail rather than a cosine window. A window would be a fourth
		// oscillation on top of a 21 Hz one, and 21 Hz x 0.40 s is 8.4 cycles, so
		// the "window" would itself be oscillating and would cancel most of the
		// shake. The square is monotone, reaches zero exactly at the end, and has
		// zero first derivative there - so the shake stops rather than being cut.
		const float Tail = FMath::Square(1.0f - T);
		const float Decay = FMath::Exp(-Anim.RefusalAge / RefusalShakeTau);
		return FMath::Clamp(Decay * Tail, 0.0f, 1.0f);
	}

	float RefusalShakePx(float Age, float AmplitudePx)
	{
		// A non-positive amplitude is how reduced motion reaches this function, so
		// the branch is here and not at every call site. An age outside the run is
		// zero rather than an extrapolation: RefusalAge is clamped to
		// RefusalShakeDuration in Step precisely so that a row which has never
		// refused and a row whose refusal finished are indistinguishable.
		if (!(Age >= 0.0f) || !(Age < RefusalShakeDuration) || !(AmplitudePx > 0.0f))
		{
			return 0.0f;
		}
		const float T = Age / RefusalShakeDuration;
		const float Tail = FMath::Square(1.0f - T);
		const float Decay = FMath::Exp(-Age / RefusalShakeTau);
		const float Osc = FMath::Sin(2.0f * PI * RefusalShakeHz * Age);
		return AmplitudePx * Decay * Osc * Tail;
	}

	void TriggerRefusal(FGNMenuButtonAnim& Anim)
	{
		Anim.RefusalAge = 0.0f;
		// bRefusalArmed is deliberately NOT set here. Step owns that latch, and an
		// explicit trigger that also set it would leave Step unable to re-arm on
		// the next genuinely new refusal while the press is still held.
	}

	// =========================================================================
	// STEP
	// =========================================================================

	void Step(FGNMenuButtonAnim& Anim, float Dt)
	{
		// Time is MONOTONE, not advanced by a zero step: it adds Max(0, Dt), so a
		// paused frame leaves it unchanged. "Never goes backwards" is the property
		// the animation needs; "advances anyway" would be a different claim.
		Anim.Time += FMath::Max(0.0f, Dt);

		// A refusal is armed when a press is OBSERVED on a row that cannot be
		// taken. The row widget keeps blocked rows Slate-enabled precisely so
		// that press arrives (UGNMenuRowWidget::ApplyState); without that, a
		// disabled SButton never emits OnPressed and this branch cannot fire.
		// The latch is what stops a HELD press from restarting the shake every
		// frame - a shake that retriggers every frame of a held button is a
		// vibration, not a refusal.
		const bool bRefusalNow = (!Anim.bEnabled) && Anim.bPressInput;
		if (bRefusalNow && !Anim.bRefusalArmed)
		{
			TriggerRefusal(Anim);
		}
		Anim.bRefusalArmed = bRefusalNow;
		Anim.RefusalAge = FMath::Min(Anim.RefusalAge + FMath::Max(0.0f, Dt),
			RefusalShakeDuration);

		if (!(Dt > 0.0f))
		{
			return;
		}

		// A disabled row is not a row the pointer left: every interaction target
		// folds to zero, so the channels fall to rest on their own and Evaluate
		// never has to blend two answers.
		const float HoverTarget = (Anim.bEnabled && Anim.bHoverInput) ? 1.0f : 0.0f;
		const float PressTarget = (Anim.bEnabled && Anim.bPressInput) ? 1.0f : 0.0f;
		const float FocusTarget = (Anim.bEnabled && Anim.bFocusInput) ? 1.0f : 0.0f;

		Private::AdvanceChannel(Anim.Hover, Anim.HoverVelocity, HoverTarget,
			HoverInOmega, HoverOutOmega, Anim.bReducedMotion, Dt);
		Private::AdvanceChannel(Anim.Press, Anim.PressVelocity, PressTarget,
			PressInOmega, PressOutOmega, Anim.bReducedMotion, Dt);
		Private::AdvanceChannel(Anim.Focus, Anim.FocusVelocity, FocusTarget,
			FocusInOmega, FocusOutOmega, Anim.bReducedMotion, Dt);

		// The stagger. The delay is CONSUMED rather than subtracted every frame -
		// subtracting a constant delay forever would mean a row with a delay longer
		// than the session never arrives, and a row with a delay shorter than one
		// frame would arrive mid-frame. Consuming it makes the total entrance
		// clock after N steps exactly max(0, sum(Dt) - Delay) for ANY subdivision,
		// which is what keeps AdvanceAppearance(0.6f, 30) and
		// AdvanceAppearance(0.6f) showing the same page.
		const float Pending = FMath::Max(0.0f, Anim.EntranceCountdown);
		const float Consumed = FMath::Min(Pending, Dt);
		Anim.EntranceCountdown = Pending - Consumed;
		const float EntranceDt = Dt - Consumed;

		if (Anim.bReducedMotion)
		{
			// Reduced motion still WAITS out the stagger. It removes travel, not
			// ordering; a page whose rows all appeared at once would be a
			// different defect, not an accessibility feature.
			if (Anim.EntranceCountdown <= 0.0f)
			{
				Anim.Entrance = 1.0f;
				Anim.EntranceVelocity = 0.0f;
			}
		}
		else if (EntranceDt > 0.0f)
		{
			SpringStep(Anim.Entrance, Anim.EntranceVelocity, 1.0f,
				EntranceOmega, EntranceDt);
		}
	}

	// =========================================================================
	// THE BREATH
	// =========================================================================

	float ShimmerValue(float Time, float Phase)
	{
		// Three partials at golden-ratio detune rather than one sine. See the
		// header: a single partial has a common period of 3.6 s and therefore
		// returns the identical frame every 3.6 s, and 1 : 1/phi : 1/phi^2 has no
		// common period at all because phi is irrational.
		//
		// The weights are 0.50 / 0.30 / 0.20 and sum to 1, so the weighted sum is
		// inside -1..1 and the outer 0.5 maps it to 0..1 with no second clamp.
		// That is the property the existing bounds sweep in
		// NightWithGrandpa.Menu.Widget.RowAppearanceFollowsItsState relies on, and
		// changing the waveform must not change the contract.
		const float A = FMath::Sin(2.0f * PI * (Time / BreathPeriod + Phase));
		const float B = FMath::Sin(2.0f * PI * (
			Time / (BreathPeriod * Golden) + Phase * Golden));
		const float C = FMath::Sin(2.0f * PI * (
			Time / (BreathPeriod * Golden * Golden) + Phase * Golden * Golden));
		return 0.5f + 0.5f * (0.50f * A + 0.30f * B + 0.20f * C);
	}

	float BreathGain(const FGNMenuButtonAnim& Anim)
	{
		if (Anim.bReducedMotion)
		{
			return 0.0f;
		}
		// The breath YIELDS. This is the change that matters most, and it is not
		// a waveform argument: a sine has no state, so it cannot know the player
		// is there, so it keeps breathing under a held hover, and two motions on
		// one 55px element read as noise rather than as a row that notices you.
		float Gain = 1.0f - FMath::Clamp(Anim.Hover, 0.0f, 1.0f);
		Gain *= 1.0f - FMath::Clamp(Anim.Press, 0.0f, 1.0f);
		// A REFUSED row keeps breathing. It is idle, not interacted with - it is
		// the one row the player is looking at while deciding not to, so it is
		// the one row whose lamp should still be alive.
		Gain *= Anim.bEnabled ? (1.0f - FMath::Clamp(Anim.Focus, 0.0f, 1.0f)) : 1.0f;
		Gain *= 1.0f - RefusalAmount(Anim);
		// ...and it stays out of the way of the entrance for the same reason.
		Gain *= FMath::Clamp(Anim.Entrance, 0.0f, 1.0f);
		return FMath::Clamp(Gain, 0.0f, 1.0f);
	}

	// =========================================================================
	// ENTRANCE ORDER
	// =========================================================================

	float EntranceDelayFor(int32 Index, int32 Count)
	{
		// IN INDEX ORDER, and evenly spread over a capped window. Index order
		// because a page that assembles top-to-bottom is what a reader expects,
		// and the golden ratio is used for the IDLE PHASE instead (SetAnimPhase),
		// where lockstep is the problem. Spreading by a count would make the
		// window depend on how many rows a page happens to have, which is why the
		// window is capped: nineteen settings rows at 55 ms each would open the
		// menu with a one-second wait, which is lag rather than choreography.
		if (Count <= 1)
		{
			return 0.0f;
		}
		const int32 Last = Count - 1;
		const float T = static_cast<float>(FMath::Clamp(Index, 0, Last))
			/ static_cast<float>(Last);
		const float Window = FMath::Min(static_cast<float>(Last) * StaggerStep,
			MaxEntranceWindow);
		return T * Window;
	}

	// =========================================================================
	// STATE
	// =========================================================================

	EGNMenuRowVisualState ResolveState(const FGNMenuButtonAnim& Anim)
	{
		// The priority order IS the decision, which is why it lives in one
		// function: before this existed, "hovered and refused" and "pressed and
		// focused" were settled by whichever branch happened to be written last.
		//
		//   Refused > everything. A refused row that still looks live is worse
		//     than a refused row that looks dead.
		//   Press   > Focus > Hover. Focus outranks hover because the pad is the
		//     deliberate input: a player who has navigated to a row and then
		//     brushed the pointer across it has not un-decided anything.
		if (!Anim.bEnabled)
		{
			return EGNMenuRowVisualState::Refused;
		}
		if (Anim.bPressInput)
		{
			return EGNMenuRowVisualState::Press;
		}
		if (Anim.bFocusInput)
		{
			return EGNMenuRowVisualState::Focus;
		}
		if (Anim.bHoverInput)
		{
			return EGNMenuRowVisualState::Hover;
		}
		return EGNMenuRowVisualState::Rest;
	}

	// =========================================================================
	// APPEARANCE
	// =========================================================================

	FGNMenuButtonAnim::FAppearance Evaluate(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim)
	{
		// ⛔ ResolveState is asked for the DISABLED decision only. It is
		// deliberately NOT used to drive the colours: it is a discrete answer and
		// the row has to be painted from the CONTINUOUS channels, or every spring
		// in this file would be pointless. The two answers are for two questions -
		// "what is true" for logic and tests, "what is happening right now" for
		// paint - and collapsing them is the mistake this split exists to prevent.
		const EGNMenuRowVisualState State = ResolveState(Anim);
		const bool bDestructive = (Anim.Band == EGNMenuButtonBand::Destructive);

		// The breath is centred so it swings the accent both brighter and dimmer
		// than its resting value rather than always adding. A one-sided pulse
		// reads as something being switched on; a centred one reads as breathing.
		const float Breath = (ShimmerValue(Anim.Time, Anim.Phase) - 0.5f)
			* BreathDepth * BreathGain(Anim);

		// One entrance factor for the whole row, with a floor so nothing starts
		// from nothing. It gates the BAR and the WASH and NOT the text - see
		// EntranceFloor for why that is not negotiable.
		const float EntranceGate = FMath::Lerp(EntranceFloor, 1.0f,
			FMath::Clamp(Anim.Entrance, 0.0f, 1.0f));

		FGNMenuButtonAnim::FAppearance Out;

		// --- Slab. REFERENCE ONLY. The slab is painted from a static FButtonStyle
		//     built at GNMenuWidget.cpp:276-293, so no channel animates it and
		//     UGNMenuRowWidget::ApplyAppearance never reads this field. It is kept
		//     because it is the compositing base every contrast number in this
		//     file is measured against, and because removing it would break
		//     NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG.
		const float Lift = Anim.Hover * 0.55f + Anim.Focus * 0.30f;
		Out.Slab = FMath::Lerp(Palette.Slab, Palette.SlabHovered,
			FMath::Clamp(Lift + Breath * 0.12f, 0.0f, 1.0f));

		// --- Accent bar.
		const float AccentAmount = FMath::Max3(Anim.Focus, Anim.Hover, Anim.Press);
		const float AccentAlpha = AccentRestAlpha
			+ (AccentHoverAlpha - AccentRestAlpha) * AccentAmount
			+ Breath;
		// The band decides the hue BEFORE focus is mixed in, so focus still shifts
		// a destructive row's bar rather than dragging it back to the primary red.
		Out.Accent = bDestructive ? Palette.AccentDestructive : Palette.Accent;
		Out.Accent = FMath::Lerp(Out.Accent, Palette.AccentFocus,
			FMath::Clamp(Anim.Focus * FocusHueBlend, 0.0f, 1.0f));
		Out.Accent.A = FMath::Clamp(AccentAlpha, 0.0f, 1.0f) * EntranceGate;

		// --- Hover wash. THE HUE IS THE FIX. This used to be Palette.Accent, a
		//     dried-blood red, at 0.34, over a full row, and it composited to
		//     sRGB #926366. It is now a near-neutral veil, and the only saturated
		//     pixels on a hovered row are the three of the bar.
		Out.Wash = bDestructive ? Palette.WashDestructive : Palette.WashBase;
		Out.Wash.A = FMath::Clamp(
			Anim.Hover * WashStrength + Anim.Focus * WashStrength * FocusWashFraction,
			0.0f, 1.0f) * EntranceGate;
		// The resting tell. Without it a resting destructive row composites to
		// exactly the same slab as a resting primary one (#3E4046 both) and the
		// only difference is a 3px bar - see DestructiveRestWashAlpha for the
		// measurement that showed it.
		if (bDestructive)
		{
			Out.Wash.A = FMath::Max(Out.Wash.A, DestructiveRestWashAlpha * EntranceGate);
		}

		// --- Text. ALPHA PINNED. An entrance that fades text in is an
		//     invisible-menu soft-lock waiting for any tick that does not arrive,
		//     and nothing in this file is allowed to create that path.
		// Named LabelGain, not LabelLift: the palette's constant is already called
		// LabelLift, and a local that shadows a constant in the same namespace is
		// a self-referential read that a reader cannot see past the name.
		const float LabelGain = 1.0f + (Anim.Hover * 0.7f + Anim.Focus * 0.5f) * LabelLift;
		Out.Label = Palette.Label * LabelGain;
		Out.Label.A = 1.0f;

		// The value is data, not a control, so it does not brighten as hard -
		// otherwise the eye is pulled to the numbers instead of the names, and
		// the player forgets which row they are on.
		Out.Value = Palette.Value * (1.0f + (Anim.Hover * 0.4f + Anim.Focus * 0.3f) * LabelLift);
		Out.Value.A = 1.0f;

		// --- Refused, applied over everything, so no combination of
		//     hover/press/focus can leave a refused row looking live.
		if (State == EGNMenuRowVisualState::Refused)
		{
			Out.Slab = Palette.SlabDisabled;
			Out.Label = Palette.LabelDisabled;
			Out.Value = Palette.ValueDisabled;
			Out.Accent.A *= 0.35f;
			Out.Wash.A = 0.0f;
		}

		// --- The refusal flash, LAST. Applied after the refused block on purpose:
		//     a refused row is the ONE row whose flash matters, and dimming the bar
		//     for being refused would cancel the only acknowledgement it has.
		const float Refusal = RefusalAmount(Anim);
		if (Refusal > 0.0f)
		{
			Out.Accent.A = FMath::Clamp(Out.Accent.A + Refusal * RefusalFlashAlpha,
				0.0f, 1.0f);
		}

		Out.Entrance = FMath::Clamp(Anim.Entrance, 0.0f, 1.0f);
		Out.ShakeOffsetPx = RefusalShakePx(Anim.RefusalAge,
			Anim.bReducedMotion ? 0.0f : RefusalShakeAmplitudePx);

		return Out;
	}

	FGNMenuButtonAnim::FAppearance EvaluateSettled(const FGNMenuButtonPalette& Palette,
		EGNMenuRowVisualState State, EGNMenuButtonBand Band)
	{
		// A settled state is a thing a TEST should be able to look at without
		// advancing time to reach it. Driving the springs to a stop and reading
		// the result makes a failure say "a hovered row composites to 4.63:1"
		// instead of "0.99812 is not 1.0", which is the difference between a
		// report and a nuisance.
		FGNMenuButtonAnim Anim;
		// Reduced motion here does one useful thing and no harmful one: it silences
		// the idle breath, and a SNAPSHOT of a state is by definition not
		// breathing. It also zeroes the shake, which is correct - there is no
		// refusal in progress in a settled snapshot.
		Anim.bReducedMotion = true;
		Anim.Entrance = 1.0f;
		Anim.Band = Band;
		Anim.bEnabled = (State != EGNMenuRowVisualState::Refused);
		// One state, one input set. A Press carries no hover: Slate is already
		// painting its Pressed brush, and stacking a wash on top of the darker
		// slab would muddy both reads instead of adding one.
		Anim.bPressInput = (State == EGNMenuRowVisualState::Press);
		Anim.bFocusInput = (State == EGNMenuRowVisualState::Focus);
		Anim.bHoverInput = (State == EGNMenuRowVisualState::Hover);
		Anim.Press = Anim.bPressInput ? 1.0f : 0.0f;
		Anim.Focus = Anim.bFocusInput ? 1.0f : 0.0f;
		Anim.Hover = Anim.bHoverInput ? 1.0f : 0.0f;
		return Evaluate(Palette, Anim);
	}

	// =========================================================================
	// CONTRAST
	// =========================================================================

	float ContrastRatio(const FLinearColor& A, const FLinearColor& B)
	{
		auto Luminance = [](const FLinearColor& C) -> float
		{
			return 0.2126f * C.R + 0.7152f * C.G + 0.0722f * C.B;
		};
		const float La = Luminance(A);
		const float Lb = Luminance(B);
		const float Hi = FMath::Max(La, Lb);
		const float Lo = FMath::Min(La, Lb);
		return (Hi + 0.05f) / (Lo + 0.05f);
	}

	FLinearColor ComposeOver(const FLinearColor& Base, const FLinearColor& Over,
		float Alpha)
	{
		// Straight source-over in LINEAR light, which is what a UBorder's
		// SetBrushColor does to the slab under it. Not Lerp: Lerp would also
		// interpolate alpha toward 1 and quietly destroy the wash's own alpha,
		// which is the one number a caller most likely wants back.
		const float A = FMath::Clamp(Alpha, 0.0f, 1.0f);
		const float Inv = 1.0f - A;
		return FLinearColor(
			Over.R * A + Base.R * Inv,
			Over.G * A + Base.G * Inv,
			Over.B * A + Base.B * Inv,
			1.0f);
	}

	namespace Private
	{
		/** The slab SLATE will paint under this row, which is chosen by Slate's own
		 *  hit state - the raw inputs - and not by the smoothed channels. Using
		 *  Anim.Hover here instead would report the composited contrast of a frame
		 *  that does not exist, because Slate has already switched brushes by the
		 *  time the spring has moved at all. */
		FLinearColor PaintedSlab(const FGNMenuButtonPalette& Palette,
			const FGNMenuButtonAnim& Anim)
		{
			switch (ResolveState(Anim))
			{
			case EGNMenuRowVisualState::Refused:
				return Palette.SlabDisabled;
			case EGNMenuRowVisualState::Press:
				return Palette.SlabPressed;
			case EGNMenuRowVisualState::Hover:
				return Palette.SlabHovered;
			case EGNMenuRowVisualState::Focus:
			case EGNMenuRowVisualState::Rest:
			default:
				return Palette.Slab;
			}
		}
	}

	float LabelContrastOnScreen(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim)
	{
		const FGNMenuButtonAnim::FAppearance Look = Evaluate(Palette, Anim);
		const FLinearColor Base = Private::PaintedSlab(Palette, Anim);
		const FLinearColor Behind = ComposeOver(Base, Look.Wash, Look.Wash.A);
		return ContrastRatio(Look.Label, Behind);
	}

	float ValueContrastOnScreen(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim)
	{
		const FGNMenuButtonAnim::FAppearance Look = Evaluate(Palette, Anim);
		const FLinearColor Base = Private::PaintedSlab(Palette, Anim);
		const FLinearColor Behind = ComposeOver(Base, Look.Wash, Look.Wash.A);
		return ContrastRatio(Look.Value, Behind);
	}
}
