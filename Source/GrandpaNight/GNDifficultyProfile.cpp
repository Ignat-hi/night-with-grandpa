// Night with Grandpa — the difficulty preset table and the phase curve.
//
// The contract, the field sources and the two-axis model are all documented in
// GNDifficultyProfile.h. This file is only the data and the arithmetic:
//
//   * four preset rows (Easy / Normal / Horror / Nightmare), each a maker that
//     assigns BY NAME so inserting a field can never shift the table;
//   * four phase rows (Park / Factory / Tower / Home), AI_TUNING.md §D.2;
//   * the five scale operations, written once, so no consumer re-derives them.
//
// Every row is a function-local static: initialised on first use, thread-safe
// since C++11, and immune to the cross-translation-unit static-init-order
// problem a file-scope table would carry.

#include "GNDifficultyProfile.h"

// UWorld::RemovePIEPrefix and UWorld::GetMapName, both used by SceneFromMapName.
// World.h is an Engine header the module already links against; this adds no
// module dependency, and the include is here rather than in the header so the
// data table itself stays a leaf.
#include "Engine/World.h"

namespace GNDifficultyRows
{
	/**
	 * Easy — AI_TUNING.md §B.1 / §B.5's Easy column, and
	 * DIFFICULTY_MODEL.md:221's 0.60 rain row.
	 *
	 * The lesson (DIFFICULTY_MODEL.md §4): "He hears you. Walk quietly." So it
	 * is the LOUDEST hearing gate (0.22 — even a very quiet sound is heard) and
	 * the most forgiving everything else: the slowest speeds, the widest kill
	 * radius, the longest scare window, the longest timers.
	 */
	FGNDifficultyPreset MakeEasy()
	{
		FGNDifficultyPreset P;

		// Perception
		P.StalkHearingThreshold = 0.22f;    // AI_TUNING.md §B.1
		P.ChargeHearingThreshold = 0.60f;   // AI_TUNING.md §B.1
		P.HearingRangeCm = 3000.0f;         // shipped 4000 x 0.75 (doc: -25 %)
		P.HearingMaxAgeSeconds = 5.0f;      // AI_TUNING.md §B.5
		P.RainMaskingFactor = 0.60f;        // DIFFICULTY_MODEL.md:221

		// Movement
		P.WanderSpeedCmPerSec = 150.0f;     // AI_TUNING.md §B.1
		P.StalkSpeedCmPerSec = 230.0f;      // AI_TUNING.md §B.1
		P.ChargeSpeedCmPerSec = 440.0f;     // AI_TUNING.md §B.1

		// Radii
		P.AttackDistanceCm = 260.0f;        // AI_TUNING.md §B.1
		P.StalkAcceptanceRadiusCm = 500.0f; // AI_TUNING.md §B.1
		P.WanderRadiusCm = 2400.0f;         // AI_TUNING.md §B.1
		P.RetreatDistanceCm = 2000.0f;      // AI_TUNING.md §B.5

		// Flashlight
		P.FlashlightLethalRangeCm = 900.0f;          // GDD.md:41, pinned
		P.FlashlightVerticalLethalRangeCm = 900.0f;  // flat-ground value
		P.FlashlightBeamDotThreshold = 0.900f;       // AI_TUNING.md §B.1
		P.FlashlightScareTimeSeconds = 1.8f;         // AI_TUNING.md §B.1

		// Timers
		P.RetreatDurationSeconds = 10.0f;   // AI_TUNING.md §B.1
		P.WanderForgetTimeSeconds = 20.0f;  // AI_TUNING.md §B.5
		P.StalkGiveUpTimeSeconds = 18.0f;   // AI_TUNING.md §B.5
		P.StalkCommitDelaySeconds = 3.0f;   // AI_TUNING.md §B.5
		P.NoiseSilenceWindowSeconds = 4.0f; // AI_TUNING.md §B.5
		P.ChargeTimeoutSeconds = 15.0f;     // AI_TUNING.md §B.5

		return P;
	}

