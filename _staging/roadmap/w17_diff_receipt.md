# w17 — G-4 difficulty data layer: receipt

**Lane:** `w17` difficulty-data. **Date:** 2026-12-08. **No build, no editor, no suite run**
(this lane's rules); nothing outside the four files listed below was written.

**Obligation:** G-4 in `_staging/roadmap/goal_closure_matrix.md:177` —
"DIFFICULTY_MODEL: difficulty selection + per-phase AI escalation … author the preset table +
per-phase curve … acceptance: a preset table in code + a test". Design authority:
`Research/DIFFICULTY_MODEL.md` (found; §4 table, :149-150 gap rows, :221 rain column),
`Research/AI_TUNING.md` §B/§B.5/§D.2/§D.4, `GDD.md:90-92` (40 m / 120 m / 9 m / 3 m rules),
`_staging/roadmap/docs_4_spec.md:59`, `_staging/roadmap/owner_rulings_2026-12-08.md` #7.

## Deliverables (all NEW files)

| File | Contents |
|---|---|
| `Source/GrandpaNight/GNDifficultyProfile.h` | `EGNDifficulty` (Easy/Normal/Horror/Nightmare), `FGNDifficultyPreset` (22 fields), `FGNDifficultyPhaseEscalation` (5 multipliers + start state), `UGNDifficultyProfile` (`UBlueprintFunctionLibrary`) with `GetPreset`, `GetPresetRef`, `GetPresetId`, `GetDefaultDifficulty`, `GetPhaseEscalation(Ref)`, and the five `Scale*` helpers |
| `Source/GrandpaNight/GNDifficultyProfile.cpp` | the four preset rows, four phase rows, the five scale operations |
| `Source/GrandpaNight/Tests/GNDifficultyTests.cpp` | 5 automation tests under `GrandpaNight.Difficulty.*` |
| `_staging/roadmap/w17_diff_receipt.md` | this receipt |

⛔ No existing file was touched: `GNThreat.*`, `GrandpaNightGameMode.*`, `GNGameUserSettings.*`,
`GNMenu*`, `Config/`, `Content/` are all untouched. The AI consumption, the selection UI and the
settings persistence are the follow-up lane; this is the data layer only.

## 1. Every field, its shipped value, and where it was measured (2026-12-08)

Preset field ← constant measured in this tree; **Normal = the shipped value** in every row.

| # | Preset field | Shipped (Normal) | Measured at | Easy / Horror / Nightmare source |
|---|---|---|---|---|
| 1 | `StalkHearingThreshold` | **0.30** | `GNThreat.h:50` | AI_TUNING.md §B.1: 0.22 / 0.26 / 0.22 |
| 2 | `ChargeHearingThreshold` | **0.75** | `GNThreat.h:66` | §B.1: 0.60 / 0.62 / 0.55 |
| 3 | `HearingRangeCm` | **4000** | `GNThreat.h:99`, applied `GNThreat.cpp:908`, re-applied `:1475` | §B.1's own scales −25/+10/+24 % on the shipped anchor: 3000 / 4400 / 4960 (see §6.1) |
| 4 | `HearingMaxAgeSeconds` | **4.0** | `GNThreat.cpp:909` `SetMaxAge(4.0f)` — literal, not a UPROPERTY | §B.5: 5.0 / 4.0 / 5.0 |
| 5 | `RainMaskingFactor` | **0.75** | `GrandpaNightGameMode.h:234` (its comment names this table and the 0.60/0.85/0.95 row) | DIFFICULTY_MODEL.md:221 |
| 6 | `WanderSpeedCmPerSec` | **170** | `GNThreat.h:146`, applied `GNThreat.cpp:1640` | §B.1: 150 / 190 / 210 |
| 7 | `StalkSpeedCmPerSec` | **260** | `GNThreat.h:166`, applied `:1644` (also Retreat, `:1683`) | §B.1: 230 / 300 / 340 |
| 8 | `ChargeSpeedCmPerSec` | **520** | `GNThreat.h:170`, applied `:1648` | §B.1: 440 / 600 / 680 |
| 9 | `AttackDistanceCm` | **220** | `GNThreat.h:103`; kill `GNThreat.cpp:2320`, Charge acceptance `:2082-2083` | §B.1: 260 / 200 / 180 |
| 10 | `StalkAcceptanceRadiusCm` | **440** | `GNThreat.h:59`, applied `GNThreat.cpp:2061-2062` | §B.1: 500 / 380 / 320 |
| 11 | `WanderRadiusCm` | **1800** | `GNThreat.h:41`, used `GNThreat.cpp:2027-2028` | §B.1: 2400 / 1400 / 1000 |
| 12 | `RetreatDistanceCm` | **2400** | `GNThreat.h:136` | §B.5: 2000 / 2600 / 2800 |
| 13 | `FlashlightLethalRangeCm` | **900** (all four — GDD-pinned) | `GNThreat.h:107`; `GDD.md:91` «< 9 м» | same at every tier, AI_TUNING.md §B.4 |
| 14 | `FlashlightVerticalLethalRangeCm` | **900** (all four) | `GNThreat.h:124` | same at every tier; Tower 300 is a PER-LEVEL override (§B.4), not a difficulty value |
| 15 | `FlashlightBeamDotThreshold` | **0.925** | `GNThreat.h:115` | §B.1: 0.900 / 0.940 / 0.950 |
| 16 | `FlashlightScareTimeSeconds` | **1.2** | `GNThreat.h:128`, compared `GNThreat.cpp:2282` | §B.1: 1.8 / 0.9 / 0.6 |
| 17 | `RetreatDurationSeconds` | **8.0** | `GNThreat.h:132`, read `GNThreat.cpp:2371` and as re-stalk half-life `:1908` | §B.1: 10 / 6 / 4 |
| 18 | `WanderForgetTimeSeconds` | **16.0** | literal `GNThreat.cpp:2331` | §B.5: 20 / 13 / 10 |
| 19 | `StalkGiveUpTimeSeconds` | **14.0** | literal `GNThreat.cpp:2340` | §B.5: 18 / 11 / 8 |
| 20 | `StalkCommitDelaySeconds` | **2.0** | literal `GNThreat.cpp:2345` | §B.5: 3 / 1.5 / 1 |
| 21 | `NoiseSilenceWindowSeconds` | **3.0** | literal `GNThreat.cpp:2346` | §B.5: 4 / 2.5 / 2 |
| 22 | `ChargeTimeoutSeconds` | **12.0** | literal `GNThreat.cpp:2363` | §B.5: 15 / 10 / 8 |

Phase rows (5 multipliers + start state), AI_TUNING.md §D.2/§D.3:

| Phase (EGNSceneId) | Speed × | Hearing × | Attack × | ScareTime × | WanderRadius × | Start state |
|---|---|---|---|---|---|---|
| ParkNight | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | Wander |
| FactoryNight | 1.10 | 0.85 | 1.00 | 0.60 | 0.55 | Wander |
| TowerNight | 1.00 | 0.70 | 0.55 | 1.00 | 0.40 | Wander |
| HomeDawn | 0.95 | 0.60 | 0.80 | 1.00 | 0.30 | Retreat (§D.3) |

## 2. "Normal reproduces the shipped night" — how it is proven

`GrandpaNight.Difficulty.NormalIsTheShippedNight`, in two explicitly different strengths:

* **Half A — CDO-BOUND, 16 of 22 fields.** The test compares the Normal row against
  `GetDefault<AGNThreat>()` / `GetDefault<AGrandpaNightGameMode>()` live on the CDOs (fields
  1-3, 5-17 above; `RainMaskingFactor` on the GameMode CDO). Editing a **product** default
  without editing the preset row turns this red — sabotage S2 proves that by touching
  `GNThreat.h`, not this lane's files.
* **Half B — RESTATED LITERALS, 6 fields** (4, 18-22). `GNThreat.cpp:909/:2331/:2340/:2345/
  :2346/:2363` are literals inside `AGNThreat::TransitionCheck`/the constructor with **no
  UPROPERTY**, so no CDO can see them (AI_TUNING §A.3 H2-H7; promotion is §F.1 item 10).
  Half B pins the TABLE to the measured literal; it cannot fail if the product literal moves.
  It is a documentation pin, not a binding, and the test file says so. When the promotion
  lands, these six convert to CDO reads.

Additionally `PhaseEscalationMatchesTheModel` asserts the Park row is the identity through the
production `Scale*` helpers, so *Normal × Park* is the shipped night **by construction** too.

## 3. Tests (5, all `GrandpaNight.Difficulty.*`, headless-safe: Editor + Commandlet, `-nullrhi`)

| Test | Asserts |
|---|---|
| `PresetFieldsAreAuthored` | every float field of every row > 0, swept by **reflection** (22×4 preset + 5×4 phase), with an instrument-proof count assertion so a broken iterator cannot pass vacuously |
| `NormalIsTheShippedNight` | §2 above (16 CDO-bound + 6 restated literals) |
| `PresetOrdering` | the families the model doc actually makes monotonic (hearing range and speeds rise; attack/acceptance/wander radii, scare time and all timers fall; rain factor and beam-dot rise), plus per-row structure: charge > stalk > wander speed, kill radius < stalk acceptance radius, gameplay beam cone wider than the 13.5° visual spot (`GNThreat.h:109-113`). The two hearing THRESHOLDS are deliberately NOT asserted monotonic — §B.1's own columns are 0.22/0.30/0.26/0.22 |
| `PhaseEscalationMatchesTheModel` | all four phase rows exactly, start states, every scale > 0, legality (Wander/Retreat), Park identity via the `Scale*` helpers, and the products the doc names: Factory hearing 3400 / speed 572 / scare 0.72 / radius 990, Tower attack 121, Home hearing 2400 |
| `IdentityAndGddPins` | 900 kill radius at every tier and equal to the CDO; ids distinct and stable; default = Normal; out-of-range enum falls back to Normal; `GetPreset` (by value) agrees with `GetPresetRef` (const ref) |

## 4. Sabotage recipes (the build lane executes these; each is a one-line revert)

| # | One-line change | Expected red |
|---|---|---|
| S1 | `.cpp` `MakeNormal()`: `P.AttackDistanceCm = 220.0f;` → `260.0f;` | `NormalIsTheShippedNight` — `Normal.AttackDistanceCm == GNThreat.h:103` |
| S2 | **PRODUCT side:** `GNThreat.h:103` `float AttackDistance = 220.0f;` → `260.0f;` | same test, same message, **without touching this lane's files** — the binding proof. Revert after |
| S3 | `.cpp` `MakeNormal()`: `P.ChargeTimeoutSeconds = 12.0f;` → `0.0f;` | `PresetFieldsAreAuthored` — `Normal.ChargeTimeoutSeconds is authored (> 0)` |
| S4 | `.cpp` `MakeEasy()`: `P.HearingRangeCm = 3000.0f;` → `5000.0f;` | `PresetOrdering` — `HearingRangeCm rises with difficulty` |
| S5 | `.cpp` `MakeNightmare()`: `P.ChargeSpeedCmPerSec = 680.0f;` → `300.0f;` | `PresetOrdering` — charge-speed chain and/or `a charge is faster than a stalk` |
| S6 | `.cpp` `GetPhaseEscalationRef`: Park row first arg `1.00f` → `1.05f` | `PhaseEscalationMatchesTheModel` — `Park speed identity` |
| S7 | `.cpp` `ScaleHearingRange` body → `return BaseRangeCm;` | `PhaseEscalationMatchesTheModel` — `Factory hearing 4000 x 0.85 = 3400` |
| S8 | `.cpp` Home row `EGNThreatState::Retreat` → `EGNThreatState::Wander` | `PhaseEscalationMatchesTheModel` — `Home starts in the authored state` |
| S9 | `.cpp` `MakeEasy()`: `P.FlashlightLethalRangeCm = 900.0f;` → `800.0f;` | `IdentityAndGddPins` — `Easy keeps the GDD-pinned 9 m kill radius` |
| S10 | add `UPROPERTY(...) float NewKnob = 0.0f;` to `FGNDifficultyPreset` | `PresetFieldsAreAuthored` — new field not authored, and the count assertion (22×4) red |

## 5. Decisions and divergences, recorded rather than buried

1. **`HearingRangeCm` Normal = 4000, not AI_TUNING §B.1's 7273.** 7273 is the GDD-target that
   makes 40 m/120 m true; the SHIPPED default is 4000 and `GNThreat.h:94-99` says raising it is
   an editor-side PIE decision ("Do not fold the two"). The brief's contract is
   Normal == shipped, so Normal = 4000. Easy/Horror/Nightmare use §B.1's own stated scales
   (−25 % / +10 % / +24 %) applied to the shipped 4000 → **3000 / 4400 / 4960**, preserving the
   doc's ratios. If the AI lane later applies 7273, all four rows move together.
2. **The four names are the model doc's.** AI_TUNING.md §B.0: "The four difficulty names
   (Easy / Normal / Horror / Nightmare) are mine — the GDD has no difficulty tiers anywhere."
   The GDD itself (`GDD.md:90-92`) pins only the 40 m / 120 m / 9 m / 3 m rules, which the
   Normal row reproduces.
3. **Rain masking: shipped axis is LOUDNESS, not threshold.** The shipped implementation is
   `AGrandpaNightGameMode::RainMaskingFactor` (0.75) multiplying emitted loudness
   (`GNCharacter.cpp:2338-2347`), while AI_TUNING §D.4 proposed a threshold scale. The shipped
   mechanism wins; the field documents the axis. The 0.60/0.85/0.95 row is the one
   `GrandpaNightGameMode.h:231-232` itself cites.
4. **Phase rows carry exactly §D.2's five scales + start state.** The doc gives no
   threshold/timer phase multipliers, and inventing them would be fabrication. Thresholds and
   timers move by difficulty (preset) only. `[PROPOSED]` — the phase table is not wired into
   the product either.
5. **`StalkHearingThreshold` is not monotonic on purpose** (0.22 / 0.30 / 0.26 / 0.22). Easy's
   lesson is "he hears you" and Nightmare's is "every input costs", so both sit at the bottom;
   Normal is the highest. The test documents rather than "fixes" this.
6. **GDD-pinned constants are not difficulty knobs.** 900 cm flashlight kill range is identical
   at every tier (`GDD.md:91`, AI_TUNING §B.4), and the Tower's 300 cm vertical bound is a
   per-level override, not a preset value. Both are tested as invariants.

## 6. What this lane did NOT do — and is therefore UNVERIFIED

* **No build, no editor, no automation run** (this lane's rules). Compile status, UHT status
  and the five tests' pass/fail are **UNVERIFIED**; the build lane owns the first execution.
  The new files add no module dependency (plain `Core/CoreUObject/Engine` symbols only) and
  declare no editor-only type, so `GNModuleBoundaryTests` is unaffected — that is reasoning,
  not a build result.
* **Consumption is not wired:** nothing reads `UGNDifficultyProfile` yet — `AGNThreat`,
  `AGrandpaNightGameMode`, `GNGameUserSettings` and the menu are untouched. A preset changes
  the night only once the follow-up lane applies it.
* **Six timer fields are not UPROPERTYs in the product** (see §2 Half B) — the promotion is
  AI_TUNING §F.1 item 10, owned by the AI lane.
* **No persistence and no UI**: `GetPresetId` exists as a stable key for the settings lane;
  no row, no save field, no localized label was added.

## 7. Evidence for this receipt (all read-only, bounded, run 2026-12-08)

`Read` of `Research/DIFFICULTY_MODEL.md` (289 lines), `Research/AI_TUNING.md` (1025 lines),
`GDD.md:35-48`/`:88-99`, `_staging/roadmap/docs_4_spec.md:40-84`,
`_staging/roadmap/goal_closure_matrix.md:177`, `_staging/roadmap/owner_rulings_2026-12-08.md:15`;
`Read` of `GNThreat.h` (413 lines) and `GNThreat.cpp` ranges `:1625-1664`, `:1870-1909`,
`:2260-2379`; `Grep` over `GNThreat.cpp`/`Source` for every constant name; engine signature
checks in `AutomationTest.h:2124-2142/2588/2742-2744` and `UnrealType.h:1678/2522`;
`GrandpaNightGameMode.h:205-246`; `GNCharacter.cpp:2328-2361`; brace balance of all three new
files. No log line is cited that was not re-read this session.

*End of receipt.*
