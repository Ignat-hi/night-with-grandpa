# W25-L2 — Difficulty selection row (G-4 / GAP-7 selection UI)

**Lane:** W25-L2 · **Date:** 2026-12-17 · **HEAD at start:** `d7c8b3b` (branch `main`)
**Spec:** `_staging/roadmap/w24/audits/difficulty_status.md` §5–§7.

**Status:** edits applied to the four owned source files. **No build, no UBT, no editor, no PIE,
no test run was performed** (lane rule). Everything below is source-level evidence until the
merged gate builds and runs the suite.

**Files touched (owned list only):**
- `Source/GrandpaNight/GNMenuSystem.h`
- `Source/GrandpaNight/GNMenuSystem.cpp`
- `Source/GrandpaNight/GNMenuWidget.cpp`
- `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp`
- this receipt

No new `EGNMenuAction` was added: the settings page already iterates
`GetDiscreteSettingRows()`, and a discrete-row click dispatches `SelectSetting` → `CommitRow`.

---

## 1. Edits (file, line ranges as of this edit)

### `Source/GrandpaNight/GNMenuSystem.h`

| Lines | Change |
|---|---|
| 391–401 | Appended `EGNSettingKind::Difficulty UMETA(DisplayName = "Difficulty")` **after** `SubtitleScale` (ordinal 18, append-only rule kept). Doc comment records: discrete row over `EGNDifficulty`, persisted in `UGNGameUserSettings::DifficultyPreset`, read by `AGNThreat` in `BeginPlay`, no cvar so its `CommitRow` arm saves and returns early. |

### `Source/GrandpaNight/GNMenuSystem.cpp`

| Lines | Change |
|---|---|
| 559 | `GNSettingKindName` — `case EGNSettingKind::Difficulty: return TEXT("Difficulty");` |
| 2215–2220 | `GetDiscreteSettingRows` — `EGNSettingKind::Difficulty` appended after `SubtitleScale` (list position kept in step with the append-only enum). |
| 2803–2824 | `DescribeSetting` — new `case EGNSettingKind::Difficulty`: `Row.OptionValues` = `0..Nightmare` (4 values, ordinals 0–3); `SelectedIndex` from `Settings->GetDifficultyPreset()`; on `INDEX_NONE` falls back to the index of `EGNDifficulty::Normal` (ordinal 1, not Easy/0), mirroring the `SubtitleScale` arm. No blocker / `bSelectable = true` (the switch prologue sets it for all discrete rows). |
| 3077–3097 | `CommitRow` — new `case EGNSettingKind::Difficulty` modelled on the `SubtitleScale` early-return arm: bounds-check `0..Nightmare`, refusal token `difficulty-ordinal-out-of-range`, then `Settings.SetDifficultyPreset(static_cast<EGNDifficulty>(Value));` `Settings.SaveSettings();` log `[GNLog] menu setting row=%s value=%d applied=1`, `return true;`. Does **not** fall through to `ApplyAndSaveSettings()` / `DidLastApplyTakeEffect()` (no-cvar row; same reasoning as `SubtitleScale`). |

### `Source/GrandpaNight/GNMenuWidget.cpp`

| Lines | Change |
|---|---|
| 78 | `GNMenuWidgetPrivate::OptionEnumFor` — `case EGNSettingKind::Difficulty: return StaticEnum<EGNDifficulty>();` |
| 977 | `GNMenuEnglishLabel(EGNSettingKind)` — `"Difficulty"` (matches the new UMETA DisplayName). |
| 1143–1146 | `GNMenuTextForSetting` — Russian `"Сложность"`. |
| 1366–1378 | `GNMenuOptionEnglishLabel` — per-member authored English: `Easy`, `Normal (the shipped night)`, `Horror`, `Nightmare`. |
| 1508–1525 | `GNMenuOptionEnumText` — Russian table: `Лёгкая`, `Обычная`, `Хоррор`, `Кошмар` (via `GNMenuLocPrivate::Translate`, same shape as the `SubtitleScale` / `FrameGeneration` arms). |

### `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp`