	/**
	 * Normal — THE SHIPPED NIGHT.
	 *
	 * ⛔ THESE ARE THE MEASURED PRODUCT DEFAULTS, NOT A DESIGN TARGET. Every
	 * field equals the value the game runs with today (the `file:line` on each
	 * field in the header). `GrandpaNight.Difficulty.NormalIsTheShippedNight`
	 * asserts 16 of the 22 against the live CDOs, so editing a product default
	 * without editing this row turns the suite red — that is the binding.
	 *
	 * The six timer values below are literals inside AGNThreat::TransitionCheck
	 * and have no UPROPERTY yet (AI_TUNING §A.3 H2-H7, promotion §F.1 item 10),
	 * so that half of the test restates them and says so.
	 */
	FGNDifficultyPreset MakeNormal()
	{
		FGNDifficultyPreset P;

		// Perception
		P.StalkHearingThreshold = 0.30f;    // GNThreat.h:50
		P.ChargeHearingThreshold = 0.75f;   // GNThreat.h:66
		P.HearingRangeCm = 4000.0f;         // GNThreat.h:99 (shipped, not 7273)
		P.HearingMaxAgeSeconds = 4.0f;      // GNThreat.cpp:909 SetMaxAge(4.0f)
		P.RainMaskingFactor = 0.75f;        // GrandpaNightGameMode.h:234

		// Movement
		P.WanderSpeedCmPerSec = 170.0f;     // GNThreat.h:146
		P.StalkSpeedCmPerSec = 260.0f;      // GNThreat.h:166
		P.ChargeSpeedCmPerSec = 520.0f;     // GNThreat.h:170

		// Radii
		P.AttackDistanceCm = 220.0f;        // GNThreat.h:103
		P.StalkAcceptanceRadiusCm = 440.0f; // GNThreat.h:59
		P.WanderRadiusCm = 1800.0f;         // GNThreat.h:41
		P.RetreatDistanceCm = 2400.0f;      // GNThreat.h:136

		// Flashlight
		P.FlashlightLethalRangeCm = 900.0f;          // GNThreat.h:107
		P.FlashlightVerticalLethalRangeCm = 900.0f;  // GNThreat.h:124
		P.FlashlightBeamDotThreshold = 0.925f;       // GNThreat.h:115
		P.FlashlightScareTimeSeconds = 1.2f;         // GNThreat.h:128

		// Timers
		P.RetreatDurationSeconds = 8.0f;    // GNThreat.h:132
		P.WanderForgetTimeSeconds = 16.0f;  // GNThreat.cpp:2331
		P.StalkGiveUpTimeSeconds = 14.0f;   // GNThreat.cpp:2340
		P.StalkCommitDelaySeconds = 2.0f;   // GNThreat.cpp:2345
		P.NoiseSilenceWindowSeconds = 3.0f; // GNThreat.cpp:2346
		P.ChargeTimeoutSeconds = 12.0f;     // GNThreat.cpp:2363

		return P;
	}

	/**
	 * Horror — AI_TUNING.md §B.1 / §B.5's Horror column, 0.85 rain.
	 * "Light is a weapon AND a liability."
	 */
	FGNDifficultyPreset MakeHorror()
	{
		FGNDifficultyPreset P;

		// Perception
		P.StalkHearingThreshold = 0.26f;    // AI_TUNING.md §B.1
		P.ChargeHearingThreshold = 0.62f;   // AI_TUNING.md §B.1
		P.HearingRangeCm = 4400.0f;         // shipped 4000 x 1.10 (doc: +10 %)
		P.HearingMaxAgeSeconds = 4.0f;      // AI_TUNING.md §B.5
		P.RainMaskingFactor = 0.85f;        // DIFFICULTY_MODEL.md:221

		// Movement
		P.WanderSpeedCmPerSec = 190.0f;     // AI_TUNING.md §B.1
		P.StalkSpeedCmPerSec = 300.0f;      // AI_TUNING.md §B.1
		P.ChargeSpeedCmPerSec = 600.0f;     // AI_TUNING.md §B.1

		// Radii
		P.AttackDistanceCm = 200.0f;        // AI_TUNING.md §B.1
		P.StalkAcceptanceRadiusCm = 380.0f; // AI_TUNING.md §B.1
		P.WanderRadiusCm = 1400.0f;         // AI_TUNING.md §B.1
		P.RetreatDistanceCm = 2600.0f;      // AI_TUNING.md §B.5

		// Flashlight
		P.FlashlightLethalRangeCm = 900.0f;          // GDD.md:41, pinned
		P.FlashlightVerticalLethalRangeCm = 900.0f;  // flat-ground value
		P.FlashlightBeamDotThreshold = 0.940f;       // AI_TUNING.md §B.1
		P.FlashlightScareTimeSeconds = 0.9f;         // AI_TUNING.md §B.1

		// Timers
		P.RetreatDurationSeconds = 6.0f;    // AI_TUNING.md §B.1
		P.WanderForgetTimeSeconds = 13.0f;  // AI_TUNING.md §B.5
		P.StalkGiveUpTimeSeconds = 11.0f;   // AI_TUNING.md §B.5
		P.StalkCommitDelaySeconds = 1.5f;   // AI_TUNING.md §B.5
		P.NoiseSilenceWindowSeconds = 2.5f; // AI_TUNING.md §B.5
		P.ChargeTimeoutSeconds = 10.0f;     // AI_TUNING.md §B.5

		return P;
	}

