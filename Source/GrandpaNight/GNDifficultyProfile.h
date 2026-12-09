// Night with Grandpa — the difficulty preset table and the per-phase escalation
// curve, as DATA.
//
// ===========================================================================
// WHY THIS FILE EXISTS
// ===========================================================================
//
// `_staging/roadmap/docs_4_spec.md:59` records G-4 as **MISSING**: "Difficulty
// presets / per-phase AI escalation" — `Research/DIFFICULTY_MODEL.md:149-150`
// lists "Difficulty selection" and "Per-phase AI escalation" under "What the
// player cannot do at all", and `Research/AI_TUNING.md` §B/§D is the design.
// The 2026-12-08 owner ruling (#7) is "All of them ... difficulty presets are
// to be BUILT", so this is the data layer of that build.
//
// WHAT THIS FILE IS NOT. It is not the consumption. Nothing here is read by
// AGNThreat, AGrandpaNightGameMode or the menu yet — the wiring lane does that.
// This file defines the table, the getters and the arithmetic so the wiring
// lane cannot re-derive any of it three different ways.
//
// ===========================================================================
// THE ONE CONTRACT: NORMAL REPRODUCES THE SHIPPED NIGHT EXACTLY
// ===========================================================================
//
// Every field below is grounded in a constant that was measured in this tree on
// 2026-12-08 (the `file:line` on each field), and the Normal row carries the
// SHIPPED value of each one. Applying Normal therefore changes nothing:
// `GrandpaNight.Difficulty.NormalIsTheShippedNight` asserts it, half of it
// against the live CDOs (`GetDefault<AGNThreat>()` /
// `GetDefault<AGrandpaNightGameMode>()`) so a change to the product defaults
// turns it red without this lane editing a single existing file.
//
// ⚠ ONE FIELD DIVERGES FROM `AI_TUNING.md` §B ON PURPOSE, AND IT IS THE
// HEARING RANGE. The doc's Normal column says 7273 cm because that is the value
// that makes GDD.md:40's 40 m walk / 120 m sprint true. The SHIPPED default is
// 4000 cm, and GNThreat.h:94-99 says why: raising it moves L_ParkNight by +82 %
// and that is "an editor-side, PIE-measured decision ... Do not fold the two."
// This lane's contract is Normal == shipped, so Normal carries 4000. The other
// three rows use the doc's own stated scales — Easy −25 %, Horror +10 %,
// Nightmare +24 % (§B.1's Source column) — applied to the shipped anchor:
// 3000 / 4400 / 4960. They keep the doc's RATIOS. If the AI lane later applies
// the 7273 target, all four rows must move together and
// `GrandpaNight.Difficulty.Ordering` still holds.
//
// ===========================================================================
// TWO ORTHOGONAL AXES (AI_TUNING.md §D.2)
// ===========================================================================
//
//   * DIFFICULTY is a property of the PLAYER — the preset table below.
//   * PHASE is a property of the NARRATIVE — `FGNDifficultyPhaseEscalation`,
//     a multiplier row per EGNSceneId.
//
// The phase row scales exactly the five axes AI_TUNING §D.2 authored —
// Speed, HearingRange, AttackDistance, FlashlightScareTime, WanderRadius —
// plus the start state. It deliberately has NO threshold or timer multipliers:
// the model doc gives no numbers for those, and inventing some would be the
// fabrication this project's docs rules exist to prevent. Thresholds and
// timers are moved by the difficulty preset alone.
//
// Phase 1 (Park) is the identity row — every scale 1.00 — which is what makes
// "Normal on Park" the shipped night, tested rather than asserted.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNGameTypes.h"
#include "GNDifficultyProfile.generated.h"