| Lines | Change |
|---|---|
| 107–111 | Added includes: `CoreGlobals.h` (`GGameUserSettingsIni`), `HAL/FileManager.h` (`IFileManager`), `Misc/ConfigCacheIni.h` (`GConfig::UnloadFile`), `Misc/FileHelper.h` (`FFileHelper::LoadFileToString`), `Misc/Paths.h` (`FPaths::CreateTempFilename`). |
| 2919–2923 | `EnglishLabelsAgreeWithTheEnumMetadata` — added `Check(StaticEnum<EGNDifficulty>(), ...)` through `GNMenuTextForOption`, so the four English option strings are compared against the header's UMETA DisplayNames in this test too. |
| 3084–3088 | `EveryStringHasARussianTranslation` — `AllSettings[]` census gained `EGNSettingKind::Difficulty` (the reflected walk at ~:3098–3137 fails without it; also the non-product Russian ≠ English assertion applies). |
| 3721–3725 | `OptionColumnNamesEveryEnumRow` — `EnumRows[]` gained `{ EGNSettingKind::Difficulty, StaticEnum<EGNDifficulty>(), TEXT("EGNDifficulty"), true }`. |
| 3918–3924 | `OptionColumnNamesEveryEnumRow` — `Expected` Russian-difference branch: Difficulty joins the `4` branch (`FrameGeneration ? 3 : SubtitleScale ? 4 : Difficulty ? 4 : 2`). All four Russian strings differ from the English ones. |
| 4083 | `RowValueColumnCannotOverdrawItsLabel` — width-census `EnumRows[]` gained `{ EGNSettingKind::Difficulty, StaticEnum<EGNDifficulty>() }`. |
| 5639–5830 | New test `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws` (`FGNMenuDifficultyRowPersistsAndDraws`). |

New test coverage:
1. `GetDiscreteSettingRows()` contains `Difficulty`.
2. Copy: EN row label `Difficulty`, RU row label `Сложность`, RU ≠ EN; four option labels in both
   languages, each not empty, ordinal values `0..3`, and English equals the reflected UMETA
   DisplayName.
3. `DescribeSetting`: 4 options, `bSelectable == true`, `SelectedIndex` equals the persisted
   preset's ordinal for each of the four presets.
4. Out-of-range clamp: `SetDifficultyPreset(static_cast<EGNDifficulty>(200))` → `Normal`
   (ordinal 1) and `DescribeSetting().SelectedIndex == 1`, not Easy.
5. Commit: `SelectSetting(Difficulty, -1)` and `(…, 4)` refuse and leave the preset untouched;
   `SelectSetting(Difficulty, static_cast<int32>(EGNDifficulty::Horror))` returns true, the live
   `GetDifficultyPreset()` becomes `Horror`, `DescribeSetting().SelectedIndex == 2`, and the
   redirected ini written by `SaveSettings()` contains
   `[/Script/GrandpaNight.GNGameUserSettings]` and `DifficultyPreset=Horror`.

**Isolation in the new test:** `SelectSetting` → `CommitRow` → `Settings.SaveSettings()` is
engine `UGameUserSettings::SaveSettings()` (no override exists in `GNGameUserSettings`), which
calls `SaveConfig(CPF_Config, *GGameUserSettingsIni)` with the default
`bAllowCopyToDefaultObject = true`. A local `FScopedDifficultyPersistence` guard:
- swaps `GGameUserSettingsIni` to `FPaths::CreateTempFilename(.../Saved, "GNDifficultyMenu", ".ini")`
  for the commit and restores the global on exit (so the real
  `Saved/Config/WindowsEditor/GameUserSettings.ini` is never rewritten);
- snapshots and restores the live `Settings->GetDifficultyPreset()` **and** the CDO's
  `GetDefault<UGNGameUserSettings>()->GetDifficultyPreset()` (the latter via
  `GetMutableDefault<...>()->SetDifficultyPreset(...)`, because `SaveConfig` copies CPF_Config
  properties onto the CDO — `Obj.cpp:3707`, `:3898-3904`, the hazard documented at
  `GNDifficultyTests.cpp:984-992`);
- calls `GConfig->UnloadFile(TempIni)` and deletes the temp ini on exit (in case
  `ReloadWindowPositions` / `LoadConfigIni` inside `SaveSettings` left a GConfig branch for it).

---

## 2. Chosen copy (design decisions per audit §7.1)

| | English | Russian |
|---|---|---|
| Row label | `Difficulty` | `Сложность` |
| Option 0 (`Easy`) | `Easy` | `Лёгкая` |
| Option 1 (`Normal`) | `Normal (the shipped night)` | `Обычная` |
| Option 2 (`Horror`) | `Horror` | `Хоррор` |
| Option 3 (`Nightmare`) | `Nightmare` | `Кошмар` |

Decisions recorded:
- **Row label:** EN `Difficulty` equals the enum UMETA DisplayName, so
  `EnglishLabelsAgreeWithTheEnumMetadata` passes. RU `Сложность` (not "Уровень сложности"):
  the label names the axis, the value column carries the word.
- **English options:** the exact editable strings from `GNDifficultyProfile.h:89-92` UMETA
  DisplayNames, verbatim, because UMETA text does not survive a cook and
  `OptionColumnNamesEveryEnumRow` compares the authored table against the metadata. The long
  `Normal (the shipped night)` is therefore shown in the value column (26 chars, shorter than
  the current longest reachable value; the width test computes its bound dynamically).
- **Russian options:** all four translated and all four differ from the English string
  (`Лёгкая/Обычная/Хоррор/Кошмар`; note `Хоррор` is Cyrillic, so it differs from Latin
  `Horror`), giving `RussianDifferences == 4`.
