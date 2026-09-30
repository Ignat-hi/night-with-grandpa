// Night with Grandpa - the menu rows' curve. See GNMenuButtonAnim.h for why
// this is a pure function rather than a UWidgetAnimation, and for the three
// numbers (contrast, brush type, engine default colour) that motivated it.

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

	namespace Private
	{
		/** Move `Value` toward `Target` at a rate chosen by DIRECTION, so attack
		 *  and release are different curves from one expression. */
		float Approach(float Value, float Target, float InRate, float OutRate, float Dt)
		{
			const float Rate = (Target > Value) ? InRate : OutRate;
			return Value + (Target - Value) * SmoothAlpha(Dt, Rate);
		}
	}

	void Step(FGNMenuButtonAnim& Anim, float Dt)
	{
		// Time advances even on a zero step, so a caller that drives this from a
		// paused frame still gets a monotone clock rather than a stuck one.
		Anim.Time += FMath::Max(0.0f, Dt);

		const float HoverTarget	= Anim.bHoverInput	? 1.0f : 0.0f;
		const float PressTarget	= Anim.bPressInput	? 1.0f : 0.0f;
		const float FocusTarget	= Anim.bFocusInput	? 1.0f : 0.0f;

		// A disabled row is not a row the pointer left: it must fall to rest on
		// its own, so the disabled state forces every target to zero rather than
		// being applied on top afterwards.
		if (!Anim.bEnabled)
		{
			Anim.Hover = Private::Approach(Anim.Hover, 0.0f, HoverInRate, HoverOutRate, Dt);
			Anim.Press = Private::Approach(Anim.Press, 0.0f, PressInRate, PressOutRate, Dt);
			Anim.Focus = Private::Approach(Anim.Focus, 0.0f, FocusInRate, FocusOutRate, Dt);
			return;
		}

		Anim.Hover = Private::Approach(Anim.Hover, HoverTarget, HoverInRate, HoverOutRate, Dt);
		Anim.Press = Private::Approach(Anim.Press, PressTarget, PressInRate, PressOutRate, Dt);
		Anim.Focus = Private::Approach(Anim.Focus, FocusTarget, FocusInRate, FocusOutRate, Dt);
	}

	float ShimmerValue(float Time, float Phase)
	{
		// 0.5 + 0.5*sin puts a sine in 0..1 without a second clamp. The 2*PI is
		// written out rather than taken from UE_TWO_PI so that the period below is
		// the single number the cycle is derived from: change ShimmerPeriod and the
		// whole thing stays one full turn per period.
		return 0.5f + 0.5f * FMath::Sin(2.0f * PI * (Time / ShimmerPeriod + Phase));
	}

	FGNMenuButtonAnim::FAppearance Evaluate(const FGNMenuButtonPalette& Palette,
		const FGNMenuButtonAnim& Anim)
	{
		const float Shimmer = ShimmerValue(Anim.Time, Anim.Phase);

		// The breath is centred so it swings the accent both brighter and dimmer
		// than its resting value, rather than always adding. A one-sided pulse
		// reads as something being switched on; a centred one reads as breathing.
		const float Breath = (Shimmer - 0.5f) * ShimmerDepth;

		FGNMenuButtonAnim::FAppearance Out;

		const float Lift = Anim.Hover * 0.55f + Anim.Focus * 0.30f;
		Out.Slab = FMath::Lerp(Palette.Slab, Palette.SlabHovered,
			FMath::Clamp(Lift + Breath * 0.12f, 0.0f, 1.0f));

		// Focus wins over hover on the accent: if both are true, the player is
		// aiming at the row they are going to press, and that is the one that
		// should be loud.
		const float AccentAmount = FMath::Max3(Anim.Focus, Anim.Hover, Anim.Press);
		const float AccentAlpha = AccentRestAlpha
			+ (AccentHoverAlpha - AccentRestAlpha) * AccentAmount
			+ Breath;
		Out.Accent = Palette.Accent;
		Out.Accent.A = FMath::Clamp(AccentAlpha, 0.0f, 1.0f);
		// A focused row shifts toward the focus hue, so the two states are
		// distinguishable by COLOUR and not only by brightness - which matters
		// for a player who cannot separate the two by intensity.
		Out.Accent = FMath::Lerp(Out.Accent, Palette.AccentFocus, Anim.Focus * 0.85f);

		Out.Wash = Palette.Accent;
		Out.Wash.A = FMath::Clamp(Anim.Hover * WashStrength + Anim.Focus * WashStrength * 0.55f, 0.0f, 1.0f);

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

		if (!Anim.bEnabled)
		{
			// Disabled is applied LAST, over everything, so no combination of
			// hover/press/focus can leave a refused row looking live.
			Out.Slab = Palette.SlabDisabled;
			Out.Label = Palette.LabelDisabled;
			Out.Value = Palette.ValueDisabled;
			Out.Accent.A *= 0.35f;
			Out.Wash.A = 0.0f;
		}

		return Out;
	}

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
}