/**
 * The four difficulty tiers.
 *
 * The NAMES come from Research/AI_TUNING.md §B.0: "The four difficulty names
 * (Easy / Normal / Horror / Nightmare) are mine — the GDD has no difficulty
 * tiers anywhere." So the model doc is the authority for the naming, and
 * Research/DIFFICULTY_MODEL.md §4 uses the same four columns (its rain-masking
 * table at :221 is the per-tier 0.60 / 0.75 / 0.85 / 0.95 already shipped as
 * `AGrandpaNightGameMode::RainMaskingFactor`, GrandpaNightGameMode.h:234).
 *
 * ⛔ ORDER IS PART OF THE CONTRACT: Easy < Normal < Horror < Nightmare in
 * difficulty. Ordering only — not every field is monotonic in it (the model
 * doc's own threshold columns are not: Easy and Nightmare both sit at 0.22
 * because Easy's lesson is "he hears you" and Nightmare's is "every input
 * costs"; Normal 0.30 is the highest). Do not "fix" the thresholds to be
 * monotonic; that would be redesigning the doc's curve.
 */
UENUM(BlueprintType)
enum class EGNDifficulty : uint8
{
	Easy		UMETA(DisplayName = "Easy"),
	Normal		UMETA(DisplayName = "Normal (the shipped night)"),
	Horror		UMETA(DisplayName = "Horror"),
	Nightmare	UMETA(DisplayName = "Nightmare")
};

/**
 * One difficulty row: every threat-tuning value that moves with difficulty.
 *
 * FIELD SOURCES, ALL MEASURED 2026-12-08 IN THIS TREE:
 *   * `GNThreat.h` — the UPROPERTY defaults on AGNThreat. The Normal column of
 *     this struct equals them exactly, and the test reads them off the CDO.
 *   * `GNThreat.cpp:909` (`SetMaxAge(4.0f)`), `:2331`, `:2340`, `:2345`,
 *     `:2346`, `:2363` — the six state-machine literals AI_TUNING §A.3 lists
 *     as H2-H7. These are NOT UPROPERTYs yet (AI_TUNING §F.1 item 10 is the
 *     promotion), so the test pins them as restated literals and says so.
 *   * `GrandpaNightGameMode.h:234` — RainMaskingFactor 0.75, the one shipped
 *     number of the rain mechanic (applied to emitted loudness in
 *     GNCharacter.cpp:2338-2347, not to the hearing threshold as AI_TUNING
 *     §D.4 originally proposed — the shipped axis wins, recorded in the field
 *     comment below).
 *
 * A field at 0.0f means "nobody authored this" — every field is required to be
 * > 0 and the test sweeps the struct by REFLECTION so a field added later
 * without a value fails without anyone updating the test.
 */
USTRUCT(BlueprintType)
struct GRANDPANIGHT_API FGNDifficultyPreset
{
	GENERATED_BODY()

	// ------------------------------------------------------------------
	// Perception
	// ------------------------------------------------------------------

