# L5 — Difficulty (G-4 / GAP-7) status audit

Lane L5, read-only audit, 2026-12-16, repo `E:\GNight`, branch `main`, HEAD `b8efc36`,
working tree carries the uncommitted w24 wave. Every claim below was re-measured this
session; `UNVERIFIED` marks what could not be measured. Only this file was written.

## 1. Verdict at a glance

| Area | Status | One-line summary |
|---|---|---|
| Storage (enum, UPROPERTY, default) | **PASS** | `EGNDifficulty` 4 tiers, `DifficultyPreset` `UPROPERTY(Config)`, default `Normal` |
| Persistence to disk | **PASS (wired in the engine save path; no product caller yet)** | `SetDifficultyPreset` clamps and logs but does **not** SaveConfig by design; a `SaveSettings()`/`SaveConfig` of the object writes the key, and the key is already on disk (`Saved/Config/WindowsEditor/GameUserSettings.ini:91`) |
| Consumption (AI) | **PASS (with 3 recorded residuals)** | `AGNThreat::ApplyDifficultyProfile()` runs once from `BeginPlay`, resolves preset + 4-map phase row, writes 21 tuning floats + start state, logs `[GNLog] threat difficulty preset=` |
| Tests | **PASS (8 tests)** | 5 data-layer (w17) + 3 consumption/persistence (w19); persistence-to-disk round trip and `ApplyDifficultyProfile(Settings)` end-to-end are both covered; no-arg BeginPlay overload is deliberately not invoked |
| Selection UI | **ABSENT** | 0 hits for difficulty/Сложность in `GNMenu*`; no `EGNMenuAction::Difficulty`, no `EGNSettingKind::Difficulty`, no `SetDifficultyPreset` caller in product code |
| ROADMAP / receipts wording | **STALE (partly)** | GAP-7 row and w17 receipt §6 still say consumption + persistence are not done; UI half is still true |

---

## 2. Storage

### 2.1 Enum
- `Source/GrandpaNight/GNDifficultyProfile.h:86-93` — `UENUM(BlueprintType) enum class EGNDifficulty : uint8 { Easy, Normal, Horror, Nightmare }` (ordinals 0/1/2/3; `Normal` DisplayName "Normal (the shipped night)"). Ordering is contract per the doc block `:79-84`.
- `Source/GrandpaNight/GNDifficultyProfile.cpp:232-253` — `GetPresetRef` maps all four ordinals; out-of-range falls back to `Normal` (`:246-251`).
- `:260-270` — `GetPresetId` returns stable ids `Easy`/`Normal`/`Horror`/`Nightmare`.
- `:272-276` — `GetDefaultDifficulty()` returns `EGNDifficulty::Normal`.

### 2.2 Settings field + config key
- `Source/GrandpaNight/GNGameUserSettings.h:1709-1710` —
  `UPROPERTY(Config, EditAnywhere, Category = "Gameplay") EGNDifficulty DifficultyPreset = EGNDifficulty::Normal;`
  Default is `Normal` in the UPROPERTY initialiser.
- `Source/GrandpaNight/GNGameUserSettings.h:546-547` — `UCLASS() class GRANDPANIGHT_API UGNGameUserSettings : public UGameUserSettings`. No `config=` override, so the config class is inherited: engine `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\GameFramework\GameUserSettings.h:37` `UCLASS(config=GameUserSettings, configdonotcheckdefaults, ...)` → file `GameUserSettings.ini`, section `[/Script/GrandpaNight.GNGameUserSettings]`.
- On-disk evidence (measured): `Saved/Config/WindowsEditor/GameUserSettings.ini:38` is the section header, `:91` reads `DifficultyPreset=Normal`. No `DefaultGameUserSettings.ini` exists in `Config/` (directory listing, 2026-12-16) and no template ini mentions `DifficultyPreset` (grep over `E:\GNight\**\*.ini`).
- Test-side section literal: `Source/GrandpaNight/Tests/GNDifficultyTests.cpp:1017-1018` writes a bare ini containing `[/Script/GrandpaNight.GNGameUserSettings]`.

