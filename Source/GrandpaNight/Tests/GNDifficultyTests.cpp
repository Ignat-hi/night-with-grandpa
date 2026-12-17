// Night with Grandpa — the difficulty preset table and the phase curve, pinned.
//
// ===========================================================================
// WHAT THIS FILE ASSERTS, AND THE TWO KINDS OF PIN
// ===========================================================================
//
// The authority for the values is `Research/AI_TUNING.md` §B (per-difficulty
// presets), §B.5 (timers), §D.2 (per-phase multipliers) and
// `Research/DIFFICULTY_MODEL.md` §4 / :221 (the rain column). The authority for
// the CONTRACT is `GNDifficultyProfile.h`: Normal reproduces the shipped night
// exactly, and the phase table's Park row is the identity.
//
// This file pins the contract in TWO strengths, and the difference is stated
// rather than hidden:
//
//   * HALF A — CDO-BOUND (16 of the 22 preset fields). The expected value is
//     read off the live `GetDefault<AGNThreat>()` / `GetDefault<
//     AGrandpaNightGameMode>()`, so editing a product default without editing
//     the preset row turns `NormalIsTheShippedNight` RED. That is the binding,
//     and the sabotage recipe in `_staging/roadmap/w17_diff_receipt.md` proves
//     it by touching the PRODUCT file, not this lane's files.
//
//   * HALF B — the six state-machine timers (AI_TUNING.md §A.3 H2-H7). These
//     were literals inside AGNThreat::TransitionCheck and could not be read from
//     a CDO, so this half used to be a restated-literal documentation pin. The
//     consumption lane PROMOTED them to UPROPERTYs (§F.1 item 10) as part of
//     wiring the preset table, so they are CDO-bound now like Half A — and the
//     old restated literals became assertions that the promotion kept the
//     shipped values, which is `NormalWritesTheShippedValues` below.
//
// THE SABOTAGE RULE (AGENTS.md §3 trap 5, known-false-claims.md §42). Each test
// names, in a `SABOTAGE:` comment, the one-line revert that must turn it red.
// A test that cannot fail on the broken code is not a test; the receipt carries
// the exact recipes for the build lane to execute later.
//
// NO VACUOUS ASSERTIONS. The reflection sweep proves its own instrument by
// counting the fields it saw (22 preset floats x 4 rows, 5 phase floats x 4
// rows). A broken iterator would otherwise make "every field is authored" pass
// by looking at nothing — the project has shipped that class of green before.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GNDifficultyProfile.h"
#include "GNGameUserSettings.h"
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"

#include "HAL/FileManager.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UnrealType.h"

namespace GNDifficultyTestPrivate
{
	// Exactly one filter (ProductFilter) and both application contexts.
	// No NonNullRHI: nothing here touches a render target, so the file must
	// stay runnable under -nullrhi.
	static constexpr EAutomationTestFlags TestFlags =
		EAutomationTestFlags::EditorContext
		| EAutomationTestFlags::CommandletContext
		| EAutomationTestFlags::ProductFilter;

	static const EGNDifficulty AllDifficulties[] = {
		EGNDifficulty::Easy,
		EGNDifficulty::Normal,
		EGNDifficulty::Horror,
		EGNDifficulty::Nightmare
	};

	static const EGNSceneId AllScenes[] = {
		EGNSceneId::ParkNight,
		EGNSceneId::FactoryNight,
		EGNSceneId::TowerNight,
		EGNSceneId::HomeDawn
	};

	/** Strict ascending chain helper: a < b < c < d. */
	static bool Ascending(float A, float B, float C, float D)
	{
		return A < B && B < C && C < D;
	}

	/** Strict descending chain helper: a > b > c > d. */
	static bool Descending(float A, float B, float C, float D)
	{
		return A > B && B > C && C > D;
	}
}

