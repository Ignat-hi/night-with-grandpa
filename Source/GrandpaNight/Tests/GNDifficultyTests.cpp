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
//   * HALF B — RESTATED LITERALS (6 fields: the state-machine timers at
//     GNThreat.cpp:909/:2331/:2340/:2345/:2346/:2363). Those six are not
//     UPROPERTYs yet (AI_TUNING.md §A.3 H2-H7; the promotion is §F.1 item 10),
//     so no CDO can see them. This half pins the TABLE to the measured literal
//     and cannot fail if the product literal moves. It is a documentation pin,
//     not a binding, and it is named as such. The AI-consumption lane owns the
//     promotion; when it lands, these six assertions convert to CDO reads and
//     become binding.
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
#include "GNThreat.h"
#include "GrandpaNightGameMode.h"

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
 * Half A reads the live CDOs, which is the real binding: a product-default edit
 * with no matching preset edit turns this red. Half B restates the six timer
 * literals that have no UPROPERTY yet and says so in the file header.
 *
 * SABOTAGE (Half A, product side — no file this lane owns):
 *   GNThreat.h:103 `float AttackDistance = 220.0f;` -> `260.0f;`
 *   expect red: "Normal.AttackDistanceCm == GNThreat.h:103".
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

	TestEqual(TEXT("Normal.StalkHearingThreshold == GNThreat.h:50"),
		Normal.StalkHearingThreshold, Threat->StalkHearingThreshold);
	TestEqual(TEXT("Normal.ChargeHearingThreshold == GNThreat.h:66"),
		Normal.ChargeHearingThreshold, Threat->ChargeHearingThreshold);
	TestEqual(TEXT("Normal.HearingRangeCm == GNThreat.h:99"),
		Normal.HearingRangeCm, Threat->HearingRange);
	TestEqual(TEXT("Normal.WanderSpeedCmPerSec == GNThreat.h:146"),
		Normal.WanderSpeedCmPerSec, Threat->WanderSpeed);
	TestEqual(TEXT("Normal.StalkSpeedCmPerSec == GNThreat.h:166"),
		Normal.StalkSpeedCmPerSec, Threat->StalkSpeed);
	TestEqual(TEXT("Normal.ChargeSpeedCmPerSec == GNThreat.h:170"),
		Normal.ChargeSpeedCmPerSec, Threat->ChargeSpeed);
	TestEqual(TEXT("Normal.AttackDistanceCm == GNThreat.h:103"),
		Normal.AttackDistanceCm, Threat->AttackDistance);
	TestEqual(TEXT("Normal.StalkAcceptanceRadiusCm == GNThreat.h:59"),
		Normal.StalkAcceptanceRadiusCm, Threat->StalkAcceptanceRadius);
	TestEqual(TEXT("Normal.WanderRadiusCm == GNThreat.h:41"),
		Normal.WanderRadiusCm, Threat->WanderRadius);
	TestEqual(TEXT("Normal.RetreatDistanceCm == GNThreat.h:136"),
		Normal.RetreatDistanceCm, Threat->RetreatDistance);
	TestEqual(TEXT("Normal.FlashlightLethalRangeCm == GNThreat.h:107"),
		Normal.FlashlightLethalRangeCm, Threat->FlashlightLethalRange);
	TestEqual(TEXT("Normal.FlashlightVerticalLethalRangeCm == GNThreat.h:124"),
		Normal.FlashlightVerticalLethalRangeCm, Threat->FlashlightVerticalLethalRange);
	TestEqual(TEXT("Normal.FlashlightBeamDotThreshold == GNThreat.h:115"),
		Normal.FlashlightBeamDotThreshold, Threat->FlashlightBeamDotThreshold);
	TestEqual(TEXT("Normal.FlashlightScareTimeSeconds == GNThreat.h:128"),
		Normal.FlashlightScareTimeSeconds, Threat->FlashlightScareTime);
	TestEqual(TEXT("Normal.RetreatDurationSeconds == GNThreat.h:132"),
		Normal.RetreatDurationSeconds, Threat->RetreatDuration);
	TestEqual(TEXT("Normal.RainMaskingFactor == GrandpaNightGameMode.h:234"),
		Normal.RainMaskingFactor, Mode->RainMaskingFactor);

	// ------------------------------------------------------------------
	// Half B — restated literals, NOT CDO-bound (6 fields). See the file
	// header: these six are literals inside AGNThreat::TransitionCheck and
	// cannot be read from a CDO until AI_TUNING §F.1 item 10 promotes them.
	// ------------------------------------------------------------------
	TestEqual(TEXT("Normal.HearingMaxAgeSeconds == GNThreat.cpp:909"),
		Normal.HearingMaxAgeSeconds, 4.0f);
	TestEqual(TEXT("Normal.WanderForgetTimeSeconds == GNThreat.cpp:2331"),
		Normal.WanderForgetTimeSeconds, 16.0f);
	TestEqual(TEXT("Normal.StalkGiveUpTimeSeconds == GNThreat.cpp:2340"),
		Normal.StalkGiveUpTimeSeconds, 14.0f);
	TestEqual(TEXT("Normal.StalkCommitDelaySeconds == GNThreat.cpp:2345"),
		Normal.StalkCommitDelaySeconds, 2.0f);
	TestEqual(TEXT("Normal.NoiseSilenceWindowSeconds == GNThreat.cpp:2346"),
		Normal.NoiseSilenceWindowSeconds, 3.0f);
	TestEqual(TEXT("Normal.ChargeTimeoutSeconds == GNThreat.cpp:2363"),
		Normal.ChargeTimeoutSeconds, 12.0f);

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
	// aiming lies to the player (GNThreat.h:109-113).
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
	const float NormalChargeSpeed = 520.0f;   // GNThreat.h:170
	const float NormalHearing = 4000.0f;      // GNThreat.h:99
	const float NormalAttack = 220.0f;        // GNThreat.h:103
	const float NormalScare = 1.2f;           // GNThreat.h:128
	const float NormalWanderRadius = 1800.0f; // GNThreat.h:41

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

	for (int32 A = 0; A < UE_ARRAY_COUNT(AllDifficulties); ++A)
	{
		for (int32 B = A + 1; B < UE_ARRAY_COUNT(AllDifficulties); ++B)
		{
			TestTrue(FString::Printf(TEXT("ids %d and %d are distinct"), A, B),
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

#endif // WITH_DEV_AUTOMATION_TESTS