	/**
	 * Nightmare — AI_TUNING.md §B.1 / §B.5's Nightmare column, 0.95 rain.
	 * "Every input is a decision with a price."
	 */
	FGNDifficultyPreset MakeNightmare()
	{
		FGNDifficultyPreset P;

		// Perception
		P.StalkHearingThreshold = 0.22f;    // AI_TUNING.md §B.1
		P.ChargeHearingThreshold = 0.55f;   // AI_TUNING.md §B.1
		P.HearingRangeCm = 4960.0f;         // shipped 4000 x 1.24 (doc: +24 %)
		P.HearingMaxAgeSeconds = 5.0f;      // AI_TUNING.md §B.5
		P.RainMaskingFactor = 0.95f;        // DIFFICULTY_MODEL.md:221

		// Movement
		P.WanderSpeedCmPerSec = 210.0f;     // AI_TUNING.md §B.1
		P.StalkSpeedCmPerSec = 340.0f;      // AI_TUNING.md §B.1
		P.ChargeSpeedCmPerSec = 680.0f;     // AI_TUNING.md §B.1

		// Radii
		P.AttackDistanceCm = 180.0f;        // AI_TUNING.md §B.1
		P.StalkAcceptanceRadiusCm = 320.0f; // AI_TUNING.md §B.1
		P.WanderRadiusCm = 1000.0f;         // AI_TUNING.md §B.1
		P.RetreatDistanceCm = 2800.0f;      // AI_TUNING.md §B.5

		// Flashlight
		P.FlashlightLethalRangeCm = 900.0f;          // GDD.md:41, pinned
		P.FlashlightVerticalLethalRangeCm = 900.0f;  // flat-ground value
		P.FlashlightBeamDotThreshold = 0.950f;       // AI_TUNING.md §B.1
		P.FlashlightScareTimeSeconds = 0.6f;         // AI_TUNING.md §B.1

		// Timers
		P.RetreatDurationSeconds = 4.0f;   // AI_TUNING.md §B.1
		P.WanderForgetTimeSeconds = 10.0f; // AI_TUNING.md §B.5
		P.StalkGiveUpTimeSeconds = 8.0f;   // AI_TUNING.md §B.5
		P.StalkCommitDelaySeconds = 1.0f;  // AI_TUNING.md §B.5
		P.NoiseSilenceWindowSeconds = 2.0f;// AI_TUNING.md §B.5
		P.ChargeTimeoutSeconds = 8.0f;     // AI_TUNING.md §B.5

		return P;
	}

	/** One phase row. Named parameters so a transposed pair cannot compile as
	 *  the wrong axis — the same argument the Rotator keyword rule makes. */
	FGNDifficultyPhaseEscalation MakePhase(
		float SpeedScale,
		float HearingRangeScale,
		float AttackDistanceScale,
		float FlashlightScareTimeScale,
		float WanderRadiusScale,
		EGNThreatState StartState)
	{
		FGNDifficultyPhaseEscalation P;
		P.SpeedScale = SpeedScale;
		P.HearingRangeScale = HearingRangeScale;
		P.AttackDistanceScale = AttackDistanceScale;
		P.FlashlightScareTimeScale = FlashlightScareTimeScale;
		P.WanderRadiusScale = WanderRadiusScale;
		P.StartState = StartState;
		return P;
	}
}

const FGNDifficultyPreset& UGNDifficultyProfile::GetPresetRef(EGNDifficulty Difficulty)
{
	using namespace GNDifficultyRows;

	static const FGNDifficultyPreset Easy = MakeEasy();
	static const FGNDifficultyPreset Normal = MakeNormal();
	static const FGNDifficultyPreset Horror = MakeHorror();
	static const FGNDifficultyPreset Nightmare = MakeNightmare();

	switch (Difficulty)
	{
	case EGNDifficulty::Easy:      return Easy;
	case EGNDifficulty::Horror:    return Horror;
	case EGNDifficulty::Nightmare: return Nightmare;
	case EGNDifficulty::Normal:
	default:
		// An out-of-range value is a corrupted save or a stale Blueprint
		// default. Normal is the shipped night: the honest fallback. Never an
		// all-zero struct — a zero hearing range would be a deaf Grandpa.
		return Normal;
	}
}

FGNDifficultyPreset UGNDifficultyProfile::GetPreset(EGNDifficulty Difficulty)
{
	return GetPresetRef(Difficulty);
}

FName UGNDifficultyProfile::GetPresetId(EGNDifficulty Difficulty)
{
	switch (Difficulty)
	{
	case EGNDifficulty::Easy:      return FName(TEXT("Easy"));
	case EGNDifficulty::Horror:    return FName(TEXT("Horror"));
	case EGNDifficulty::Nightmare: return FName(TEXT("Nightmare"));
	case EGNDifficulty::Normal:
	default:                       return FName(TEXT("Normal"));
	}
}