- **Placement:** appended to `GetDiscreteSettingRows` after `SubtitleScale` (ordinal 18),
  matching the append-only enum rule.

---

## 3. Test-census arithmetic changed

- `AllSettings[]`: 18 → 19 members (`EGNSettingKind::Difficulty` added, ending the array).
  The reflected-walk assertions (`Censused == UE_ARRAY_COUNT(AllSettings)`,
  `SentinelsSkipped == 1`) continue to hold with the new member; the non-product Russian
  assertion now also covers the Difficulty row label.
- `OptionColumnNamesEveryEnumRow::EnumRows[]`: 8 → 9 rows (`EGNDifficulty`, `true` for a
  Russian column). `RussianDifferences` expected for `Difficulty` = **4** (new branch).
- `RowValueColumnCannotOverdrawItsLabel::EnumRows[]`: 8 → 9 rows (`EGNDifficulty`).
- `EnglishLabelsAgreeWithTheEnumMetadata`: one more `Check(StaticEnum<EGNDifficulty>(), …)`
  adds 4 checked option values. The assertion is a floor (`MembersChecked >= 73`) and is
  unchanged; total checked strings rises by 5 (1 setting member from
  `EGNSettingKind` + 4 difficulty options).
- New `IMPLEMENT_SIMPLE_AUTOMATION_TEST`: `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`
  → **roster +1** (suite counts are not quoted here; the merged gate recounts its own log).
- Row counts elsewhere derive from `GetDiscreteSettingRows().Num()` / `GetRows().Num()` and
  were not edited.

## 4. Verification actually performed (source-level only)

- `git diff --stat` over the four owned files: 311 insertions, 5 deletions (before the
  follow-up comment/include tweaks); all hunks reviewed.
- Line-level reads of every edited region after the edits.
- `git diff` confirms no file outside the ownership list was modified by this lane.
- **UNVERIFIED (by design):** compilation (UHT for the new enum member, MSVC for the new
  test/guard), the new test's pass, all suite count/roster changes, settings-page rendering
  under RHI or `-nullrhi`.

## 5. Expected sabotage / load-bearing behaviour (not executed)

- Deleting `Settings.SaveSettings();` from the Difficulty `CommitRow` arm should red the new
  test at the `SaveSettings wrote the redirected ini` / `DifficultyPreset=Horror` assertions.
- Deleting `Settings.SetDifficultyPreset(...)` should red the live-preset and `SelectedIndex`
  assertions and the persisted key.
- Changing a Russian option to its English string (or an English option away from its UMETA
  DisplayName) should red `OptionColumnNamesEveryEnumRow` (count and/or metadata compare).
- Dropping `Difficulty` from `GetDiscreteSettingRows()` should red
  `OptionColumnNamesEveryEnumRow`'s model-coverage walk and the new test's first assertion.

## 6. Residual risks / notes

1. **Uncompiled and unrun.** This lane was forbidden from building, launching UBT/editor/PIE
   or committing. The merged gate must compile, run both populations and recount the roster
   (+1 test from this lane). Watch points: `GetMutableDefault<UGNGameUserSettings>()` /
   `GGameUserSettingsIni` linkage in the test (both via `UObject/UObjectGlobals.h` /
   `CoreGlobals.h` includes), and the local guard struct's destructor order (`Fixture.Destroy()`
   runs before the guard destructor; `Settings` lives on `GEngine`, not on the fixture's
   GameInstance, so it remains valid).
2. **CDO side effect is narrowed, not eliminated.** `SaveConfig` with
   `bAllowCopyToDefaultObject = true` copies every CPF_Config property of the live settings
   object onto the `UGNGameUserSettings` CDO. The test restores `DifficultyPreset` on the live
   object and CDO and redirects the ini, but the other config properties still receive the
   live machine's values — the same side effect existing `SelectSetting` tests
   (`GNReflexRowTests`) already cause. In editor, `SaveSettings()` also calls
   `Scalability::SaveState(GEditorSettingsIni)`, likewise pre-existing behaviour of every
   `SaveSettings()` call in the suite.
3. **Effect timing:** by design (`GNGameUserSettings.h:1702-1707`), a change applies to the
   next spawned threat (BeginPlay read); no mid-session apply was added.
4. **No render/eyes evidence:** the settings row's painted text (crop/contrast) is not
   captured here; only model and text-table assertions exist. The width test's dynamic bound
   uses 26 characters for `Normal (the shipped night)`, below the current longest value.
5. The `Difficulty` row's no-cvar early return means it never touches
   `ApplyAndSaveSettings()` / `DidLastApplyTakeEffect()`; if a future lane gives difficulty a
   cvar or an apply hook, both `DescribeSetting` and `CommitRow` arms need revisiting.
