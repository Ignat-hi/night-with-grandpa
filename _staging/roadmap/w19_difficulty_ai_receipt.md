# W19 difficulty-ai receipt — difficulty consumption (GAP-7 follow-up)

Date: 2026-12-09. Lane: difficulty-ai. Base HEAD: `820b5bf`; all edits are in the working
tree and uncommitted. **No build, editor, UAT, game run, or git operation was executed** — the
lane ran read-only commands and source edits by rule. Compile status is therefore `UNVERIFIED`;
the gate build is the first compiler to see this code.

## 1. Files changed

| File | Delta | What |
|---|---|---|
| `Source/GrandpaNight/GNThreat.h` | +172/−… | consumer API, six timer UPROPERTYs, applied-state members |
| `Source/GrandpaNight/GNThreat.cpp` | +177/−… | resolution + apply-into-members, literals replaced |
| `Source/GrandpaNight/GNGameUserSettings.h` | +45 | `DifficultyPreset` UPROPERTY + accessors |
| `Source/GrandpaNight/GNGameUserSettings.cpp` | +45 | setter, defaults re-assert, GEngine guard |
| `Source/GrandpaNight/GNDifficultyProfile.h` | +12 | `SceneFromMapName` declaration |
| `Source/GrandpaNight/GNDifficultyProfile.cpp` | +51 | `SceneFromMapName` definition (PIE-prefix strip, leaf) |
| `Source/GrandpaNight/Tests/GNDifficultyTests.cpp` | +624/−81 | three consumption tests, sign-compare fix |

Ownership disclosure: `GNDifficultyProfile.h/.cpp` are outside the brief's literal
`Source/GrandpaNight/Difficulty/**` list — that directory does not exist; the data layer is
these flat files, and the one addition there is `SceneFromMapName`.

## 2. Wiring map (write site = `AGNThreat::ApplyDifficultyValues`, GNThreat.cpp:1586)

| Field | Write | Consumer |
|---|---|---|
| StalkHearingThreshold | :1603 | :2126 |
| ChargeHearingThreshold | :1604 | :2125, :2601 |
| HearingRangeCm (×phase) | :1605 | `HearingConfig->HearingRange` :1489 |
| HearingMaxAgeSeconds | :1606 | `SetMaxAge` :1497, :911 |
| WanderSpeedCmPerSec (×phase) | :1609 | :1868 |
| StalkSpeedCmPerSec (×phase) | :1610 | :1872, :1911 |
| ChargeSpeedCmPerSec (×phase) | :1611 | :1876 |
| AttackDistanceCm (×phase) | :1614 | :2328, :2566 |
| StalkAcceptanceRadiusCm | :1615 | :2307 |
| WanderRadiusCm (×phase) | :1616 | :2273 |
| RetreatDistanceCm | :1617 | :2436 |
| FlashlightLethalRangeCm | :1620 | :2504 |
| FlashlightVerticalLethalRangeCm | :1621 | :2505 |
| FlashlightBeamDotThreshold | :1622 | :2494 |
| FlashlightScareTimeSeconds (×phase) | :1623 | :2528 |
| RetreatDurationSeconds | :1627 | :2141, :2617 |
| WanderForgetTimeSeconds | :1628 | :2577 |
| StalkGiveUpTimeSeconds | :1629 | :2586 |
| StalkCommitDelaySeconds | :1630 | :2591 |
| NoiseSilenceWindowSeconds | :1631 | :2592 |
| ChargeTimeoutSeconds | :1632 | :2609 |
| Phase row StartState | :1594 | `SetState` :1474 |

Selection/persistence: `GNGameUserSettings.h:1710` `UPROPERTY(Config) DifficultyPreset =
Normal` → setter `.cpp:3933` (ordinal clamp, no SaveConfig of its own — the existing apply pass
owns the file) → `GetDifficultyPreset` (h:1928) ← `ApplyDifficultyProfile(const
UGNGameUserSettings*)` :1568 → BeginPlay :1467. `SetToDefaults` re-asserts Normal at `.cpp:3242`.
`GetGNSettings()` returns null without GEngine at `.cpp:838` (GameUserSettings.cpp:1123-1126
dereferences it unconditionally). Phase: `ResolveSceneFromWorld` :1538 →
`SceneFromMapName` (World.h:3014/4457), worldless fallback ParkNight.

Normal is a no-op: every member is written from the table, never from the member, so re-apply
cannot compound; Park is the identity row.

## 3. Tests added (`Tests/GNDifficultyTests.cpp`; flags are `-nullrhi`-eligible)