### 2.3 Accessors and setter
- `Source/GrandpaNight/GNGameUserSettings.h:1921-1928` — `SetDifficultyPreset(EGNDifficulty)` (`UFUNCTION(BlueprintCallable)`) and `GetDifficultyPreset() const`.
- `Source/GrandpaNight/GNGameUserSettings.cpp:3933-3958` — implementation:
  - clamp `:3935-3944` (ordinal outside 0..`Nightmare` coerced to `Normal`);
  - **no SaveConfig** by design, comment `:3946-3953` (persistence rule: enclosing apply owns the file; cites the single SaveConfig in `ApplyNonResolutionSettings` and `ApplyAndSaveSettings`);
  - log `:3955-3957` `[GNLog] difficulty preset=%s ordinal=%d`.
- `Source/GrandpaNight/GNGameUserSettings.cpp:3238-3242` — `SetToDefaults` re-asserts `DifficultyPreset = EGNDifficulty::Normal`.
- `Source/GrandpaNight/GNGameUserSettings.cpp:828-843` — `GetGNSettings()` returns `nullptr` when `GEngine == nullptr` (guard added for the difficulty consumer; comment `:830-837`).
- Header comment `:1903-1920` explicitly states "STORAGE ONLY" and "NO UI YET".

### 2.4 Persistence mechanics
- Engine save path: `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\GameUserSettings.cpp:678-689` — `UGameUserSettings::SaveSettings()` calls `SaveConfig(CPF_Config, *GGameUserSettingsIni)` (line `:689`). Any `SaveConfig` of the object writes every `CPF_Config` property, including `DifficultyPreset`.
- UI-row precedent for a no-cvar setting: `Source/GrandpaNight/GNMenuSystem.cpp:3019-3045` — the `SubtitleScale` row arm calls `Settings.SetSubtitleScale(...)` then `Settings.SaveSettings()` (`:3037`, `:3041`) and returns early rather than falling into `ApplyAndSaveSettings()` (`:3052`).
- **No product caller calls `SetDifficultyPreset`**: repo-wide grep over `Source/` finds the definition (`GNGameUserSettings.cpp:3933`), declaration (`GNGameUserSettings.h:1922`), and tests only (`Tests/GNDifficultyTests.cpp:980,1034,1063,1070`). Consequently the setter's `[GNLog] difficulty preset=` line has **0 occurrences** in the logs scanned (`_staging/roadmap/w24`, `w23`, `w22`, `w19/logs`; the only grep hits without the `threat ` prefix were `.pyc` binary matches).
- Persistence to disk IS covered by test: `Tests/GNDifficultyTests.cpp:992-993` calls `SaveConfig(CPF_Config, *TempIni, GConfig, false)` to a real temp `.ini` in `Saved/` and asserts the file exists; `:1000-1012` loads it via `GConfig->LoadFile` + fresh `LoadConfig` and asserts `Horror` survives.

---

## 3. Consumption (AI)

### 3.1 Call site
- `Source/GrandpaNight/GNThreat.cpp:1495` — the **only production call site**: `ApplyDifficultyProfile();` inside `AGNThreat::BeginPlay` (before the first `SetState`, comment `:1491-1494`).
- `GNThreat.cpp:1585-1594` — no-arg overload delegates to `ApplyDifficultyProfile(UGNGameUserSettings::GetGNSettings())` (`:1593`).
- `GNThreat.cpp:1596-1612` — settings overload: reads `Settings->GetDifficultyPreset()` when non-null, else `UGNDifficultyProfile::GetDefaultDifficulty()` (`:1607-1609`), then `ApplyDifficultyValues(Difficulty, ResolveSceneFromWorld())` (`:1611`).
- `GNThreat.cpp:1567-1583` — `ResolveSceneFromWorld()`: `GetWorld()` null → `ParkNight` (`:1577-1581`), else `UGNDifficultyProfile::SceneFromMapName(World->GetMapName())` (`:1582`).
- `GNDifficultyProfile.cpp:278-321` — `SceneFromMapName` strips PIE prefix with `UWorld::RemovePIEPrefix` (`:292`), takes package leaf (`:294-304`), maps `L_FactoryNight`→Factory (`:306-309`), `L_TowerNight`→Tower (`:310-313`), `L_HomeDawn`→Home (`:314-317`), default → `ParkNight` (`:318-320`).