	/** Loudness at or above which a noise promotes Wander -> Stalk.
	 *  Shipped Normal 0.30 — GNThreat.h:50. Compared against
	 *  FAIStimulus::Strength at GNThreat.cpp:1893; the three gaits straddle it
	 *  (crouch 0.2475 below, walk 0.55 above). Easy 0.22 / Horror 0.26 /
	 *  Nightmare 0.22 — AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Perception")
	float StalkHearingThreshold = 0.0f;

	/** Loudness at or above which a noise promotes straight to Charge.
	 *  Shipped Normal 0.75 — GNThreat.h:66, gate at GNThreat.cpp:1891-1892
	 *  (a sprint emits 1.65). Easy 0.60 / Horror 0.62 / Nightmare 0.55 —
	 *  AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Perception")
	float ChargeHearingThreshold = 0.0f;

	/** Base hearing range in cm, before loudness scaling. Audible distance is
	 *  `HearingRangeCm * Loudness` — linear (AISense_Hearing.cpp:147).
	 *  Shipped Normal 4000 — GNThreat.h:99, applied at GNThreat.cpp:908 and
	 *  re-applied in BeginPlay at :1475. The GDD-target row is 7273; see the
	 *  file header for why this table anchors on the shipped 4000 instead.
	 *  Easy 3000 / Horror 4400 / Nightmare 4960 = the doc's −25/+10/+24 %. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Perception")
	float HearingRangeCm = 0.0f;

	/** How long a heard stimulus keeps refreshing his fix, in seconds — the
	 *  "perception refresh" window. Shipped Normal 4.0 — the literal passed to
	 *  HearingConfig->SetMaxAge at GNThreat.cpp:909. Not a UPROPERTY yet.
	 *  Easy 5.0 / Horror 4.0 / Nightmare 5.0 — AI_TUNING.md §B.5 (a longer
	 *  memory is easier: he keeps a stale fix longer). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Perception")
	float HearingMaxAgeSeconds = 0.0f;

	/** Multiplier on EVERY footstep and landing the player emits.
	 *  Shipped Normal 0.75 — `AGrandpaNightGameMode::RainMaskingFactor`,
	 *  GrandpaNightGameMode.h:230-234, whose comment already names this table:
	 *  "A future difficulty preset writes RainMaskingFactor", and "0.75 = the
	 *  Normal column of DIFFICULTY_MODEL.md:221; the other presets there are
	 *  0.60 / 0.85 / 0.95". So Easy 0.60 / Horror 0.85 / Nightmare 0.95.
	 *  ⚠ AXIS: the shipped mechanic multiplies LOUDNESS
	 *  (GNCharacter.cpp:2338-2347), which AI_TUNING.md §D.4's adopted proposal
	 *  put on the THRESHOLD instead. The shipped axis is what exists and what
	 *  this value feeds; do not re-point it without changing the character. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Perception")
	float RainMaskingFactor = 0.0f;

	// ------------------------------------------------------------------
	// Movement speeds (cm/s)
	// ------------------------------------------------------------------

	/** Patrol speed. Shipped Normal 170 — GNThreat.h:146, applied in
	 *  SetState at GNThreat.cpp:1640. Easy 150 / Horror 190 / Nightmare 210 —
	 *  AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Movement")
	float WanderSpeedCmPerSec = 0.0f;

	/** Creep speed while stalking. Shipped Normal 260 — GNThreat.h:166,
	 *  applied at GNThreat.cpp:1644 (also the Retreat speed, :1683).
	 *  Easy 230 / Horror 300 / Nightmare 340 — AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Movement")
	float StalkSpeedCmPerSec = 0.0f;

	/** Run speed while charging. Shipped Normal 520 — GNThreat.h:170,
	 *  applied at GNThreat.cpp:1648. Easy 440 / Horror 600 / Nightmare 680 —
	 *  AI_TUNING.md §B.1. A charge must stay faster than a stalk in every
	 *  row, or the escalation the player sees is a lie; the test asserts it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Movement")
	float ChargeSpeedCmPerSec = 0.0f;

	// ------------------------------------------------------------------
	// Radii (cm)
	// ------------------------------------------------------------------

	/** "He has you" radius: the proximity kill at GNThreat.cpp:2320 and the
	 *  Charge move acceptance radius (:2082-2083). Shipped Normal 220 —
	 *  GNThreat.h:103. Easy 260 / Horror 200 / Nightmare 180 — AI_TUNING.md
	 *  §B.1 (harder = tighter). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Radii")
	float AttackDistanceCm = 0.0f;

	/** How close a Stalk creep must get before it counts as "arrived" and he
	 *  listens again — the Stalk MoveTo acceptance radius,
	 *  GNThreat.cpp:2061-2062. Shipped Normal 440 — GNThreat.h:59 (decoupled
	 *  from AttackDistance by BUG-T3; must stay > AttackDistanceCm in every
	 *  row or "arrived" means "already killed you"). Easy 500 / Horror 380 /
	 *  Nightmare 320 — AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Radii")
	float StalkAcceptanceRadiusCm = 0.0f;

	/** Patrol disc radius around his spawn (planar X/Y, Z forced to 0 —
	 *  GNThreat.cpp:2027-2028). Shipped Normal 1800 — GNThreat.h:41.
	 *  Easy 2400 / Horror 1400 / Nightmare 1000 — AI_TUNING.md §B.1 (smaller =
	 *  less cover from standing still). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Radii")
	float WanderRadiusCm = 0.0f;

	/** How far he tries to put between himself and the beam when blinded.
	 *  Shipped Normal 2400 — GNThreat.h:136; realised over the {1.0, 0.5,
	 *  0.25} ladder, so the actual distance may be 2400, 1200 or 600. Easy
	 *  2000 / Horror 2600 / Nightmare 2800 — AI_TUNING.md §B.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Radii")
	float RetreatDistanceCm = 0.0f;

	// ------------------------------------------------------------------
	// Flashlight
	// ------------------------------------------------------------------

	/** Beam-in-his-face kill radius. 900 at EVERY tier — GNThreat.h:107 and
	 *  GDD.md:41's "< 9 m" rule. 🔒 GDD-PINNED, NOT A DIFFICULTY KNOB
	 *  (AI_TUNING.md §B.4: "A difficulty that made the light safe at 9 m would
	 *  be contradicting the design"). The test asserts all four rows are equal
	 *  AND equal to the CDO. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Flashlight")
	float FlashlightLethalRangeCm = 0.0f;

	/** Vertical extent of the lethal volume, cm. Shipped 900 —
	 *  GNThreat.h:124, where it is non-binding on flat ground (a 3D distance
	 *  of ≤ 900 already implies |dZ| ≤ 900). 900 at every tier; the Tower's
	 *  300 is a PER-LEVEL override (AI_TUNING.md §B.4), not a difficulty
	 *  value, so it does not belong in this table. The test asserts the four
	 *  rows agree. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Flashlight")
	float FlashlightVerticalLethalRangeCm = 0.0f;

	/** Cosine of the half-angle of the gameplay beam cone. Shipped Normal
	 *  0.925 (~22.3°) — GNThreat.h:115. Easy 0.900 / Horror 0.940 /
	 *  Nightmare 0.950 — AI_TUNING.md §B.1. Every row stays wider than the
	 *  13.5° visual spot or aiming lies. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Flashlight")
	float FlashlightBeamDotThreshold = 0.0f;

	/** How long the beam must stay on him at range before he retreats.
	 *  Shipped Normal 1.2 s — GNThreat.h:128, compared at
	 *  GNThreat.cpp:2282. Easy 1.8 / Horror 0.9 / Nightmare 0.6 —
	 *  AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Flashlight")
	float FlashlightScareTimeSeconds = 0.0f;

	// ------------------------------------------------------------------
	// State timers (seconds) — the state machine's durations
	// ------------------------------------------------------------------

	/** Post-retreat dormancy. Shipped Normal 8.0 — GNThreat.h:132, read at
	 *  GNThreat.cpp:2371 and as the re-stalk half-life at :1908. Easy 10.0 /
	 *  Horror 6.0 / Nightmare 4.0 — AI_TUNING.md §B.1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Timers")
	float RetreatDurationSeconds = 0.0f;

	/** How long a Wanderer remembers a noise before forgetting it.
	 *  Shipped Normal 16.0 — the literal at GNThreat.cpp:2331 (AI_TUNING H3;
	 *  not a UPROPERTY yet). Easy 20.0 / Horror 13.0 / Nightmare 10.0 —
	 *  AI_TUNING.md §B.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Timers")
	float WanderForgetTimeSeconds = 0.0f;

	/** How long a Stalk lasts before it goes cold. Shipped Normal 14.0 — the
	 *  literal at GNThreat.cpp:2340 (H4). Easy 18.0 / Horror 11.0 /
	 *  Nightmare 8.0 — AI_TUNING.md §B.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Timers")
	float StalkGiveUpTimeSeconds = 0.0f;

	/** Stalk -> Charge commit delay on a stale noise. Shipped Normal 2.0 —
	 *  the literal at GNThreat.cpp:2345 (H5). Easy 3.0 / Horror 1.5 /
	 *  Nightmare 1.0 — AI_TUNING.md §B.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Timers")
	float StalkCommitDelaySeconds = 0.0f;

	/** Silence window that makes a heard spot "cold". Shipped Normal 3.0 —
	 *  the literal at GNThreat.cpp:2346 (H6). Easy 4.0 / Horror 2.5 /
	 *  Nightmare 2.0 — AI_TUNING.md §B.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Timers")
	float NoiseSilenceWindowSeconds = 0.0f;

	/** How long a Charge runs before giving up. Shipped Normal 12.0 — the
	 *  literal at GNThreat.cpp:2363 (H7; the measured 12.014 s charge in
	 *  _staging\w92_runC.log:2089 matches it). Easy 15.0 / Horror 10.0 /
	 *  Nightmare 8.0 — AI_TUNING.md §B.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Timers")
	float ChargeTimeoutSeconds = 0.0f;
};

/**
 * One narrative phase's multiplier row — AI_TUNING.md §D.2's table.
 *
 * A multiplier, not a value, so the two axes stay orthogonal: difficulty is a
 * property of the player, phase is a property of the story. The row is applied
 * to the difficulty preset's values, never instead of them.
 *
 * ⚠ `[PROPOSED]` — every number in §D.2 is the model doc's proposal; none of
 * this is wired into the product yet. Phase 1 is the identity row, so the
 * shipped Park night is unchanged at Normal by construction.
 */
USTRUCT(BlueprintType)
struct GRANDPANIGHT_API FGNDifficultyPhaseEscalation
{
	GENERATED_BODY()