1. `GrandpaNight.Difficulty.NormalWritesTheShippedValues` (:738) — reflection sweep (21 own-class
   `EditAnywhere` floats; `RetreatNavSnapRadius` excluded by name) CDO vs fresh instance after
   `ApplyDifficultyValues(Normal, ParkNight)`; six promoted timers pinned 4/16/14/2/3/12.
   Sabotage (recorded, NOT executed): `WanderSpeed = ScaleSpeed(...) * 1.5f` → fails naming
   `WanderSpeed`.
2. `GrandpaNight.Difficulty.PhaseMultipliersReachTheConsumer` (:814) — Park identity; Factory
   572/3400/0.72/990/220; Tower attack 121/radius 720; Home hearing 2400/speed 494; no
   compounding; map-name forms incl. PIE/package/unknown; per-phase `GetAppliedStartState()`,
   Home = Retreat. Sabotage: drop `ScaleHearingRange` → Factory 4000≠3400; hardcode
   `AppliedStartState = Wander` → Home assert fails.
3. `GrandpaNight.Difficulty.SelectionPersistsThroughTheSettingsRoundTrip` (:959) — defaults
   Normal; Horror survives `SaveConfig(..., bAllowCopyToDefaultObject=false)` (Obj.cpp:3707/
   :3898-3904) + `GConfig->LoadFile` + fresh `LoadConfig`; bare section → Normal; ordinal 200 →
   Normal; `ApplyDifficultyProfile(Fake)` Horror→Nightmare→nullptr. Sabotage: delete the clamp;
   flip the UPROPERTY initialiser; swap the ternary arms at :1568.

## 4. Verification performed (reads only)

Engine source read in `E:\fortnite\UE_5.9`: World.h:3014/4457; Actor.cpp:723-736; Field.h:808;
AISenseConfig.h:48-49; Obj.cpp:3288/3707/3898-3904; GameUserSettings.cpp:609/1123-1126;
GameEngine.cpp:1252. Source anchors above re-read this session. Sign-compare fixed at
`Tests/GNDifficultyTests.cpp:564-567` (`uint32` counters; `UE_ARRAY_COUNT` is `size_t`,
Templates/UnrealTemplate.h:222). `GNGameUserSettings.cpp` already includes `Engine/Engine.h`
(:377) and the test file already includes `UObject/UnrealType.h` (:56) — no new include risk
there.

## 5. Known compile risks for the gate build

- New `UFUNCTION(BlueprintPure)` returns `EGNDifficulty`/`EGNSceneId`/`EGNThreatState`; all are
  `UENUM(BlueprintType) : uint8` (`GNGameTypes.h:15-33`, `GNDifficultyProfile.h:86-87`) — legal.
- `GNThreat.h:18` includes `GNDifficultyProfile.h` before `GNThreat.generated.h`; profile header
  has its own generated include. No cycle: profile does not include threat/settings.
- Six new `UPROPERTY(EditAnywhere)` timer floats in `GNThreat.h` — UHT regenerates the class;
  expect a normal UHT pass, no new macro constructs.
- `AppliedDifficulty`/`AppliedScene`/`AppliedStartState` are plain private members (not
  UPROPERTY) — no UHT surface.
- New static `UGNDifficultyProfile::SceneFromMapName` uses `UWorld::RemovePIEPrefix`; the .cpp
  includes `Engine/World.h`.
- Test file: new includes `Misc/ConfigCacheIni.h`, `HAL/FileManager.h`, `Misc/FileHelper.h`,
  `Misc/Paths.h`, `UObject/Package.h`, `UObject/UnrealType.h`, `GNGameUserSettings.h`.
- `UObject::SaveConfig` 4-arg call with `bAllowCopyToDefaultObject=false` — signature per
  Obj.cpp:3707 (read, not compiled).
- The test's reflection sweep depends on `AGNThreat::StaticClass()` iteration including
  private members; it does today (same mechanism existing pin tests use).

## 6. Ownership release + gaps

**RELEASED**: `Source/GrandpaNight/GNThreat.cpp`, `GNThreat.h`,
`GNGameUserSettings.h/.cpp`, `GNDifficultyProfile.h/.cpp`,
`Tests/GNDifficultyTests.cpp`. The physics-profile lane may take `GNThreat.*`; I will not edit
further unless asked.

Gaps: no UI (by brief); the no-argument `ApplyDifficultyProfile()` is covered by reading only
(invoking it in a test can lazily create/save the real GameUserSettings.ini); `StartState` wires
only the opening state (Home opens in Retreat, `RetreatDuration` :2617 returns it to Wander
after 12 s — §D.3 steady-state retreat loop not implemented); phase consumption exists only in
`AGNThreat` (GameMode's rain masking is untouched, outside ownership); PIE/packaged receipt for
the new `[GNLog] threat difficulty preset=…` line is owed.