### 3.2 What is written
- `GNThreat.cpp:1614-1660` — `ApplyDifficultyValues(Difficulty, Scene)`:
  - stamps `AppliedDifficulty` and `AppliedScene` (`:1616-1617`), `AppliedStartState` from the phase row (`:1622`);
  - writes 21 float members from the preset × phase table: `StalkHearingThreshold`/`ChargeHearingThreshold` (`:1631-1632`), `HearingRange` scaled (`:1633`), `HearingMaxAge` (`:1634`), `WanderSpeed`/`StalkSpeed`/`ChargeSpeed` scaled (`:1637-1639`), `AttackDistance` scaled (`:1642`), `StalkAcceptanceRadius` (`:1643`), `WanderRadius` scaled (`:1644`), `RetreatDistance` (`:1645`), `FlashlightLethalRange`/`FlashlightVerticalLethalRange`/`FlashlightBeamDotThreshold` (`:1648-1650`), `FlashlightScareTime` scaled (`:1651-1652`), `RetreatDuration`/`WanderForgetTime`/`StalkGiveUpTime`/`StalkCommitDelay`/`NoiseSilenceWindow`/`ChargeTimeout` (`:1655-1660`). All reads come from the table, never from the member, so repeat calls do not compound (`:1624-1629`).
  - **Not consumed**: `FGNDifficultyPreset::RainMaskingFactor` (`GNDifficultyProfile.h:157-167`, values `GNDifficultyProfile.cpp:43,95,138,181`) is not applied here. It is GameMode-owned: `GrandpaNightGameMode.h:223,235` `RainMaskingFactor = 0.75f`, pushed to the pawn at `GrandpaNightGameMode.cpp:702` via `SetRainMaskingFactor` (`GNCharacter.cpp:2137-2142`). Confirmed by repo grep: no difficulty code touches it (residual recorded in `_staging/roadmap/w19_difficulty_ai_receipt.md:119-120`).
- `GNThreat.cpp:1502` — `SetState(AppliedStartState)` (Home opens in `Retreat`, `GNDifficultyProfile.cpp:335-336`).
- `GNThreat.cpp:1504-1525` — BeginPlay re-applies `HearingConfig->HearingRange = HearingRange` (`:1517`) and `HearingConfig->SetMaxAge(HearingMaxAge)` (`:1525`) after the difficulty write, then `ConfigureSense` (`:1540`).
- Log line: `GNThreat.cpp:1666-1670` — `[GNLog] threat difficulty preset=%s phase=%d speed=%.1f hearing=%.1f attack=%.1f scare=%.2f wander_radius=%.1f`.
- Getters: `Source/GrandpaNight/GNThreat.h:253-268` — `GetAppliedDifficulty()`, `GetAppliedScene()`, `GetAppliedStartState()` (all `UFUNCTION(BlueprintPure, Category = "Grandpa|Difficulty")`); private members `:579-589`. Declarations of the three apply functions: `:270-307`. Out-of-class callers in Source: tests only (`Tests/GNDifficultyTests.cpp:1066,1073,1080,1085`) — grep over `Source/` measured.