	/** Multiplies Wander/Stalk/Charge speeds. Phase 1 1.00, Phase 2 1.10,
	 *  Phase 3 1.00, Phase 4 0.95 — AI_TUNING.md §D.2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Phase")
	float SpeedScale = 1.0f;

	/** Multiplies HearingRangeCm. The doc's one cut for Phase 2 (0.85 —
	 *  "goes by ear indoors, less precise") and the hardest number in the game
	 *  for Phase 4 (0.60). Phase 3 0.70. AI_TUNING.md §D.2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Phase")
	float HearingRangeScale = 1.0f;

	/** Multiplies AttackDistanceCm. Phase 3 0.55 (121 cm at Normal — below
	 *  the 420 cm tower deck pitch, so a mis-prompted proximity kill cannot
	 *  cross a floor). Phase 4 0.80. AI_TUNING.md §D.2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Phase")
	float AttackDistanceScale = 1.0f;

	/** Multiplies FlashlightScareTimeSeconds. Phase 2 0.60 — the GDD's
	 *  "фонарик почти бесполезен" indoors (0.72 s at Normal). AI_TUNING.md
	 *  §D.2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Phase")
	float FlashlightScareTimeScale = 1.0f;

	/** Multiplies WanderRadiusCm. Phase 2 0.55 (the GDD's "меньше ходит"),
	 *  Phase 3 0.40, Phase 4 0.30. AI_TUNING.md §D.2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Phase")
	float WanderRadiusScale = 1.0f;

	/** The state he is in when the phase starts. Wander for Phases 1-3;
	 *  Retreat for Phase 4 — AI_TUNING.md §D.3: "Retreat-looping at the door;
	 *  effectively a fixed threat, not a patroller". Wander is 0 in
	 *  EGNThreatState, so this field is deliberately EXCLUDED from the
	 *  "everything is non-zero" sweep; the test checks it is one of the two
	 *  legal start states instead. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Difficulty|Phase")
	EGNThreatState StartState = EGNThreatState::Wander;
};

/**
 * The difficulty data layer: preset getters, phase getters, and the five
 * scale operations AI_TUNING §D.2 defines.
 *
 * NO GAME STATE LIVES HERE. Every function is static and pure; a preset is a
 * const table row. The consumer (AGNThreat / the GameMode / the settings menu)
 * is a follow-up lane and does not exist in this file.
 */
UCLASS()
class GRANDPANIGHT_API UGNDifficultyProfile : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	// ------------------------------------------------------------------
	// Preset access
	// ------------------------------------------------------------------