/**
 * Every numeric field of every row is authored.
 *
 * The sweep is by REFLECTION, so a field added to either struct later without a
 * value fails here without anyone updating this test. The count assertion makes
 * the instrument non-vacuous and forces a deliberate update when the table
 * genuinely grows.
 *
 * SABOTAGE: in GNDifficultyProfile.cpp MakeNormal(), set
 * `P.ChargeTimeoutSeconds = 0.0f;` — expect this test red with
 * "Normal.ChargeTimeoutSeconds is authored (> 0)".
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyFieldsAreAuthored,
	"GrandpaNight.Difficulty.PresetFieldsAreAuthored", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyFieldsAreAuthored::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;

	int32 PresetFloatsSeen = 0;
	for (const EGNDifficulty Difficulty : AllDifficulties)
	{
		const FGNDifficultyPreset& Preset = UGNDifficultyProfile::GetPresetRef(Difficulty);
		const FString RowName = UGNDifficultyProfile::GetPresetId(Difficulty).ToString();

		for (TFieldIterator<FProperty> It(FGNDifficultyPreset::StaticStruct()); It; ++It)
		{
			const FFloatProperty* FloatProp = CastField<FFloatProperty>(*It);
			if (!FloatProp)
			{
				continue;
			}

			++PresetFloatsSeen;
			const float Value = FloatProp->GetPropertyValue_InContainer(&Preset);
			TestTrue(
				FString::Printf(TEXT("%s.%s is authored (> 0)"),
					*RowName, *It->GetName()),
				Value > 0.0f);
		}
	}

	// 22 float fields x 4 difficulty rows. A change here must be deliberate.
	TestEqual(TEXT("the preset sweep saw all 22 float fields in all 4 rows"),
		PresetFloatsSeen, 22 * 4);

	int32 PhaseFloatsSeen = 0;
	for (const EGNSceneId Scene : AllScenes)
	{
		const FGNDifficultyPhaseEscalation& Phase =
			UGNDifficultyProfile::GetPhaseEscalationRef(Scene);

		for (TFieldIterator<FProperty> It(FGNDifficultyPhaseEscalation::StaticStruct()); It; ++It)
		{
			const FFloatProperty* FloatProp = CastField<FFloatProperty>(*It);
			if (!FloatProp)
			{
				continue;
			}

			++PhaseFloatsSeen;
			const float Value = FloatProp->GetPropertyValue_InContainer(&Phase);
			TestTrue(
				FString::Printf(TEXT("phase %d.%s is authored (> 0)"),
					static_cast<int32>(Scene), *It->GetName()),
				Value > 0.0f);
		}
	}

	// 5 float scale fields x 4 phase rows. StartState is an enum and is
	// excluded here on purpose (Wander is 0 in EGNThreatState); its legality is
	// asserted in PhaseEscalationMatchesTheModel instead.
	TestEqual(TEXT("the phase sweep saw all 5 float scale fields in all 4 rows"),
		PhaseFloatsSeen, 5 * 4);

	return true;
}

/**
 * Normal IS the shipped night.
 *
 * Both halves read the live CDOs, which is the real binding: a product-default
 * edit with no matching preset edit turns this red. Half B did not use to be
 * CDO-bound — the six timers were literals until the consumption lane promoted
 * them (see the file header).
 *
 * SABOTAGE (Half A, product side — no file this lane owns):
 *   GNThreat.h `float AttackDistance = 220.0f;` -> `260.0f;`
 *   expect red: "Normal.AttackDistanceCm == AGNThreat::AttackDistance".
 * SABOTAGE (Half A, table side):
 *   GNDifficultyProfile.cpp MakeNormal(): P.AttackDistanceCm = 220 -> 260
 *   — same red, proving the table cannot drift either.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyNormalIsTheShippedNight,
	"GrandpaNight.Difficulty.NormalIsTheShippedNight", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyNormalIsTheShippedNight::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;

	const FGNDifficultyPreset& Normal =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Normal);

	// ------------------------------------------------------------------
	// Half A — CDO-bound (16 fields).
	// ------------------------------------------------------------------
	const AGNThreat* Threat = GetDefault<AGNThreat>();
	const AGrandpaNightGameMode* Mode = GetDefault<AGrandpaNightGameMode>();
	if (!TestTrue(TEXT("AGNThreat CDO is available"), Threat != nullptr)
		|| !TestTrue(TEXT("AGrandpaNightGameMode CDO is available"), Mode != nullptr))
	{
		return false;
	}

	// Named by MEMBER, not by line: the consumption lane moved every tuning
	// property down a block when it inserted the six promoted timers, and a
	// line-number suffix in an assertion message is exactly the stale pointer
	// this project keeps finding (AGENTS.md §2.4). A member name cannot rot.
	TestEqual(TEXT("Normal.StalkHearingThreshold == AGNThreat::StalkHearingThreshold"),
		Normal.StalkHearingThreshold, Threat->StalkHearingThreshold);
	TestEqual(TEXT("Normal.ChargeHearingThreshold == AGNThreat::ChargeHearingThreshold"),
		Normal.ChargeHearingThreshold, Threat->ChargeHearingThreshold);
	TestEqual(TEXT("Normal.HearingRangeCm == AGNThreat::HearingRange"),
		Normal.HearingRangeCm, Threat->HearingRange);
	TestEqual(TEXT("Normal.WanderSpeedCmPerSec == AGNThreat::WanderSpeed"),
		Normal.WanderSpeedCmPerSec, Threat->WanderSpeed);
	TestEqual(TEXT("Normal.StalkSpeedCmPerSec == AGNThreat::StalkSpeed"),
		Normal.StalkSpeedCmPerSec, Threat->StalkSpeed);
	TestEqual(TEXT("Normal.ChargeSpeedCmPerSec == AGNThreat::ChargeSpeed"),
		Normal.ChargeSpeedCmPerSec, Threat->ChargeSpeed);
	TestEqual(TEXT("Normal.AttackDistanceCm == AGNThreat::AttackDistance"),
		Normal.AttackDistanceCm, Threat->AttackDistance);
	TestEqual(TEXT("Normal.StalkAcceptanceRadiusCm == AGNThreat::StalkAcceptanceRadius"),
		Normal.StalkAcceptanceRadiusCm, Threat->StalkAcceptanceRadius);
	TestEqual(TEXT("Normal.WanderRadiusCm == AGNThreat::WanderRadius"),
		Normal.WanderRadiusCm, Threat->WanderRadius);
	TestEqual(TEXT("Normal.RetreatDistanceCm == AGNThreat::RetreatDistance"),
		Normal.RetreatDistanceCm, Threat->RetreatDistance);
	TestEqual(TEXT("Normal.FlashlightLethalRangeCm == AGNThreat::FlashlightLethalRange"),
		Normal.FlashlightLethalRangeCm, Threat->FlashlightLethalRange);
	TestEqual(TEXT("Normal.FlashlightVerticalLethalRangeCm == AGNThreat::FlashlightVerticalLethalRange"),
		Normal.FlashlightVerticalLethalRangeCm, Threat->FlashlightVerticalLethalRange);
	TestEqual(TEXT("Normal.FlashlightBeamDotThreshold == AGNThreat::FlashlightBeamDotThreshold"),
		Normal.FlashlightBeamDotThreshold, Threat->FlashlightBeamDotThreshold);
	TestEqual(TEXT("Normal.FlashlightScareTimeSeconds == AGNThreat::FlashlightScareTime"),
		Normal.FlashlightScareTimeSeconds, Threat->FlashlightScareTime);
	TestEqual(TEXT("Normal.RetreatDurationSeconds == AGNThreat::RetreatDuration"),
		Normal.RetreatDurationSeconds, Threat->RetreatDuration);
	TestEqual(TEXT("Normal.RainMaskingFactor == GrandpaNightGameMode.h:234"),
		Normal.RainMaskingFactor, Mode->RainMaskingFactor);

	// ------------------------------------------------------------------
	// Half B — the six state-machine timers, NOW CDO-BOUND.
	//
	// AI_TUNING §F.1 item 10 asked for these six to be promoted from literals
	// inside AGNThreat::TransitionCheck to UPROPERTYs, and the consumption lane
	// did it: they are `HearingMaxAge` / `WanderForgetTime` / `StalkGiveUpTime` /
	// `StalkCommitDelay` / `NoiseSilenceWindow` / `ChargeTimeout` on AGNThreat
	// (GNThreat.h). So this half is no longer a documentation pin — it reads
	// the CDO like Half A, and editing a product default turns it red.
	// ------------------------------------------------------------------
	TestEqual(TEXT("Normal.HearingMaxAgeSeconds == AGNThreat::HearingMaxAge"),
		Normal.HearingMaxAgeSeconds, Threat->HearingMaxAge);
	TestEqual(TEXT("Normal.WanderForgetTimeSeconds == AGNThreat::WanderForgetTime"),
		Normal.WanderForgetTimeSeconds, Threat->WanderForgetTime);
	TestEqual(TEXT("Normal.StalkGiveUpTimeSeconds == AGNThreat::StalkGiveUpTime"),
		Normal.StalkGiveUpTimeSeconds, Threat->StalkGiveUpTime);
	TestEqual(TEXT("Normal.StalkCommitDelaySeconds == AGNThreat::StalkCommitDelay"),
		Normal.StalkCommitDelaySeconds, Threat->StalkCommitDelay);
	TestEqual(TEXT("Normal.NoiseSilenceWindowSeconds == AGNThreat::NoiseSilenceWindow"),
		Normal.NoiseSilenceWindowSeconds, Threat->NoiseSilenceWindow);
	TestEqual(TEXT("Normal.ChargeTimeoutSeconds == AGNThreat::ChargeTimeout"),
		Normal.ChargeTimeoutSeconds, Threat->ChargeTimeout);

	return true;
}

/**
 * The per-difficulty ordering the model doc actually states.
 *
 * Only the families the doc makes monotonic are asserted. The two hearing
 * THRESHOLDS are deliberately NOT asserted to be monotonic: AI_TUNING.md §B.1's
 * own columns are 0.22 / 0.30 / 0.26 / 0.22 (Easy and Nightmare meet at the
 * bottom, Normal is the highest), and "fixing" that would be redesigning the
 * curve rather than testing it.
 *
 * SABOTAGE: in GNDifficultyProfile.cpp MakeEasy(), set
 * `P.HearingRangeCm = 5000.0f;` — expect red on the hearing-range chain
 * ("HearingRangeCm rises with difficulty").
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyPresetOrdering,
	"GrandpaNight.Difficulty.PresetOrdering", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyPresetOrdering::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;

	const FGNDifficultyPreset& Easy =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Easy);
	const FGNDifficultyPreset& Normal =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Normal);
	const FGNDifficultyPreset& Horror =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Horror);
	const FGNDifficultyPreset& Nightmare =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Nightmare);

	// --- Families that rise with difficulty ---------------------------
	TestTrue(TEXT("HearingRangeCm rises with difficulty"),
		Ascending(Easy.HearingRangeCm, Normal.HearingRangeCm,
			Horror.HearingRangeCm, Nightmare.HearingRangeCm));
	TestTrue(TEXT("WanderSpeedCmPerSec rises with difficulty"),
		Ascending(Easy.WanderSpeedCmPerSec, Normal.WanderSpeedCmPerSec,
			Horror.WanderSpeedCmPerSec, Nightmare.WanderSpeedCmPerSec));
	TestTrue(TEXT("StalkSpeedCmPerSec rises with difficulty"),
		Ascending(Easy.StalkSpeedCmPerSec, Normal.StalkSpeedCmPerSec,
			Horror.StalkSpeedCmPerSec, Nightmare.StalkSpeedCmPerSec));
	TestTrue(TEXT("ChargeSpeedCmPerSec rises with difficulty"),
		Ascending(Easy.ChargeSpeedCmPerSec, Normal.ChargeSpeedCmPerSec,
			Horror.ChargeSpeedCmPerSec, Nightmare.ChargeSpeedCmPerSec));
	TestTrue(TEXT("RetreatDistanceCm rises with difficulty"),
		Ascending(Easy.RetreatDistanceCm, Normal.RetreatDistanceCm,
			Horror.RetreatDistanceCm, Nightmare.RetreatDistanceCm));
	TestTrue(TEXT("FlashlightBeamDotThreshold rises (narrower cone = harder)"),
		Ascending(Easy.FlashlightBeamDotThreshold, Normal.FlashlightBeamDotThreshold,
			Horror.FlashlightBeamDotThreshold, Nightmare.FlashlightBeamDotThreshold));
	TestTrue(TEXT("RainMaskingFactor rises (less masking = harder)"),
		Ascending(Easy.RainMaskingFactor, Normal.RainMaskingFactor,
			Horror.RainMaskingFactor, Nightmare.RainMaskingFactor));

	// --- Families that fall with difficulty ---------------------------
	TestTrue(TEXT("AttackDistanceCm tightens with difficulty"),
		Descending(Easy.AttackDistanceCm, Normal.AttackDistanceCm,
			Horror.AttackDistanceCm, Nightmare.AttackDistanceCm));
	TestTrue(TEXT("StalkAcceptanceRadiusCm tightens with difficulty"),
		Descending(Easy.StalkAcceptanceRadiusCm, Normal.StalkAcceptanceRadiusCm,
			Horror.StalkAcceptanceRadiusCm, Nightmare.StalkAcceptanceRadiusCm));
	TestTrue(TEXT("WanderRadiusCm falls with difficulty"),
		Descending(Easy.WanderRadiusCm, Normal.WanderRadiusCm,
			Horror.WanderRadiusCm, Nightmare.WanderRadiusCm));
	TestTrue(TEXT("FlashlightScareTimeSeconds falls with difficulty"),
		Descending(Easy.FlashlightScareTimeSeconds, Normal.FlashlightScareTimeSeconds,
			Horror.FlashlightScareTimeSeconds, Nightmare.FlashlightScareTimeSeconds));
	TestTrue(TEXT("RetreatDurationSeconds falls with difficulty"),
		Descending(Easy.RetreatDurationSeconds, Normal.RetreatDurationSeconds,
			Horror.RetreatDurationSeconds, Nightmare.RetreatDurationSeconds));
	TestTrue(TEXT("WanderForgetTimeSeconds falls with difficulty"),
		Descending(Easy.WanderForgetTimeSeconds, Normal.WanderForgetTimeSeconds,
			Horror.WanderForgetTimeSeconds, Nightmare.WanderForgetTimeSeconds));
	TestTrue(TEXT("StalkGiveUpTimeSeconds falls with difficulty"),
		Descending(Easy.StalkGiveUpTimeSeconds, Normal.StalkGiveUpTimeSeconds,
			Horror.StalkGiveUpTimeSeconds, Nightmare.StalkGiveUpTimeSeconds));
	TestTrue(TEXT("StalkCommitDelaySeconds falls with difficulty"),
		Descending(Easy.StalkCommitDelaySeconds, Normal.StalkCommitDelaySeconds,
			Horror.StalkCommitDelaySeconds, Nightmare.StalkCommitDelaySeconds));
	TestTrue(TEXT("NoiseSilenceWindowSeconds falls with difficulty"),
		Descending(Easy.NoiseSilenceWindowSeconds, Normal.NoiseSilenceWindowSeconds,
			Horror.NoiseSilenceWindowSeconds, Nightmare.NoiseSilenceWindowSeconds));
	TestTrue(TEXT("ChargeTimeoutSeconds falls with difficulty"),
		Descending(Easy.ChargeTimeoutSeconds, Normal.ChargeTimeoutSeconds,
			Horror.ChargeTimeoutSeconds, Nightmare.ChargeTimeoutSeconds));

	// --- Structural invariants every row must satisfy -----------------
	// The gameplay cone must stay wider than the 13.5 deg visual spot or
	// aiming lies to the player (the FlashlightBeamDotThreshold comment in
	// GNThreat.h states the same invariant).
	const float VisualSpotCosine = FMath::Cos(FMath::DegreesToRadians(13.5f));

	for (const EGNDifficulty Difficulty : AllDifficulties)
	{
		const FGNDifficultyPreset& P = UGNDifficultyProfile::GetPresetRef(Difficulty);
		const FString Row = UGNDifficultyProfile::GetPresetId(Difficulty).ToString();

		TestTrue(FString::Printf(TEXT("%s: a charge is faster than a stalk"), *Row),
			P.ChargeSpeedCmPerSec > P.StalkSpeedCmPerSec);
		TestTrue(FString::Printf(TEXT("%s: a stalk is faster than a patrol"), *Row),
			P.StalkSpeedCmPerSec > P.WanderSpeedCmPerSec);
		TestTrue(FString::Printf(TEXT("%s: the kill radius is inside the stalk acceptance radius"), *Row),
			P.AttackDistanceCm < P.StalkAcceptanceRadiusCm);
		TestTrue(FString::Printf(TEXT("%s: the gameplay beam cone is wider than the 13.5 deg visual spot"), *Row),
			P.FlashlightBeamDotThreshold < VisualSpotCosine);
	}

	return true;
}

/**
 * The phase rows match AI_TUNING.md §D.2 and the Park row is the identity.
 *
 * The Park-identity assertions are what make "Normal on Park == the shipped
 * night" true by construction rather than by promise, and the exact Factory /
 * Tower / Home products pin the arithmetic the .cpp writes so a consumer cannot
 * invert it.
 *
 * SABOTAGE: in GNDifficultyProfile.cpp GetPhaseEscalationRef, change the Park
 * row's first argument (SpeedScale) from 1.00f to 1.05f — expect red on
 * "Park speed identity".
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyPhaseEscalationMatchesTheModel,
	"GrandpaNight.Difficulty.PhaseEscalationMatchesTheModel", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyPhaseEscalationMatchesTheModel::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;

	struct FExpectedPhase
	{
		EGNSceneId Scene;
		float SpeedScale;
		float HearingRangeScale;
		float AttackDistanceScale;
		float FlashlightScareTimeScale;
		float WanderRadiusScale;
		EGNThreatState StartState;
		const TCHAR* Label;
	};

	// AI_TUNING.md §D.2, row for row. StartState for Home is from §D.3
	// ("Retreat-looping at the door; effectively a fixed threat").
	const FExpectedPhase Expected[] = {
		{ EGNSceneId::ParkNight,    1.00f, 1.00f, 1.00f, 1.00f, 1.00f,
			EGNThreatState::Wander,  TEXT("Park") },
		{ EGNSceneId::FactoryNight, 1.10f, 0.85f, 1.00f, 0.60f, 0.55f,
			EGNThreatState::Wander,  TEXT("Factory") },
		{ EGNSceneId::TowerNight,   1.00f, 0.70f, 0.55f, 1.00f, 0.40f,
			EGNThreatState::Wander,  TEXT("Tower") },
		{ EGNSceneId::HomeDawn,     0.95f, 0.60f, 0.80f, 1.00f, 0.30f,
			EGNThreatState::Retreat, TEXT("Home") }
	};

	for (const FExpectedPhase& Row : Expected)
	{
		const FGNDifficultyPhaseEscalation& Phase =
			UGNDifficultyProfile::GetPhaseEscalationRef(Row.Scene);

		TestEqual(*FString::Printf(TEXT("%s SpeedScale"), Row.Label),
			Phase.SpeedScale, Row.SpeedScale);
		TestEqual(*FString::Printf(TEXT("%s HearingRangeScale"), Row.Label),
			Phase.HearingRangeScale, Row.HearingRangeScale);
		TestEqual(*FString::Printf(TEXT("%s AttackDistanceScale"), Row.Label),
			Phase.AttackDistanceScale, Row.AttackDistanceScale);
		TestEqual(*FString::Printf(TEXT("%s FlashlightScareTimeScale"), Row.Label),
			Phase.FlashlightScareTimeScale, Row.FlashlightScareTimeScale);
		TestEqual(*FString::Printf(TEXT("%s WanderRadiusScale"), Row.Label),
			Phase.WanderRadiusScale, Row.WanderRadiusScale);

		TestTrue(*FString::Printf(TEXT("%s starts in the authored state"), Row.Label),
			Phase.StartState == Row.StartState);

		// The only two legal start states in the model. Wander is 0 in
		// EGNThreatState, which is why the non-zero sweep skips this field.
		TestTrue(*FString::Printf(TEXT("%s start state is Wander or Retreat"), Row.Label),
			Phase.StartState == EGNThreatState::Wander
			|| Phase.StartState == EGNThreatState::Retreat);
	}

	// --- Park is the identity, through the production scale helpers ----
	// The base values are the shipped CDO's, read from the accepted values above
	// rather than restated with a line number (see the note in
	// NormalIsTheShippedNight about stale pointers).
	const float NormalChargeSpeed = 520.0f;   // AGNThreat::ChargeSpeed
	const float NormalHearing = 4000.0f;      // AGNThreat::HearingRange
	const float NormalAttack = 220.0f;        // AGNThreat::AttackDistance
	const float NormalScare = 1.2f;           // AGNThreat::FlashlightScareTime
	const float NormalWanderRadius = 1800.0f; // AGNThreat::WanderRadius

	TestEqual(TEXT("Park speed identity"),
		UGNDifficultyProfile::ScaleSpeed(EGNSceneId::ParkNight, NormalChargeSpeed),
		NormalChargeSpeed);
	TestEqual(TEXT("Park hearing identity"),
		UGNDifficultyProfile::ScaleHearingRange(EGNSceneId::ParkNight, NormalHearing),
		NormalHearing);
	TestEqual(TEXT("Park attack identity"),
		UGNDifficultyProfile::ScaleAttackDistance(EGNSceneId::ParkNight, NormalAttack),
		NormalAttack);
	TestEqual(TEXT("Park scare-time identity"),
		UGNDifficultyProfile::ScaleFlashlightScareTime(EGNSceneId::ParkNight, NormalScare),
		NormalScare);
	TestEqual(TEXT("Park wander-radius identity"),
		UGNDifficultyProfile::ScaleWanderRadius(EGNSceneId::ParkNight, NormalWanderRadius),
		NormalWanderRadius);

	// --- The products the §D.2 numbers were chosen to produce ----------
	// Factory: hearing x0.85 (3400), speed x1.10 (572), scare x0.60 (0.72 s,
	// the doc's "0.72 s at Normal"), patrol x0.55 (990).
	TestEqual(TEXT("Factory hearing 4000 x 0.85 = 3400"),
		UGNDifficultyProfile::ScaleHearingRange(EGNSceneId::FactoryNight, NormalHearing),
		3400.0f);
	TestEqual(TEXT("Factory speed 520 x 1.10 = 572"),
		UGNDifficultyProfile::ScaleSpeed(EGNSceneId::FactoryNight, NormalChargeSpeed),
		572.0f);
	TestEqual(TEXT("Factory scare 1.2 x 0.60 = 0.72"),
		UGNDifficultyProfile::ScaleFlashlightScareTime(EGNSceneId::FactoryNight, NormalScare),
		0.72f);
	TestEqual(TEXT("Factory wander radius 1800 x 0.55 = 990"),
		UGNDifficultyProfile::ScaleWanderRadius(EGNSceneId::FactoryNight, NormalWanderRadius),
		990.0f);
	TestEqual(TEXT("Factory attack stays 220 x 1.00"),
		UGNDifficultyProfile::ScaleAttackDistance(EGNSceneId::FactoryNight, NormalAttack),
		220.0f);

	// Tower: attack x0.55 = 121 cm — the doc's figure, deliberately below the
	// 420 cm deck pitch so a mis-prompted proximity kill cannot cross a floor.
	TestEqual(TEXT("Tower attack 220 x 0.55 = 121"),
		UGNDifficultyProfile::ScaleAttackDistance(EGNSceneId::TowerNight, NormalAttack),
		121.0f);

	// Home: hearing x0.60 = 2400 cm — the doc's "24 m walk-hearing".
	TestEqual(TEXT("Home hearing 4000 x 0.60 = 2400"),
		UGNDifficultyProfile::ScaleHearingRange(EGNSceneId::HomeDawn, NormalHearing),
		2400.0f);

	return true;
}

/**
 * Identity, fallback and the GDD-pinned constants.
 *
 * The 9 m flashlight kill rule (GDD.md:41) is a rule of the fiction, not a
 * balance parameter: it must be identical at every tier AND equal to the
 * shipped CDO (AI_TUNING.md §B.4). The ids are persistence keys and must be
 * distinct; the default is Normal; an out-of-range enum falls back to Normal
 * rather than to an all-zero row.
 *
 * SABOTAGE: in GNDifficultyProfile.cpp MakeEasy(), set
 * `P.FlashlightLethalRangeCm = 800.0f;` — expect red on
 * "Easy keeps the GDD-pinned 9 m kill radius".
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyIdentityAndGddPins,
	"GrandpaNight.Difficulty.IdentityAndGddPins", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyIdentityAndGddPins::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;

	// --- GDD-pinned: identical at every tier, equal to the CDO ---------
	const AGNThreat* Threat = GetDefault<AGNThreat>();
	if (!TestTrue(TEXT("AGNThreat CDO is available"), Threat != nullptr))
	{
		return false;
	}

	for (const EGNDifficulty Difficulty : AllDifficulties)
	{
		const FGNDifficultyPreset& P = UGNDifficultyProfile::GetPresetRef(Difficulty);
		const FString Row = UGNDifficultyProfile::GetPresetId(Difficulty).ToString();

		TestEqual(*FString::Printf(TEXT("%s keeps the GDD-pinned 9 m kill radius"), *Row),
			P.FlashlightLethalRangeCm, 900.0f);
		TestEqual(*FString::Printf(TEXT("%s keeps the flat-ground vertical bound"), *Row),
			P.FlashlightVerticalLethalRangeCm, 900.0f);
	}

	TestEqual(TEXT("the pin equals the shipped CDO"),
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Normal).FlashlightLethalRangeCm,
		Threat->FlashlightLethalRange);

	// --- Ids: distinct, stable ----------------------------------------
	TestTrue(TEXT("Easy id is Easy"),
		UGNDifficultyProfile::GetPresetId(EGNDifficulty::Easy) == FName(TEXT("Easy")));
	TestTrue(TEXT("Normal id is Normal"),
		UGNDifficultyProfile::GetPresetId(EGNDifficulty::Normal) == FName(TEXT("Normal")));
	TestTrue(TEXT("Horror id is Horror"),
		UGNDifficultyProfile::GetPresetId(EGNDifficulty::Horror) == FName(TEXT("Horror")));
	TestTrue(TEXT("Nightmare id is Nightmare"),
		UGNDifficultyProfile::GetPresetId(EGNDifficulty::Nightmare) == FName(TEXT("Nightmare")));

	// uint32, not int32: UE_ARRAY_COUNT is `size_t` (Templates/UnrealTemplate.h),
	// and a signed loop counter against it is a `-Wsign-compare` finding that this
	// project's lint gate treats as an error.
	for (uint32 A = 0; A < UE_ARRAY_COUNT(AllDifficulties); ++A)
	{
		for (uint32 B = A + 1; B < UE_ARRAY_COUNT(AllDifficulties); ++B)
		{
			TestTrue(FString::Printf(TEXT("ids %u and %u are distinct"), A, B),
				UGNDifficultyProfile::GetPresetId(AllDifficulties[A])
				!= UGNDifficultyProfile::GetPresetId(AllDifficulties[B]));
		}
	}

	// --- Default and fallback -----------------------------------------
	TestTrue(TEXT("the default difficulty is Normal (the shipped night)"),
		UGNDifficultyProfile::GetDefaultDifficulty() == EGNDifficulty::Normal);

	const FGNDifficultyPreset Fallback =
		UGNDifficultyProfile::GetPreset(static_cast<EGNDifficulty>(200));
	const FGNDifficultyPreset& Normal =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Normal);

	TestEqual(TEXT("an out-of-range enum falls back to Normal's hearing range"),
		Fallback.HearingRangeCm, Normal.HearingRangeCm);
	TestEqual(TEXT("an out-of-range enum falls back to Normal's attack distance"),
		Fallback.AttackDistanceCm, Normal.AttackDistanceCm);
	TestEqual(TEXT("an out-of-range enum falls back to Normal's charge timeout"),
		Fallback.ChargeTimeoutSeconds, Normal.ChargeTimeoutSeconds);

	// The by-value Blueprint accessor and the const-ref C++ accessor must
	// agree — two paths to one table, not two tables.
	const FGNDifficultyPreset ByValue =
		UGNDifficultyProfile::GetPreset(EGNDifficulty::Nightmare);
	TestEqual(TEXT("GetPreset(Nightmare) agrees with GetPresetRef"),
		ByValue.ChargeSpeedCmPerSec,
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Nightmare).ChargeSpeedCmPerSec);

	return true;
}

// ===========================================================================
// CONSUMPTION — the second lane. Everything below this banner asserts that the
// table is REACHABLE, which is what §6 of `_staging/roadmap/w17_diff_receipt.md`
// recorded as the gap: "nothing reads UGNDifficultyProfile yet".
//
// Three claims, one per test:
//
//   * NormalWritesTheShippedValues  — the whole wiring is a NO-OP under Normal,
//     at every member it touches. This is the byte-equivalence contract: it
//     compares a fresh instance AFTER ApplyDifficultyValues against the class
//     CDO (the values every instance inherits when nothing resolves), so it
//     fails if either the table or the product defaults drift.
//   * PhaseMultipliersReachTheConsumer — each of the five phase axes (and the
//     start state) actually lands on the consumer, read off the live member.
//   * SelectionPersistsThroughTheSettingsRoundTrip — the selection is owned by
//     UGNGameUserSettings, survives SaveConfig -> LoadConfig, is clamped, and is
//     what a threat with no settings object falls back from.
// ===========================================================================

/** Every difficulty-tunable member of AGNThreat, by reflection, as one list.
 *
 *  The list is BUILT by reflection rather than transcribed, so a tuning member
 *  added later is swept without editing this file — but the COUNT is asserted,
 *  because a reflection sweep over an empty list is the "green by looking at
 *  nothing" failure the file header warns about. The specifier is the contract:
 *  a member is in the sweep iff it is a CPF_Edit float declared by AGNThreat,
 *  and the two deliberate exclusions (RetreatNavSnapRadius, the anim delays)
 *  are excluded by NOT carrying that specifier, not by a name list here. */