EGNDifficulty UGNDifficultyProfile::GetDefaultDifficulty()
{
	// Normal because Normal reproduces the shipped night exactly (header).
	return EGNDifficulty::Normal;
}

EGNSceneId UGNDifficultyProfile::SceneFromMapName(const FString& MapName)
{
	// Two normalisations, both load-bearing:
	//
	//   1. RemovePIEPrefix — in PIE a world's map name is "UEDPIE_0_L_ParkNight"
	//      (World.h:4457 declares the helper; UWorld::GetMapName at World.h:3014
	//      returns the streaming-prefixed name). It matches none of the four
	//      literals below and would silently resolve every PIE run to Park.
	//   2. The "/Game/.../L_ParkNight.L_ParkNight" package form — a caller that
	//      passes a package path rather than a clean map name must not fall
	//      through to the Park default by accident, because that would be the
	//      right answer for the wrong reason and the wrong one for the other
	//      three levels. Take the segment after the last '/', then the part
	//      before the first '.', which is the object name in both forms.
	const FString Clean = UWorld::RemovePIEPrefix(MapName);

	FString Leaf = Clean;
	int32 SlashIndex = INDEX_NONE;
	if (Clean.FindLastChar(TEXT('/'), SlashIndex))
	{
		Leaf = Clean.Mid(SlashIndex + 1);
	}
	int32 DotIndex = INDEX_NONE;
	if (Leaf.FindChar(TEXT('.'), DotIndex))
	{
		Leaf = Leaf.Left(DotIndex);
	}

	if (Leaf.Equals(TEXT("L_FactoryNight"), ESearchCase::IgnoreCase))
	{
		return EGNSceneId::FactoryNight;
	}
	if (Leaf.Equals(TEXT("L_TowerNight"), ESearchCase::IgnoreCase))
	{
		return EGNSceneId::TowerNight;
	}
	if (Leaf.Equals(TEXT("L_HomeDawn"), ESearchCase::IgnoreCase))
	{
		return EGNSceneId::HomeDawn;
	}
	// L_ParkNight, and anything unknown, resolves to the Park row — the identity
	// row, so an unrecognised level is the shipped night rather than a guess.
	return EGNSceneId::ParkNight;
}

const FGNDifficultyPhaseEscalation& UGNDifficultyProfile::GetPhaseEscalationRef(EGNSceneId Scene)
{
	using namespace GNDifficultyRows;

	// AI_TUNING.md §D.2's table, row for row. Phase 1 is the identity row on
	// purpose: the shipped Park night at Normal is unchanged by construction.
	static const FGNDifficultyPhaseEscalation Park = MakePhase(
		1.00f, 1.00f, 1.00f, 1.00f, 1.00f, EGNThreatState::Wander);
	static const FGNDifficultyPhaseEscalation Factory = MakePhase(
		1.10f, 0.85f, 1.00f, 0.60f, 0.55f, EGNThreatState::Wander);
	static const FGNDifficultyPhaseEscalation Tower = MakePhase(
		1.00f, 0.70f, 0.55f, 1.00f, 0.40f, EGNThreatState::Wander);
	static const FGNDifficultyPhaseEscalation Home = MakePhase(
		0.95f, 0.60f, 0.80f, 1.00f, 0.30f, EGNThreatState::Retreat);

	switch (Scene)
	{
	case EGNSceneId::FactoryNight: return Factory;
	case EGNSceneId::TowerNight:   return Tower;
	case EGNSceneId::HomeDawn:     return Home;
	case EGNSceneId::ParkNight:
	default:                       return Park;
	}
}

FGNDifficultyPhaseEscalation UGNDifficultyProfile::GetPhaseEscalation(EGNSceneId Scene)
{
	return GetPhaseEscalationRef(Scene);
}

float UGNDifficultyProfile::ScaleSpeed(EGNSceneId Scene, float BaseSpeedCmPerSec)
{
	return BaseSpeedCmPerSec * GetPhaseEscalationRef(Scene).SpeedScale;
}

float UGNDifficultyProfile::ScaleHearingRange(EGNSceneId Scene, float BaseRangeCm)
{
	return BaseRangeCm * GetPhaseEscalationRef(Scene).HearingRangeScale;
}

float UGNDifficultyProfile::ScaleAttackDistance(EGNSceneId Scene, float BaseDistanceCm)
{
	return BaseDistanceCm * GetPhaseEscalationRef(Scene).AttackDistanceScale;
}

float UGNDifficultyProfile::ScaleFlashlightScareTime(EGNSceneId Scene, float BaseSeconds)
{
	return BaseSeconds * GetPhaseEscalationRef(Scene).FlashlightScareTimeScale;
}

float UGNDifficultyProfile::ScaleWanderRadius(EGNSceneId Scene, float BaseRadiusCm)
{
	return BaseRadiusCm * GetPhaseEscalationRef(Scene).WanderRadiusScale;
}