	/** C++ accessor: the preset row, by const reference, no copy. */
	static const FGNDifficultyPreset& GetPresetRef(EGNDifficulty Difficulty);

	/**
	 * The difficulty preset. Blueprint path of GetPresetRef, by value because
	 * a BlueprintPure cannot return a reference.
	 *
	 * An out-of-range value can only come from a corrupted save or a stale
	 * Blueprint default; it falls back to Normal, the shipped night, never to
	 * an all-zero struct (a zero hearing range is a deaf Grandpa, which would
	 * read as "difficulty broke the AI").
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static FGNDifficultyPreset GetPreset(EGNDifficulty Difficulty);

	/**
	 * The preset's stable id — "Easy" / "Normal" / "Horror" / "Nightmare".
	 *
	 * This is a PERSISTENCE AND LOG KEY, not a player-facing label: the menu
	 * lane localizes its own strings (the project already learned this at
	 * GNMenuActionName -> GNMenuTextForAction, GNMenuWidget.h). Do not render
	 * it directly on a Russian page.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static FName GetPresetId(EGNDifficulty Difficulty);

	/** Normal — the shipped night. The settings menu's "no choice made yet"
	 *  default and the value every test in GNDifficultyTests.cpp anchors on. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static EGNDifficulty GetDefaultDifficulty();

	// ------------------------------------------------------------------
	// Phase access
	// ------------------------------------------------------------------

	/** C++ accessor: the phase row, by const reference, no copy. */
	static const FGNDifficultyPhaseEscalation& GetPhaseEscalationRef(EGNSceneId Scene);