### 3.3 Runtime evidence measured this session
- Packaged Development build, Park: `_staging/roadmap/w12/probe_dev.log:1854` and `_staging/roadmap/w12/smoke_Development.log:1856` — `[GNLog] threat difficulty preset=Normal phase=0 speed=520.0 hearing=4000.0 attack=220.0 scare=1.20 wander_radius=1800.0`.
- PIE, Home: `_staging/roadmap/w19/logs/w19_cs03_20261209-215501Z.log:3733` — `preset=Normal phase=3 speed=494.0 hearing=2400.0 attack=176.0 scare=1.20 wander_radius=540.0` (matches Home row `GNDifficultyProfile.cpp:335-336`: 520×0.95=494, 4000×0.60=2400, 220×0.80=176, 1800×0.30=540).
- PIE, Park: `_staging/roadmap/w23/editor/logs/w23_skip_pie_20261210-141711Z.log:3683` (and `:3945`) — `preset=Normal phase=0 ...`.
- Phase 1 (Factory) and phase 2 (Tower) log lines found only in the automation run log `_staging/testrun_w23merged_nullrhi_nullrhi.log.copy:4719` (Factory: `speed=572.0 hearing=3400.0 attack=220.0 scare=0.72 wander_radius=990.0`) and `:4720` (Tower: `attack=121.0 wander_radius=720.0`), i.e. produced by the test's `ApplyDifficultyValues` calls (`Tests/GNDifficultyTests.cpp:846-865`), not by an editor/PIE run located in the bounded log search. A PIE/packaged run on `L_FactoryNight` / `L_TowerNight` showing the new log line is **UNVERIFIED** (not found in the logs searched).