namespace GNDifficultyConsumptionPrivate
{
	struct FTunableMember
	{
		FString Name;
		float Value = 0.0f;
	};

	/** Snapshot every difficulty-consumed float UPROPERTY on the instance.
	 *
	 *  The filter is CPF_Edit — the specifier `UPROPERTY(EditAnywhere)` that
	 *  every difficulty-consumed knob carries — minus ONE name excluded on
	 *  purpose: `RetreatNavSnapRadius` is nav geometry, not balance, and no
	 *  preset field maps to it. That leaves 21 floats, one per preset field
	 *  except the GameMode-owned RainMaskingFactor. The count is pinned in the
	 *  no-op test so adding or losing a swept member is a deliberate edit, not a
	 *  silent one.
	 *
	 *  ⚠ The exclusion is a NAME, not the absence of a specifier. Removing the
	 *  UPROPERTY would have made the specifier set exactly equal the consumed
	 *  set, but it would also silently drop any override a Blueprint child
	 *  carries — and this lane cannot open the editor to prove BP_Threat carries
	 *  none. Keeping the property and skipping it here costs one string compare
	 *  and risks no authored data.
	 *
	 *  The six promoted timers are included on purpose: they are the fields the
	 *  consumption lane PROMOTED, and the no-op contract is about them too.
	 *  The anim delays are plain floats with no specifier, and the private
	 *  accumulators are not UPROPERTYs at all, so neither can reach this. */
	static TArray<FTunableMember> SnapshotTunables(const AGNThreat& Threat)
	{
		TArray<FTunableMember> Out;

		for (TFieldIterator<FFloatProperty> It(AGNThreat::StaticClass()); It; ++It)
		{
			const FFloatProperty* const Prop = *It;
			if (!Prop->HasAnyPropertyFlags(CPF_Edit))
			{
				continue;
			}
			// OWN-CLASS ONLY. TFieldIterator's default flags include supers, and
			// APawn/AActor carry EditAnywhere floats of their own (BaseEyeHeight,
			// InitialLifeSpan, SpriteScale). They are not difficulty knobs and a
			// count that included them would drift with the engine, so the sweep
			// asks the property where it was declared (FProperty::GetOwnerClass,
			// Field.h:808) and keeps only the ones this class owns.
			if (Prop->GetOwnerClass() != AGNThreat::StaticClass())
			{
				continue;
			}
			// The one EditAnywhere float that is NOT difficulty-consumed. See
			// the doc comment above for why this is a name and not a missing
			// specifier.
			if (Prop->GetName() == TEXT("RetreatNavSnapRadius"))
			{
				continue;
			}

			FTunableMember Member;
			Member.Name = Prop->GetName();
			Member.Value = Prop->GetPropertyValue_InContainer(&Threat);
			Out.Add(Member);
		}

		return Out;
	}