	/** The phase multiplier row for a narrative phase. Blueprint path. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static FGNDifficultyPhaseEscalation GetPhaseEscalation(EGNSceneId Scene);

	/**
	 * Which phase a level is, from its map name. Speaks both the clean form
	 * ("L_HomeDawn"), the PIE form ("UEDPIE_0_L_HomeDawn") and the package form
	 * ("/Game/GrandpaNight/Maps/L_HomeDawn.L_HomeDawn").
	 *
	 * ONE owner for the mapping. AGNThreat::ResolveSceneFromWorld calls this at
	 * BeginPlay, and a test can call it directly — so "does Home start in
	 * Retreat" is answerable without loading a level. Unknown names resolve to
	 * ParkNight, which is the identity row.
	 */
	static EGNSceneId SceneFromMapName(const FString& MapName);

	// ------------------------------------------------------------------
	// The five scale operations (AI_TUNING.md §D.2) — the ONLY place the
	// phase multiplication is written, so a consumer cannot invert it.
	// ------------------------------------------------------------------

	/** Phase speed multiplier applied to a preset speed (Wander/Stalk/Charge). */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static float ScaleSpeed(EGNSceneId Scene, float BaseSpeedCmPerSec);

	/** Phase hearing multiplier applied to a preset HearingRangeCm. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static float ScaleHearingRange(EGNSceneId Scene, float BaseRangeCm);

	/** Phase attack-radius multiplier applied to a preset AttackDistanceCm. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static float ScaleAttackDistance(EGNSceneId Scene, float BaseDistanceCm);

	/** Phase scare-time multiplier applied to a preset FlashlightScareTimeSeconds. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static float ScaleFlashlightScareTime(EGNSceneId Scene, float BaseSeconds);

	/** Phase patrol-radius multiplier applied to a preset WanderRadiusCm. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")
	static float ScaleWanderRadius(EGNSceneId Scene, float BaseRadiusCm);
};