### 3.4 Residuals (from the w19 receipt, re-checked)
- `_staging/roadmap/w19_difficulty_ai_receipt.md:116-121`:
  - no UI (by that lane's brief) — still true (§4);
  - no-arg `ApplyDifficultyProfile()` covered by reading only; the test deliberately avoids invoking it because it could create/save the real `GameUserSettings.ini` (`Tests/GNDifficultyTests.cpp:1087-1094`);
  - `StartState` wires only the opening state; Home's steady-state retreat loop after `RetreatDuration` returns to `Wander` (`:117-119`) — not implemented;
  - phase consumption is `AGNThreat`-only, GameMode rain masking untouched (`:119-120`) — confirmed by `RainMaskingFactor` grep above;
  - runtime receipt for the `[GNLog] threat difficulty preset=` line was owed at w19; now present for Park packaged/PIE and Home PIE (§3.3); Factory/Tower PIE still UNVERIFIED.

---

## 4. Tests — `Source/GrandpaNight/Tests/GNDifficultyTests.cpp`

8 `IMPLEMENT_SIMPLE_AUTOMATION_TEST` entries (grep measured):

| # | Test (automation name) | Line | What it asserts |
|---|---|---|---|
| 1 | `GrandpaNight.Difficulty.PresetFieldsAreAuthored` | `:107-108` | Reflection sweep of `FGNDifficultyPreset`: all 22 float fields > 0 in all 4 rows (`:115-142`, count assert `:138`); phase struct 5 float scale fields authored in all 4 rows (`:143-170`, count `:167`) |
| 2 | `GrandpaNight.Difficulty.NormalIsTheShippedNight` | `:188-189` | Normal equals the live CDOs for 16 fields (`GetDefault<AGNThreat>()` / `GetDefault<AGrandpaNightGameMode>()`, `:203-244`) plus 6 restated timer literals (`:256-266`) |
| 3 | `GrandpaNight.Difficulty.PresetOrdering` | `:285-286` | Monotonic families across tiers (`:302-352`), thresholds deliberately exempt; per-row structure charge>stalk>wander, kill radius<stalk acceptance, cone wider than 13.5° spot (`:362-374`) |
| 4 | `GrandpaNight.Difficulty.PhaseEscalationMatchesTheModel` | `:392-393` | Phase rows match model table (`:426-445`); Park identity and Factory/Tower/Home scaled values (`:460-503`) |
| 5 | `GrandpaNight.Difficulty.IdentityAndGddPins` | `:522-523` | 900 cm lethal radius pinned in all 4 rows + equals CDO (`:536-550`); distinct preset ids (`:552-573`); default is Normal (`:575-576`); out-of-range ordinal 200 falls back to Normal (`:578-587`); by-value vs ref getter agree (`:592-596`) |
| 6 | `GrandpaNight.Difficulty.NormalWritesTheShippedValues` | `:738-739` | Reflection sweep of 21 own-class `EditAnywhere` floats (excludes `RetreatNavSnapRadius`, `:637-694`); CDO before vs fresh `AGNThreat` after `ApplyDifficultyValues(Normal, ParkNight)` equal at all 21 (`:756-786`); six promoted timers pinned 4/16/14/2/3/12 (`:788-793`) |
| 7 | `GrandpaNight.Difficulty.PhaseMultipliersReachTheConsumer` | `:814-815` | Park identity on consumer (`:832-842`); Factory 572/3400/0.72/990/220 (`:846-858`); Tower 121/720 (`:861-865`); Home 2400/494 (`:867-871`); no compounding (`:875-878`); Nightmare preset fields (`:882-894`); all 4 map-name→phase mappings + `GetAppliedStartState()` (Home=Retreat only) (`:901-919`); PIE prefix / package path / unknown spellings (`:922-928`) |
| 8 | `GrandpaNight.Difficulty.SelectionPersistsThroughTheSettingsRoundTrip` | `:959-961` | Fresh object default Normal (`:977-978`); `SetDifficultyPreset(Horror)` stores (`:980-982`); `SaveConfig(...)` to temp `.ini` on disk + file exists (`:992-993`); `GConfig->LoadFile` + fresh `LoadConfig` → Horror (`:1000-1012`); bare section with no key → Normal (`:1015-1030`); ordinal 200 clamps to Normal (`:1034-1036`); `ApplyDifficultyProfile(Fake)` reads `Horror` then `Nightmare` then `nullptr` → default Normal and worldless scene Park (`:1063-1085`) |

Answers to the two explicit questions:
- **Does any test cover `SetDifficultyPreset` persistence to disk?** Yes — via the UObject `SaveConfig`/`LoadConfig` round trip against a real temp `.ini` (`Tests/GNDifficultyTests.cpp:992-1012`), not via the menu `SaveSettings()` path (no menu row exists).
- **Does any test cover `ApplyDifficultyProfile(UGNGameUserSettings*)` end-to-end?** Yes — `:1063-1085` drives the supplied-settings overload with two presets and the `nullptr` branch. The no-argument BeginPlay overload is deliberately not invoked; its body is `GetGNSettings()` + delegation (`GNThreat.cpp:1585-1594`), and the gap is stated in the test comment (`:1087-1094`).
- Compiled/run status in the current tree: all 8 test names appear in `_staging/testrun_w23merged_nullrhi_nullrhi.log.copy`; grep for `Result={Fail}` on a `Difficulty` line returns 0 matches there. The uncommitted w24 working tree was not built or run by this read-only lane — **UNVERIFIED** for this exact tree.

---

## 5. Selection UI — ABSENT

Measured:
- `Grep` over `Source/GrandpaNight/GNMenu*` for `Difficulty|Сложность|сложност` — **0 matches**.
- `EGNMenuAction` enum: `Source/GrandpaNight/GNMenuSystem.h:214-255` — values `None, Play, OpenSettings, Quit, Resume, AbandonNight, Back, NitsCalibration, ReturnToMenu, OpenControls, ResetRebinds, Credits` (11 actions + None). No `Difficulty`. `GNMenuActionName` `GNMenuSystem.cpp:494-510` mirrors the same 11; `GNMenuTextForAction` Russian table ends at Credits (`GNMenuWidget.cpp:1012-1057`).
- `EGNSettingKind` enum: `Source/GrandpaNight/GNMenuSystem.h:319-391` — ends at `SubtitleScale` (ordinal 17, DisplayName "Subtitle Size"); no `Difficulty`. Append-only rule documented at `:377-390` and `GNMenuSystem.cpp:2195-2213`.
- `GNMenuSystem.cpp`: `GNSettingKindName` (`:537-561`) has no difficulty arm; `GetDiscreteSettingRows` (`:2175-2215`) lists 16 kinds ending `SubtitleScale`; `DescribeSetting` switch starts `:2273` (SubtitleScale arm `:2772-2794`); `CommitRow` switch `:3019-3045` has SubtitleScale only; no `Difficulty` anywhere (grep `SubtitleScale|Difficulty` on `GNMenuSystem.cpp` returns only SubtitleScale lines).
- `GNMenuWidget.cpp`: `OptionEnumFor` (`:66-80`), `GNMenuEnglishLabel` (`:954-981`), `GNMenuTextForSetting` (`:1064-1143`), `GNMenuOptionEnglishLabel` (`:1249-1364`), `GNMenuOptionEnumText` (`:1366-1498`) — all have SubtitleScale arms, none has Difficulty.
- `GNGameUserSettings.h:1917-1920`: "⛔ NO UI YET ... the settings row is a menu-lane follow-up (it needs a localized label in two languages and a row band, and both belong to the menu, not here)."
- No production caller of `SetDifficultyPreset` (§2.4); the only way the selection can be non-Normal today is hand-editing `GameUserSettings.ini` or Blueprint/code calling the `UFUNCTION`.

---

## 6. Stale docs and receipts

### `docs/ROADMAP.md`
- **`:705`** (GAP-7 row) — quote:
  > "GAP-7 difficulty presets + per-phase escalation — ✅ owner ordered built; **data layer LANDED 2026-12-08 (w17: `GNDifficultyProfile.*` + 5 tests, working tree, uncompiled); AI consumption, selection UI and persistence are the follow-up lane, not done** (`w17_diff_receipt.md` §6)"
  
  Stale in three parts: test count is now **8** (`GNDifficultyTests.cpp` 8 IMPLEMENT_*); consumption and persistence **are done** (w19 lane, `_staging/roadmap/w19_difficulty_ai_receipt.md`); "uncompiled" is historical (tests present in the w23 suite log). Still true: selection UI is not done.
- **`:707`** — quote:
  > "the GAP-7 follow-ups (AI consumption, selection UI, persistence) are **not done**."
  
  Stale: AI consumption and persistence are done; only the selection UI remains.
- **`:787`** (receipt index row for `w17_diff_receipt.md`) — quote:
  > "... **5 tests**; ⛔ AI consumption, selection UI and persistence are the follow-up lane — not done"
  
  Stale: 8 tests now; consumption + persistence landed in w19; UI still owed.
- **§6.4 `Carried UNVERIFIED` (`docs/ROADMAP.md:599` onwards)** — grep shows **no** difficulty/GAP-7/G-4 mention in §6.4 (matches only at `:103`, `:217`, `:221`, `:524`, `:549`, `:705`, `:707`, `:787`, `:829`, `:833`; none is §6.4).
- `:524` (W13 history row) "Expected new tests ... +5 difficulty" is a dated 2026-12-08 history row; kept as history (current count 8).
- `:833` (w17 fold row) describes w17 only — historical.

### `_staging/roadmap/w17_diff_receipt.md` §6
- **`:143-145`** — quote:
  > "**Consumption is not wired:** nothing reads `UGNDifficultyProfile` yet — `AGNThreat`, `AGrandpaNightGameMode`, `GNGameUserSettings` and the menu are untouched. A preset changes the night only once the follow-up lane applies it."
  
  Stale for `AGNThreat` and `GNGameUserSettings`; still true for `AGrandpaNightGameMode` (rain masking) and the menu.
- **`:146-147`** — "Six timer fields are not UPROPERTYs in the product" — stale: promoted in `GNThreat.h` / consumed in `GNThreat.cpp:1655-1660` and pinned in `GNDifficultyTests.cpp:788-793`.
- **`:148-149`** — quote:
  > "**No persistence and no UI**: `GetPresetId` exists as a stable key for the settings lane; no row, no save field, no localized label was added."
  
  Stale for the save field (`DifficultyPreset` UPROPERTY `GNGameUserSettings.h:1710`, setter `GNGameUserSettings.cpp:3933`, ini key `Saved/Config/WindowsEditor/GameUserSettings.ini:91`); **still true for the UI** (no row, no localized label).
- `:138-139` — "No build, no editor, no automation run ... UNVERIFIED" — historical status of the w17 lane; superseded by later gates.

### Other registers
- `_staging/roadmap/goal_closure_matrix.md:177` — G-4 row still `OPEN — GAP`, says "0 hits for difficulty in ROADMAP.md"; `:220` — GAP-7 `OPEN`. Both stale (ROADMAP now has hits; consumption exists). Matrix predates the rulings per `docs/ROADMAP.md:707` note.
- `_staging/roadmap/w22/w22_status_audit.md` — **0 matches** for `difficulty` / `G-4` / `GAP-7` (grep measured); it neither mentions nor corrects this row.
- `_staging/roadmap/w19_difficulty_ai_receipt.md` — the current consumption/persistence receipt; §2 wiring map, §3 tests, §6 gaps. Line anchors in that receipt predate later edits (e.g. it says `ApplyDifficultyValues`, GNThreat.cpp:1586, currently `:1614`); cite it as history, cite current lines from this audit.

---

## 7. Remaining work (w25 spec — do NOT edit in this lane)

### 7.1 Owner/design decisions (must be chosen before or by the UI lane)
1. **Row label copy (RU/EN)**: English label and Russian label for the settings row. No existing row copy for difficulty was found in `Source/` (grep 0). Owner-facing (per `GNGameUserSettings.h:1918-1920`, label in two languages is a menu-lane follow-up).
2. **Option-column names**: `EGNDifficulty` UMETA DisplayNames are `Easy`, `Normal (the shipped night)`, `Horror`, `Nightmare` (`GNDifficultyProfile.h:89-92`). The menu keeps its own English/Russian option-label tables (`GNMenuWidget.cpp:1249-1364`, `:1366-1498`) because UMETA does not survive a cook (comment `:1235-1243`), and `NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata` fails if header DisplayName and table drift (`GNMenuWidgetTests.cpp:3706`, `:4061` census). Decide whether the option column reads `Normal` (and menu table overrides the long UMETA) or whether the long `Normal (the shipped night)` is shown; decide RU option labels (e.g. Лёгкая/Обычная/Хоррор/Кошмар — copy is a design choice).
3. **Placement in reading order**: `GetDiscreteSettingRows` is the spec (`GNMenuSystem.cpp:2195-2213`); the enum is append-only because ordinals are persisted. Appending after `SubtitleScale` is the mechanical/safe option; whether the row should instead sit earlier in reading order is a taste decision (the code's rule is to append to the list for the same ordinal-stability reason, `:2207-2213`).
4. **When the change takes effect / copy**: `GNGameUserSettings.h:1702-1707` documents that `AGNThreat` reads the selection in `BeginPlay`, so a mid-session change applies on the next spawned threat. If the UI needs to communicate "next night", that is copy/design; no code change is required for the documented behaviour.

### 7.2 Mechanical changes (exact anchors)
1. **`Source/GrandpaNight/GNMenuSystem.h`** — append `Difficulty` to `EGNSettingKind` **after** `SubtitleScale` (ordinal 18) with `UMETA(DisplayName = "...")`; do not insert mid-enum (rule at `:377-390`).
2. **`Source/GrandpaNight/GNMenuSystem.cpp`**
   - `GNSettingKindName` `:537-561` — add `case EGNSettingKind::Difficulty: return TEXT("Difficulty");`.
   - `GetDiscreteSettingRows` `:2175-2215` — append `EGNSettingKind::Difficulty` to the returned list.
   - `DescribeSetting` `:2257-2805` (place a case beside `SubtitleScale` `:2772-2794`) — populate `Row.OptionValues` with all four `EGNDifficulty` ordinals (`0..static_cast<int32>(EGNDifficulty::Nightmare)`), set `Row.SelectedIndex` from `Settings->GetDifficultyPreset()`; on `INDEX_NONE` fall back to the index of `EGNDifficulty::Normal` (ordinal 1, **not** 0 — `GNDifficultyProfile.h:89-92`), mirroring `:2785-2791`.
   - `CommitRow` `:2838+` — add `case EGNSettingKind::Difficulty` modelled on the `SubtitleScale` early-return arm `:3019-3045`: bounds-check the ordinal (`0..Nightmare`), call `Settings.SetDifficultyPreset(static_cast<EGNDifficulty>(Value));` then `Settings.SaveSettings();` (persistence — the setter itself does not save, `GNGameUserSettings.cpp:3946-3953`; `SaveSettings` → `SaveConfig` engine `GameUserSettings.cpp:678-689`), log `[GNLog] menu setting row=Difficulty value=%d applied=1`, `return true;`. Do **not** fall through to `ApplyAndSaveSettings()` / `DidLastApplyTakeEffect()` — the comment at `:3021-3029` explains why a no-cvar row must return early (false failure channel from the graphics apply).
3. **`Source/GrandpaNight/GNMenuWidget.cpp`**
   - `GNMenuWidgetPrivate::OptionEnumFor` `:66-80` — add `case EGNSettingKind::Difficulty: return StaticEnum<EGNDifficulty>();`.
   - `GNMenuEnglishLabel` `:954-981` — add English label case (decision 7.1.1).
   - `GNMenuTextForSetting` `:1064-1143` — add Russian label case (decision 7.1.1).
   - `GNMenuOptionEnglishLabel` `:1249-1364` — add option labels; `GNMenuOptionEnumText` `:1366-1498` — add Russian option labels if translated (SubtitleScale pattern `:1459-1488`).
   - No new `EGNMenuAction` is required: the settings page already iterates `GetDiscreteSettingRows()` (`GNMenuWidget.cpp:3138-3141`) and discrete-row clicks dispatch `SelectSetting` → `CommitRow`; `AddRow` is only for actions.
4. **Tests that will move (owned by the test/menu lane, not this one)**
   - `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp:3051-3074` — add `EGNSettingKind::Difficulty` to the `AllSettings[]` census; the reflected walk `:3089-3127` fails otherwise (`Censused == UE_ARRAY_COUNT(AllSettings)` `:3125-3126`).
   - `:3706` and `:4061` — option-enum census entries; add the `EGNDifficulty` row in the same shape (check the tuple fields at `:3700-3715` before editing).
   - `:3900-3904` — option-count branch currently `(Row.Kind == EGNSettingKind::SubtitleScale) ? 4 : 2`; a 4-option Difficulty row must join the `4` branch or the value-column test treats it as a 2-option row.
   - `:873-878` and `:5023-5027` — settings row counts derive from `GetDiscreteSettingRows().Num()`, so they follow automatically; page content height uses `GetRows().Num()` (`:5030-5037`) and is derived.
   - Add a dedicated menu test analogous to `NightWithGrandpa.Menu.Widget.SubtitleScalePersistsAndDraws` (`:5505-...`): `DescribeSetting` offers 4 options with selected index = persisted value, `SelectSetting`/`CommitRow` writes `SetDifficultyPreset` and persists via `SaveSettings`, out-of-range clamps, RU/EN labels present.
5. **Verification owed after the change**
   - Build + suite (new test count roster +1 or more, sabotage revert of the `SaveSettings()` call and of the `SetDifficultyPreset` call each must red).
   - A PIE/packaged write-back receipt: set the row, relaunch, read `Saved/Config/Windows/GameUserSettings.ini` key and the `[GNLog] threat difficulty preset=` line on the next night; also an editor/PIE run on `L_FactoryNight` and `L_TowerNight` to close the phase 1/2 runtime gap currently UNVERIFIED (§3.3).

### 7.3 Residuals outside the UI row (separate lanes)
- **Rain masking not driven by the preset** (`GNDifficultyProfile.h:157-167`; GameMode `GrandpaNightGameMode.h:223,235`, `GrandpaNightGameMode.cpp:702`) — needs `GrandpaNightGameMode.*` ownership to read the preset/phase and call `SetRainMaskingFactor`; the data column already exists so only the consumer is missing (`w19_difficulty_ai_receipt.md:119-120`).
- **Home steady-state retreat loop** — `StartState` only sets the opening state; after `RetreatDuration` the threat returns to `Wander` (`w19_difficulty_ai_receipt.md:117-119`).
- **Doc fold** — after the UI lands, update `docs/ROADMAP.md:705`, `:707`, `:787` and `_staging/roadmap/goal_closure_matrix.md:177,220`; until then the accurate status is: data layer PASS, consumption PASS (with residuals), persistence PASS (field + engine save path + on-disk key; no product caller yet), tests PASS (8), selection UI ABSENT.

---

*End of L5 audit.*