	/** One instance with no world. ApplyDifficultyValues() is pure and public,
	 *  so this needs neither a UWorld nor a BeginPlay. */
	static AGNThreat* NewThreat()
	{
		return NewObject<AGNThreat>(GetTransientPackage());
	}

	/** The profile of the four phases, in the order the map names resolve. */
	struct FPhaseCase
	{
		const TCHAR* MapName;
		EGNSceneId Scene;
		const TCHAR* Label;
	};

	static const FPhaseCase PhaseCases[] = {
		{ TEXT("L_ParkNight"),    EGNSceneId::ParkNight,    TEXT("Park") },
		{ TEXT("L_FactoryNight"), EGNSceneId::FactoryNight, TEXT("Factory") },
		{ TEXT("L_TowerNight"),   EGNSceneId::TowerNight,   TEXT("Tower") },
		{ TEXT("L_HomeDawn"),     EGNSceneId::HomeDawn,     TEXT("Home") }
	};
}

/**
 * THE NO-OP CONTRACT. Applying Normal on the Park phase changes nothing.
 *
 * The comparison is the class CDO (the shipped values every instance inherits)
 * against a fresh instance AFTER ApplyDifficultyValues, at every tunable the
 * preset authors. That is a stronger claim than "Normal's row equals the header
 * defaults": it also proves ApplyDifficultyValues does not accidentally write a
 * scaled value where the table says the shipped one. The phase is Park because
 * Park is the identity row, and the two tests below prove the OTHER phases do
 * move.
 *
 * The count assertion is the instrument proof: a reflection sweep that matched
 * nothing would otherwise pass this test by comparing two empty lists.
 *
 * SABOTAGE: in ApplyDifficultyValues (GNThreat.cpp), change
 * `WanderSpeed = UGNDifficultyProfile::ScaleSpeed(...)` to
 * `WanderSpeed = Preset.WanderSpeedCmPerSec * 1.5f;` — expect this red naming
 * WanderSpeed, with the other members still equal.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyNormalWritesTheShippedValues,
	"GrandpaNight.Difficulty.NormalWritesTheShippedValues", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyNormalWritesTheShippedValues::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;
	using namespace GNDifficultyConsumptionPrivate;

	AGNThreat* const Threat = NewThreat();
	if (!TestNotNull(TEXT("an AGNThreat can be constructed without a world"), Threat))
	{
		return false;
	}

	// The CDO's values ARE the shipped values (they are what every instance that
	// never reached BeginPlay keeps), so the "before" snapshot is taken from the
	// CDO and the "after" from a fresh instance. Same class, two objects, so a
	// write to the wrong member cannot hide behind object identity.
	const TArray<FTunableMember> Before = SnapshotTunables(*GetDefault<AGNThreat>());

	Threat->ApplyDifficultyValues(EGNDifficulty::Normal, EGNSceneId::ParkNight);

	const TArray<FTunableMember> After = SnapshotTunables(*Threat);

	AddInfo(FString::Printf(TEXT("swept %d designer-facing floats on AGNThreat"), Before.Num()));
	// The 21 preset-mirroring floats — one per consumed preset field except the
	// GameMode-owned RainMaskingFactor. A change here is a deliberate update to
	// the sweep, not a silent one.
	TestEqual(TEXT("the sweep saw all 21 difficulty-consumed float knobs (instrument proof)"),
		Before.Num(), 21);
	TestEqual(TEXT("the before and after sweeps saw the same member set"),
		After.Num(), Before.Num());

	// By name, so a reordered reflection iterator cannot pair the wrong two.
	for (const FTunableMember& B : Before)
	{
		const FTunableMember* const A = After.FindByPredicate(
			[&B](const FTunableMember& Candidate) { return Candidate.Name == B.Name; });
		if (!TestNotNull(*FString::Printf(TEXT("%s is in the after snapshot"), *B.Name), A))
		{
			continue;
		}
		TestEqual(*FString::Printf(
			TEXT("Normal on Park leaves %s at the shipped %.4f"), *B.Name, B.Value),
			A->Value, B.Value);
	}

	// The header's own claim about the six PROMOTED timers: they used to be
	// literals, and the literals are the Normal column. This is what makes the
	// promotion a no-op in behaviour as well as in value.
	TestEqual(TEXT("HearingMaxAge is the promoted SetMaxAge(4.0f)"), Threat->HearingMaxAge, 4.0f);
	TestEqual(TEXT("WanderForgetTime is the promoted 16.0f"), Threat->WanderForgetTime, 16.0f);
	TestEqual(TEXT("StalkGiveUpTime is the promoted 14.0f"), Threat->StalkGiveUpTime, 14.0f);
	TestEqual(TEXT("StalkCommitDelay is the promoted 2.0f"), Threat->StalkCommitDelay, 2.0f);
	TestEqual(TEXT("NoiseSilenceWindow is the promoted 3.0f"), Threat->NoiseSilenceWindow, 3.0f);
	TestEqual(TEXT("ChargeTimeout is the promoted 12.0f"), Threat->ChargeTimeout, 12.0f);

	return true;
}

/**
 * EACH PHASE AXIS FLOWS TO THE CONSUMER.
 *
 * Five multipliers plus the start state, each asserted against the live member
 * of a real AGNThreat — not against the scale helper, which the existing
 * `PhaseEscalationMatchesTheModel` already covers. The difference matters: that
 * test proves the arithmetic, this one proves the arithmetic is WIRED to the
 * thing that reads it.
 *
 * SABOTAGE: in ApplyDifficultyValues, drop the scale from the hearing write —
 * `HearingRange = Preset.HearingRangeCm;` — expect "Factory scales hearing on
 * the consumer" red while Park's identity stays green. Second: replace
 * `AppliedStartState = UGNDifficultyProfile::GetPhaseEscalationRef(Scene).StartState;`
 * with `AppliedStartState = EGNThreatState::Wander;` — expect "Home start state
 * reaches the instance" red and the three Wander phases still green.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultyPhaseMultipliersReachTheConsumer,
	"GrandpaNight.Difficulty.PhaseMultipliersReachTheConsumer", GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultyPhaseMultipliersReachTheConsumer::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;
	using namespace GNDifficultyConsumptionPrivate;

	AGNThreat* const Threat = NewThreat();
	if (!TestNotNull(TEXT("an AGNThreat can be constructed without a world"), Threat))
	{
		return false;
	}

	const FGNDifficultyPreset& Normal =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Normal);

	// --- Park is the identity on the CONSUMER -------------------------
	Threat->ApplyDifficultyValues(EGNDifficulty::Normal, EGNSceneId::ParkNight);
	TestEqual(TEXT("Park leaves the charge speed at the preset's 520"),
		Threat->ChargeSpeed, Normal.ChargeSpeedCmPerSec);
	TestEqual(TEXT("Park leaves the hearing range at the preset's 4000"),
		Threat->HearingRange, Normal.HearingRangeCm);
	TestEqual(TEXT("Park leaves the attack distance at the preset's 220"),
		Threat->AttackDistance, Normal.AttackDistanceCm);
	TestEqual(TEXT("Park leaves the scare time at the preset's 1.2"),
		Threat->FlashlightScareTime, Normal.FlashlightScareTimeSeconds);
	TestEqual(TEXT("Park leaves the wander radius at the preset's 1800"),
		Threat->WanderRadius, Normal.WanderRadiusCm);

	// --- each of the five axes, on a phase that moves it ---------------
	// Factory: speed x1.10, hearing x0.85, attack x1.00, scare x0.60, radius x0.55.
	Threat->ApplyDifficultyValues(EGNDifficulty::Normal, EGNSceneId::FactoryNight);
	TestEqual(TEXT("Factory scales speed on the consumer (520 x 1.10)"),
		Threat->ChargeSpeed, 572.0f);
	TestEqual(TEXT("Factory scales the stalk and wander speeds with the same axis"),
		Threat->StalkSpeed, Normal.StalkSpeedCmPerSec * 1.10f);
	TestEqual(TEXT("Factory scales hearing on the consumer (4000 x 0.85)"),
		Threat->HearingRange, 3400.0f);
	TestEqual(TEXT("Factory scales the scare time on the consumer (1.2 x 0.60)"),
		Threat->FlashlightScareTime, 0.72f);
	TestEqual(TEXT("Factory scales the wander radius on the consumer (1800 x 0.55)"),
		Threat->WanderRadius, 990.0f);
	TestEqual(TEXT("Factory leaves the attack distance unscaled (220 x 1.00)"),
		Threat->AttackDistance, 220.0f);

	// Tower moves the attack axis; Home moves hearing hardest.
	Threat->ApplyDifficultyValues(EGNDifficulty::Normal, EGNSceneId::TowerNight);
	TestEqual(TEXT("Tower scales the attack distance on the consumer (220 x 0.55)"),
		Threat->AttackDistance, 121.0f);
	TestEqual(TEXT("Tower scales the wander radius (1800 x 0.40)"),
		Threat->WanderRadius, 720.0f);

	Threat->ApplyDifficultyValues(EGNDifficulty::Normal, EGNSceneId::HomeDawn);
	TestEqual(TEXT("Home scales hearing on the consumer (4000 x 0.60)"),
		Threat->HearingRange, 2400.0f);
	TestEqual(TEXT("Home scales the speed axis the other way (520 x 0.95)"),
		Threat->ChargeSpeed, 494.0f);

	// Nothing compounds: re-applying the same phase twice must equal applying it
	// once. A multiplier read back from the member it wrote would double here.
	const float Once = Threat->ChargeSpeed;
	Threat->ApplyDifficultyValues(EGNDifficulty::Normal, EGNSceneId::HomeDawn);
	TestEqual(TEXT("applying the same phase twice does not compound the multiplier"),
		Threat->ChargeSpeed, Once);

	// --- the preset axis, not only the phase axis ----------------------
	// Nightmare on Park must move the same members the phase axis moves.
	Threat->ApplyDifficultyValues(EGNDifficulty::Nightmare, EGNSceneId::ParkNight);
	const FGNDifficultyPreset& Nightmare =
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Nightmare);
	TestEqual(TEXT("Nightmare on Park applies the preset's charge speed"),
		Threat->ChargeSpeed, Nightmare.ChargeSpeedCmPerSec);
	TestEqual(TEXT("Nightmare on Park applies the preset's attack distance"),
		Threat->AttackDistance, Nightmare.AttackDistanceCm);
	TestEqual(TEXT("Nightmare on Park applies the preset's hearing range"),
		Threat->HearingRange, Nightmare.HearingRangeCm);
	TestEqual(TEXT("Nightmare on Park applies the preset's charge timeout"),
		Threat->ChargeTimeout, Nightmare.ChargeTimeoutSeconds);
	TestEqual(TEXT("Nightmare on Park applies the preset's stalk threshold"),
		Threat->StalkHearingThreshold, Nightmare.StalkHearingThreshold);

	// --- the start state is a row, and it reaches the consumer ---------
	// Home is the one phase whose start state is Retreat (AI_TUNING §D.3).
	// BeginPlay enters `GetAppliedStartState()` instead of a literal Wander, so
	// what has to hold is that the RESOLUTION carries the row's value onto the
	// instance — reading the table back would prove the table, not the wiring.
	for (const FPhaseCase& Case : PhaseCases)
	{
		TestTrue(*FString::Printf(TEXT("%s map name resolves to its own phase"), Case.Label),
			UGNDifficultyProfile::SceneFromMapName(Case.MapName) == Case.Scene);

		Threat->ApplyDifficultyValues(EGNDifficulty::Normal, Case.Scene);
		const FGNDifficultyPhaseEscalation& Phase =
			UGNDifficultyProfile::GetPhaseEscalationRef(Case.Scene);
		TestTrue(*FString::Printf(TEXT("%s start state reaches the instance (%s)"), Case.Label,
				Phase.StartState == EGNThreatState::Retreat ? TEXT("Retreat") : TEXT("Wander")),
			Threat->GetAppliedStartState() == Phase.StartState);

		// And the doc's own expectation, so a table edit that flipped Home to
		// Wander would fail here rather than quietly agree with itself.
		const bool bExpectedRetreat = (Case.Scene == EGNSceneId::HomeDawn);
		TestTrue(*FString::Printf(TEXT("%s start state is %s per AI_TUNING §D.3"), Case.Label,
				bExpectedRetreat ? TEXT("Retreat") : TEXT("Wander")),
			(Threat->GetAppliedStartState() == EGNThreatState::Retreat) == bExpectedRetreat);
	}

	// The PIE and package spellings of the same level resolve the same way.
	TestTrue(TEXT("a PIE-prefixed map name resolves to Home, not to Park"),
		UGNDifficultyProfile::SceneFromMapName(TEXT("UEDPIE_0_L_HomeDawn")) == EGNSceneId::HomeDawn);
	TestTrue(TEXT("a package path resolves to the Tower"),
		UGNDifficultyProfile::SceneFromMapName(
			TEXT("/Game/GrandpaNight/Maps/L_TowerNight.L_TowerNight")) == EGNSceneId::TowerNight);
	TestTrue(TEXT("an unknown level is the Park identity, not a guess"),
		UGNDifficultyProfile::SceneFromMapName(TEXT("L_SomeFutureLevel")) == EGNSceneId::ParkNight);

	return true;
}

/**
 * THE SELECTION PERSISTS, AND IT IS THE SETTINGS CLASS THAT OWNS IT.
 *
 * The round trip is the engine's own: SaveConfig to a temp file, then LoadConfig
 * on a FRESH object from that same file. Three properties are asserted because
 * each is a distinct way the plumbing can be wrong:
 *
 *   1. the value survives (persistence),
 *   2. the default with no key is Normal (every profile that exists today),
 *   3. an ordinal from a newer build clamps to Normal instead of reaching the
 *      consumer (the SetSubtitleScale rule, applied to this enum).
 *
 * And one negative that is the reason Normal had to be the default: a threat
 * with NO settings object at all must resolve Normal, because that is every
 * headless fixture and every dedicated server. It is driven through the
 * explicit-nullptr overload, so the branch is deterministic rather than a read
 * of whatever ini the machine running the suite happens to have.
 *
 * SABOTAGE: in SetDifficultyPreset, store `Difficulty` unchanged (drop the
 * clamp) — expect the out-of-range assertion red. Second: change the UPROPERTY
 * initialiser in GNGameUserSettings.h from Normal to Easy — expect "no key
 * loads Normal" red. Third: in ApplyDifficultyProfile(Settings), swap the two
 * arms of the ternary — expect "the resolution reads the supplied settings
 * object (Horror)" red (it resolves the default instead), then a crash on the
 * nullptr step, which is the failure the null guard exists to prevent.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNDifficultySelectionPersists,
	"GrandpaNight.Difficulty.SelectionPersistsThroughTheSettingsRoundTrip",
	GNDifficultyTestPrivate::TestFlags)

bool FGNDifficultySelectionPersists::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyConsumptionPrivate;

	// --- 1. save -> load round trip -----------------------------------
	const FString TempIni = FPaths::CreateTempFilename(
		*FPaths::ProjectSavedDir(), TEXT("GNDifficulty"), TEXT(".ini"));

	UGNGameUserSettings* const Written = NewObject<UGNGameUserSettings>(GetTransientPackage());
	if (!TestNotNull(TEXT("a settings object can be constructed"), Written))
	{
		return false;
	}

	TestTrue(TEXT("a fresh settings object defaults to Normal (the shipped night)"),
		Written->GetDifficultyPreset() == EGNDifficulty::Normal);

	Written->SetDifficultyPreset(EGNDifficulty::Horror);
	TestTrue(TEXT("the setter stores what it was given"),
		Written->GetDifficultyPreset() == EGNDifficulty::Horror);

	// ⛔ `bAllowCopyToDefaultObject=false` IS NOT COSMETIC. UObject::SaveConfig
	// copies every written CPF_Config property ONTO THE CLASS CDO when the
	// writer is not the CDO and the config system is GConfig (Obj.cpp:3707
	// `bCopyValues`, applied at :3898-3904). With the default `true`, this one
	// line would leave `GetDefault<UGNGameUserSettings>()->DifficultyPreset`
	// holding Horror for the rest of the process — a test mutating global state
	// that every later test in the same run would inherit. The file write is
	// identical either way.
	Written->SaveConfig(CPF_Config, *TempIni, GConfig, /*bAllowCopyToDefaultObject=*/false);
	TestTrue(TEXT("the temp ini exists after SaveConfig"), IFileManager::Get().FileExists(*TempIni));

	// GConfig must know the file before LoadConfig will read it — LoadConfig is
	// a silent no-op for a filename that is not already a branch
	// (Obj.cpp:3284-3287 returns false when the branch is unknown). Same trap
	// the ownership test documents at
	// GNReflexRowTests.cpp:1294-1298.
	GConfig->LoadFile(TempIni);

	UGNGameUserSettings* const Read = NewObject<UGNGameUserSettings>(GetTransientPackage());
	if (!TestNotNull(TEXT("a second settings object can be constructed"), Read))
	{
		GConfig->UnloadFile(TempIni);
		IFileManager::Get().Delete(*TempIni, false, true, true);
		return false;
	}
	Read->LoadConfig(Read->GetClass(), *TempIni);

	TestTrue(TEXT("the selection survives SaveConfig -> LoadConfig"),
		Read->GetDifficultyPreset() == EGNDifficulty::Horror);

	// --- 2. no key at all: the pre-existing profile --------------------
	const FString BareIni = FPaths::CreateTempFilename(
		*FPaths::ProjectSavedDir(), TEXT("GNDifficultyBare"), TEXT(".ini"));
	if (FFileHelper::SaveStringToFile(
		TEXT("[/Script/GrandpaNight.GNGameUserSettings]\n"), *BareIni,
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
	{
		GConfig->LoadFile(BareIni);
		UGNGameUserSettings* const Bare = NewObject<UGNGameUserSettings>(GetTransientPackage());
		if (TestNotNull(TEXT("a third settings object can be constructed"), Bare))
		{
			Bare->LoadConfig(Bare->GetClass(), *BareIni);
			TestTrue(TEXT("a profile with no difficulty key loads Normal"),
				Bare->GetDifficultyPreset() == EGNDifficulty::Normal);
		}
		GConfig->UnloadFile(BareIni);
	}
	IFileManager::Get().Delete(*BareIni, false, true, true);

	// --- 3. out-of-range clamps ----------------------------------------
	Read->SetDifficultyPreset(static_cast<EGNDifficulty>(200));
	TestTrue(TEXT("an out-of-range ordinal clamps to Normal, so the consumer never sees one"),
		Read->GetDifficultyPreset() == EGNDifficulty::Normal);

	GConfig->UnloadFile(TempIni);
	IFileManager::Get().Delete(*TempIni, false, true, true);

	// --- 4. the resolution runs with NO WORLD, on both settings branches --
	// ApplyDifficultyProfile(const UGNGameUserSettings*) is the seam BeginPlay's
	// no-argument overload delegates to. It is driven here with an explicit
	// object, then with nullptr, so neither branch depends on whatever ini this
	// machine happens to have.
	//
	// The worldless half is real: AActor::GetWorld() returns null when the actor
	// has no ULevel outer (Actor.cpp:723-736, `if (ULevel* Level = GetLevel())`),
	// so ResolveSceneFromWorld's fallback is the branch under test, and the whole
	// resolution is proven to need no level, no GameMode and no controller.
	AGNThreat* const Threat = NewThreat();
	if (!TestNotNull(TEXT("an AGNThreat can be constructed without a world"), Threat))
	{
		return false;
	}

	UGNGameUserSettings* const Fake = NewObject<UGNGameUserSettings>(GetTransientPackage());
	if (!TestNotNull(TEXT("a settings object can be supplied to the resolution"), Fake))
	{
		return false;
	}

	Fake->SetDifficultyPreset(EGNDifficulty::Horror);
	Threat->ApplyDifficultyProfile(Fake);
	TestTrue(TEXT("the resolution reads the supplied settings object (Horror)"),
		Threat->GetAppliedDifficulty() == EGNDifficulty::Horror);

	// A second, different value proves the read is not cached at construction
	// and not taken from a single hardcoded row.
	Fake->SetDifficultyPreset(EGNDifficulty::Nightmare);
	Threat->ApplyDifficultyProfile(Fake);
	TestTrue(TEXT("a second resolution re-reads the selection (Nightmare)"),
		Threat->GetAppliedDifficulty() == EGNDifficulty::Nightmare);

	// nullptr is "no settings object exists" — the commandlet / dedicated-server
	// case. The documented default must be what it resolves, and that constant is
	// asserted to be Normal because Normal is the shipped night.
	Threat->ApplyDifficultyProfile(static_cast<const UGNGameUserSettings*>(nullptr));
	TestTrue(TEXT("with no settings object the resolution falls back to the documented default"),
		static_cast<int32>(Threat->GetAppliedDifficulty()) ==
			static_cast<int32>(UGNDifficultyProfile::GetDefaultDifficulty()));
	TestTrue(TEXT("the documented fallback constant is Normal, the shipped night"),
		UGNDifficultyProfile::GetDefaultDifficulty() == EGNDifficulty::Normal);
	TestTrue(TEXT("the worldless resolution falls back to the Park identity phase"),
		Threat->GetAppliedScene() == EGNSceneId::ParkNight);

	// ⚠ The NO-ARGUMENT overload (BeginPlay's exact call) is deliberately not
	// invoked here, even though it is one line: it resolves GetGNSettings(),
	// which in a process that has not created the engine's settings object yet
	// would lazily create it and load — and, on the window-position compatibility
	// path, save — the REAL GameUserSettings.ini. A unit test must not write the
	// developer's settings file, so the overload's body is covered by the two
	// branch tests above plus the GEngine guard in GetGNSettings (verified by
	// reading, not by execution). Stated as a gap rather than papered over.

	return true;
}

/**
 * THE RAIN-MASKING WIRING: the persisted preset owns the number BeginPlay pushes.
 *
 * AGrandpaNightGameMode::ResolveRainMaskingFactor is the pure seam BeginPlay
 * feeds to AGNCharacter::SetRainMaskingFactor. With a settings object it
 * returns the selected preset's RainMaskingFactor (0.60 / 0.75 / 0.85 / 0.95);
 * with nullptr it returns the GameMode's RainMaskingFactor fallback unchanged.
 * The test needs no world and no live settings file: GetGNSettings() is not
 * called here, only the pure seam with an explicit pointer (the same reason
 * the selection test above leaves the no-argument overload uninvoked).
 *
 * SABOTAGE: in ResolveRainMaskingFactor, return `Fallback` unconditionally —
 * expect the Easy/Horror/Nightmare rows red. Second: ignore Settings and
 * return the Normal preset — expect Easy, Horror and Nightmare red.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNRainMaskingFactorWiring,
	"GrandpaNight.Difficulty.RainMaskingFactorWiring", GNDifficultyTestPrivate::TestFlags)

bool FGNRainMaskingFactorWiring::RunTest(const FString& Parameters)
{
	using namespace GNDifficultyTestPrivate;

	const float Fallback = GetDefault<AGrandpaNightGameMode>()->RainMaskingFactor;
	TestEqual(TEXT("the fallback equals Normal's rain column (0.75)"),
		Fallback, UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Normal).RainMaskingFactor);

	TestEqual(TEXT("no settings object returns the GameMode fallback unchanged"),
		AGrandpaNightGameMode::ResolveRainMaskingFactor(nullptr, Fallback), Fallback);

	UGNGameUserSettings* const Settings = NewObject<UGNGameUserSettings>(GetTransientPackage());
	if (!TestNotNull(TEXT("a settings object can be constructed"), Settings))
	{
		return false;
	}

	for (const EGNDifficulty Difficulty : AllDifficulties)
	{
		Settings->SetDifficultyPreset(Difficulty);
		const FGNDifficultyPreset& Preset = UGNDifficultyProfile::GetPresetRef(Difficulty);
		TestEqual(
			*FString::Printf(TEXT("%s resolves to the preset's RainMaskingFactor"),
				*UGNDifficultyProfile::GetPresetId(Difficulty).ToString()),
			AGrandpaNightGameMode::ResolveRainMaskingFactor(Settings, Fallback),
			Preset.RainMaskingFactor);
	}

	// A deliberately different fallback proves the preset wins when settings
	// exist — the fallback is only for the null-settings branch.
	Settings->SetDifficultyPreset(EGNDifficulty::Nightmare);
	TestEqual(TEXT("with settings the preset wins over a different fallback"),
		AGrandpaNightGameMode::ResolveRainMaskingFactor(Settings, 0.10f),
		UGNDifficultyProfile::GetPresetRef(EGNDifficulty::Nightmare).RainMaskingFactor);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
