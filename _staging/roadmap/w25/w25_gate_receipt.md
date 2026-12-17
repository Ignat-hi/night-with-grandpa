# w25 merged gate receipt (lane W25-GATE)

Date: 2026-12-17 (local, UTC+05:00)
Host: Windows 11, `E:\GNight`, UE 5.9, branch `main`, HEAD `d7c8b3b`
Working tree: uncommitted w25 wave (14 modified `Source/` files + docs). No commit/push performed by this lane.

Final verdict: **GREEN** — lint PASS 0/77, Editor build `Result: Succeeded`, both suite populations match the expected counts exactly with MISSING 0 and the single by-design red (nullrhi **407 / 406 / 1**, RHI **414 / 413 / 1**), roster delta **+2 added / 0 removed** in both populations, 3/3 sabotage proofs valid with the predicted test red on the predicted assertion, all 14 `Source/` files restored byte-identical to the pre-sabotage baseline, final build recompiled the restored files (`w25_final_build.log:103,108,113`), 0 `UnrealEditor`/`UnrealEditor-Cmd` processes at end.

> Gate-lane change inside `Source/`: one **test-only** fix in `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` (the new w25 test `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws` failed on its first two merged runs; diagnosed, fixed minimally, rebuilt and re-run — see §2). No product code was edited by this lane. The only preflight hash that moved is that test file (§1/§2).

---

## 1. Preflight

Measured 2026-12-17T03:33:54+05:00:

- `UnrealEditor` / `UnrealEditor-Cmd` processes before work: **0**.
- Pre-edit hashes of the 14 modified `Source/` files recorded in
  `_staging/roadmap/w25/w25_preflight_hashes.txt` (header: `w25 preflight hashes - 2026-12-17T03:33:54.6300715+05:00`, `HEAD d7c8b3b`, `files: 14`).
- `git status --porcelain -- Source/` (14 modified, no additions/deletions):
```
 M Source/GrandpaNight/GNAudioDirector.cpp
 M Source/GrandpaNight/GNAudioDirector.h
 M Source/GrandpaNight/GNHudWidget.h
 M Source/GrandpaNight/GNMenuSystem.cpp
 M Source/GrandpaNight/GNMenuSystem.h
 M Source/GrandpaNight/GNMenuWidget.cpp
 M Source/GrandpaNight/GrandpaNightGameMode.cpp
 M Source/GrandpaNight/GrandpaNightGameMode.h
 M Source/GrandpaNight/Tests/GNAudioMetaSoundTests.cpp
 M Source/GrandpaNight/Tests/GNAudioWorldCleanupTests.cpp
 M Source/GrandpaNight/Tests/GNDifficultyTests.cpp
 M Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp
 M Source/GrandpaNight/Tests/GNNarrativeTests.cpp
 M Source/GrandpaNight/Tests/GNSubtitleWidgetTests.cpp
```
- Sabotage target lines confirmed before any edit:
  - `Source/GrandpaNight/GNAudioDirector.cpp:801` = `<TAB>DestroyIfInWorld(CarouselVoice);`
  - `Source/GrandpaNight/GNMenuSystem.cpp:3093` = `<TAB><TAB>Settings.SaveSettings();` (inside `case EGNSettingKind::Difficulty:`; line 3071 is the identical line in the `SubtitleScale` arm and was not touched)
  - `Source/GrandpaNight/GrandpaNightGameMode.cpp:702` = `<TAB>return UGNDifficultyProfile::GetPresetRef(Settings->GetDifficultyPreset()).RainMaskingFactor;` (inside `AGrandpaNightGameMode::ResolveRainMaskingFactor`, lines 691-703)

---

## 2. Gate-lane test fix (honest record of the first two merged runs)

The first merged lint-gated build (`w25_merged_build.log`) compiled and lint-passed, then the merged `-nullrhi` suite **failed a second test** beyond the by-design red: the new w25 L2 test `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`. It was not masked; it was diagnosed and fixed in the test only.

### Attempt 1 (built from the preflight tree: `w25_merged_build.log`)

- Runner log archived: `_staging/roadmap/w25/w25merged_suite_nullrhi_runner_attempt1_fail.log` (VERDICT block lines 21, 28-31: found 407 / Success 405 + Fail 2 / MISSING 0, EXITCODE 1 at :47; failing tests at :45-46).
- Log copy archived: `_staging/roadmap/w25/w25merged_nullrhi_attempt1_fail.log.copy` (9424 lines; banner `:2830` `Found 407 automation tests based on 'GrandpaNight+NightWithGrandpa'`).
- Failing test: `w25merged_nullrhi_attempt1_fail.log.copy:8591` `Result={Fail} Name={DifficultyPersistsAndDraws}`.
- Failing assertions: `:8596` `Expected 'SaveSettings wrote the redirected ini' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(5822)]` and `:8597` `Expected 'the saved ini carries DifficultyPreset=Horror under the settings section' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(5824)]`.
- Cause: the L2 test tried to redirect the save by assigning a temp path to `GGameUserSettingsIni`; `UGameUserSettings::SaveSettings()` → `ReloadWindowPositions()` → `LoadConfigIni()` calls `FConfigContext::Load("GameUserSettings", GGameUserSettingsIni)` and `FConfigContext::Load` reassigns `OutFinalFilename` to `DestIniFilename` whenever it is not the base name (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Private\Misc\ConfigContext.cpp:311-320`), so the write landed elsewhere and the temp file stayed empty.

### Attempt 2 (first gate-lane test rewrite: `w25_merged_build2.log`)

- Rewrote `FScopedDifficultyPersistence` to snapshot/restore what it believed was the canonical ini path, taking the path from `GGameUserSettingsIni`. Suite re-run: still `407 found, Success 405, Fail 2` with the same two failures at `GNMenuWidgetTests.cpp(5830)` (`Expected 'SaveSettings wrote the settings ini' to be true.`) and `(5832)`.
- (Attempt-2 runner output was overwritten by the passing attempt-3 run; the failure is preserved in the diagnostic run below.)

### Diagnostic measurement (`w25_diag_build2.log` + `_staging/testrun_w25diag_nullrhi.log.copy`)

Temporary `UE_LOG` lines (removed in the final fix) measured, inside the suite process:

- `_staging/testrun_w25diag_nullrhi.log.copy:8598`:
  `[GNLog] DIAG difficulty: gini='GameUserSettings' guardPath='GameUserSettings' savedDir='../../../../../GNight/Saved/' genCfg='../../../../../GNight/Saved/Config/' exeDir='E:/fortnite/UE_5.9/Engine/Binaries/Win64/'`
- `:8599`:
  `[GNLog] DIAG difficulty: ctorExisted=0 ctorLen=0 nowExists=0 probeLoaded=0 probeLen=0 hasHorror=0 stamp=0001.01.01-00.00.00 cfgGot=1 cfgVal='Horror'`
- Meaning (engine source confirmed): in the editor commandlet process `GGameUserSettingsIni` is the **bare known-file name** `"GameUserSettings"`, not a path. `GameUserSettings` is in `ENUMERATE_KNOWN_INI_FILES` (`ConfigCacheIni.h:101-111`), loaded at startup by `FConfigCacheIni::InitializeKnownConfigFiles` with its `IniPath` set to the per-session file (`ConfigCacheIni.cpp:6440-6492`); `FConfigCacheIni::FindConfigFile` resolves a non-`.ini` name through `KnownFiles.GetBranch` (`ConfigCacheIni.cpp:4397-4400`, reached via `Find` at `:4434`), so `SaveConfig(CPF_Config, *GGameUserSettingsIni)` writes the known branch through `GConfig->SetString` (proved by `cfgGot=1 cfgVal='Horror'`) and flushes it via `SaveBranch` to `Saved/Config/WindowsEditor/GameUserSettings.ini`. The test read the literal path `"GameUserSettings"`, which does not exist.

### Final test fix (only Source change made by this lane)

`Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` only:
- `FScopedDifficultyPersistence` now resolves the canonical ini path as `FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / "Config" / "WindowsEditor" / "GameUserSettings.ini")`, snapshots/restores the file bytes, the live `DifficultyPreset`, the CDO's copy and the GConfig persisted value (`GConfig->GetString/SetString/RemoveKey` on `GGameUserSettingsIni`).
- Persistence assertions: first commits **Normal** through `SelectSetting(Difficulty, 1)` (baseline leg, so the assertion cannot pass vacuously on a machine whose ini already reads Horror) and asserts the config cache carries `Normal`; then commits **Horror** and asserts the config cache carries `Horror` (`"the persisted value is Horror"`), and reads the canonical ini back (`"SaveSettings wrote the canonical settings ini"`, `"the saved ini carries DifficultyPreset=Horror under the settings section"`). The four old redirect assertions are gone; the temporary diagnostic log block and its `#include "HAL/PlatformProcess.h"` were removed.
- Include comments at `:107-111` updated to match what is actually used.
- Hash: preflight `8574B92BF876CBBB5794BD5088CABD99AF2D214AD2B60142665517ACC965EBB8`, 314072 B → post-fix `597AE037E6D3774B18004E5D0530D1DE455D41DA840E8312256F0857CB59B6A7`, 316930 B (`_staging/roadmap/w25/w25_pre_sabotage_hashes.txt`; diff between the two hash files is exactly this one line — the other 13 preflight hashes are unchanged).

Diagnostic-build history (for completeness, all under `_staging/roadmap/w25/`):
- `w25_diag_build.log`: first diagnostic compile FAILED (`:22` `error C2660: 'IFileManager::GetTimeStamp': function does not take 2 arguments`; `:31` `error C4840: non-portable use of class 'FString' as an argument to a variadic function`; `:46` `Result: Failed (OtherCompilationError)`).
- `w25_diag_build2.log`: fixed diagnostic compile `-SkipLint`, `Result: Succeeded` (`:tail`, UBA 19.53 s); suite log copy `_staging/testrun_w25diag_nullrhi.log.copy`, runner `w25diag_runner.log` (lines 28-29: 407 / Success 405 + Fail 2, MISSING 0 at :31; same two tests).

---

## 3. Lint-gated merged build (build 3 — the tree that the merged suites certify)

Command (detached `Start-Process pwsh`, stdout/stderr redirected, polled):
```
pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1
```
Output: `_staging/roadmap/w25/w25_merged_build3.log` (192 lines, 9148 B, created 05:43:11.936, mtime 05:49:54.712)
Lint receipt at build time: `_staging/lint/lint_report.txt` (GeneratedUtc `2026-12-17T00:46:02.3453423Z`, Verdict PASS, Findings 0, FilesLinted 77/77; overwritten later by the final build, see §7).

Lint lines:
- `w25_merged_build3.log:3` = `LINT: generating compile database (compile database stale: E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp is newer)`
- `w25_merged_build3.log:6` = `LINT: 77 project translation units, all present in the compile database.`
- `w25_merged_build3.log:9` = `LINT: PASS - 0 findings across 77 translation units.`
- `w25_merged_build3.log:10` = `LINT: receipt = E:\GNight\_staging\lint\lint_report.txt`

UBT lines:
- `w25_merged_build3.log:188` = `Total time in Unreal Build Accelerator local executor: 229.22 seconds`
- `w25_merged_build3.log:191` = `Result: Succeeded`
- (102 actions, including `:110` `[50/102] Compile [x64] GNMenuWidgetTests.cpp`; `grep -n "error C\|Result: Failed"` across the four merged/final build logs returns no match.)

Earlier lint-gated builds kept as history: `w25_merged_build.log` (03:39:07→03:46:18; lint PASS 0/77 at :9; UBA 244.07 s at :189; `Result: Succeeded` at :192) and `w25_merged_build2.log` (04:25:07→04:32:12; lint PASS 0/77 at :9; UBA 250.46 s at :188; `Result: Succeeded` at :191).

---

## 4. Merged suites (built by build 3)

Commands:
```
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w25merged_nullrhi
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w25merged_rhi -Rhi
```
Runner outputs:
- `_staging/roadmap/w25/w25merged_suite_nullrhi_runner.log` (46 lines, stderr empty)
- `_staging/roadmap/w25/w25merged_suite_rhi_runner.log` (61 lines, stderr empty)
Log copies:
- `_staging/testrun_w25merged_nullrhi_nullrhi.log.copy` (9437 lines)
- `_staging/testrun_w25merged_rhi_rhi.log.copy` (10314 lines)

### nullrhi verdict (`w25merged_suite_nullrhi_runner.log`)

- `:21` `=== VERDICT (nullrhi) ===`
- `:22` `file          : testrun_w25merged_nullrhi_nullrhi.log.copy`
- `:23` `lines         : 9437   [2026.12.17-00.51.38:755 .. 2026.12.17-00.52.19:227]`
- `:26` `engine used : 'GrandpaNight+NightWithGrandpa'`
- `:28` `found       : 407`
- `:29` `verdict     : 407   (Success 406 + Fail 1)`
- `:30` `no verdict  : 0`
- `:31` `MISSING     : 0`
- `:33` `roster      : 407 paths enumerated under the banner`
- `:39` `STATE          : COMPLETE-FAILED`
- `:41` `FAIL[1] COMPLETE but 1 test(s) FAILED. This is a real, finished, red run.`
- `:45` `[2026.12.17-00.52.15:803][ 33]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
- `:46` `EXITCODE 1`

Log-copy confirmation:
- `testrun_w25merged_nullrhi_nullrhi.log.copy:2833` `Found 407 automation tests based on 'GrandpaNight+NightWithGrandpa'`
- `:6455` the single red `Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
- 407 `Test Completed.` lines = 406 `Result={Success}` + 1 `Result={Fail}` + 0 `Result={None}`
- new test Success: `:4835` `Test Completed. Result={Success} Name={RainMaskingFactorWiring} Path={GrandpaNight.Difficulty.RainMaskingFactorWiring}`; `:8606` `Test Completed. Result={Success} Name={DifficultyPersistsAndDraws} Path={NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws}`

### RHI verdict (`w25merged_suite_rhi_runner.log`)

- `:36` `=== VERDICT (rhi) ===`
- `:37` `file          : testrun_w25merged_rhi_rhi.log.copy`
- `:38` `lines         : 10314   [2026.12.17-00.54.12:502 .. 2026.12.17-00.55.09:965]`
- `:41` `engine used : 'GrandpaNight+NightWithGrandpa'`
- `:43` `found       : 414`
- `:44` `verdict     : 414   (Success 413 + Fail 1)`
- `:45` `no verdict  : 0`
- `:46` `MISSING     : 0`
- `:48` `roster      : 414 paths enumerated under the banner`
- `:54` `STATE          : COMPLETE-FAILED`
- `:56` `FAIL[1] COMPLETE but 1 test(s) FAILED. This is a real, finished, red run.`
- `:60` `[2026.12.17-00.54.59:049][282]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
- `:61` `EXITCODE 1`

Log-copy confirmation:
- `testrun_w25merged_rhi_rhi.log.copy:3583` `Found 414 automation tests based on 'GrandpaNight+NightWithGrandpa'`
- `:7213` the single red `Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} ...`
- 414 `Test Completed.` lines = 413 `Result={Success}` + 1 `Result={Fail}` + 0 `Result={None}`
- new test Success: `:5589` `Test Completed. Result={Success} Name={RainMaskingFactorWiring} Path={GrandpaNight.Difficulty.RainMaskingFactorWiring}`; `:9391` `Test Completed. Result={Success} Name={DifficultyPersistsAndDraws} Path={NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws}`

Processes after suites: `UnrealEditor` / `UnrealEditor-Cmd` count **0** (measured at end of lane; `EDITOR_COUNT=0` in §7).

---

## 5. Counts and roster delta vs w24 (measured from log copies)

| Population | w24 file:line banner | w24 found/success/fail | w25 file:line banner | w25 found/success/fail | Unique verdict paths | Roster count | MISSING | Single red (line) |
|---|---|---|---|---|---|---|---|---|
| `-nullrhi` | `testrun_w24merged_nullrhi_nullrhi.log.copy:2830` | 405 / 404 / 1 | `testrun_w25merged_nullrhi_nullrhi.log.copy:2833` | **407 / 406 / 1** | 407 | 407 | 0 | `:6455` `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |
| RHI | `testrun_w24merged_rhi_rhi.log.copy:3571` | 412 / 411 / 1 | `testrun_w25merged_rhi_rhi.log.copy:3583` | **414 / 413 / 1** | 414 | 414 | 0 | `:7213` `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |

Roster delta (unique `Path={...}` names in the log copies; computed with `comm`; w24 roster 405/412, w25 roster 407/414):

| Population | Added | Removed | Added names |
|---|---|---|---|
| `-nullrhi` | 2 | 0 | `GrandpaNight.Difficulty.RainMaskingFactorWiring`, `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws` |
| RHI | 2 | 0 | `GrandpaNight.Difficulty.RainMaskingFactorWiring`, `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws` |

Populations are reported separately and never paired; the 7-test gap is the render roster (`render : 3` nullrhi vs `render : 10` RHI per runner logs, `:32` vs `:47`).

w24 red lines for reference: `testrun_w24merged_nullrhi_nullrhi.log.copy:6303`, `testrun_w24merged_rhi_rhi.log.copy:7191` (same by-design test).

---

## 6. Sabotage proofs (3, all valid)

Each: byte backup under `_staging/roadmap/w25/`, edit to one line, detached `-SkipLint` build, detached nullrhi suite, predicted test verified red on the predicted assertion, exact bytes restored from backup, sha256 compared to `_staging/roadmap/w25/w25_pre_sabotage_hashes.txt`.

### Sabotage 1 — D2 `DestroyIfInWorld(CarouselVoice);` (`GNAudioDirector.cpp:801`)

- Backup: `_staging/roadmap/w25/w25_sab1_GNAudioDirector.cpp.orig` (sha256 `f5554fcde55cedb4e9706d5a2d2e58fdf26d0e3e384abad48de7c1e71a6cfcb2`, 203800 B, 4606 lines).
- Edit: deleted line 801 `<TAB>DestroyIfInWorld(CarouselVoice);` only.
- Sabotaged: `378b838b6416541751c66dcf2fd4ad4e71b908753f4c82ad4abe461b27bc4d2e`, 203765 B, 4605 lines; `diff orig cur` = `801d800` only (35 bytes = tab + 32-char statement + CRLF).
- Build `-SkipLint`: `_staging/roadmap/w25/w25_sab1_build.log` (32 lines):
  - `:1` `WARNING: -SkipLint is an EMERGENCY bypass; this build is NOT lint-gated.`
  - `:21` `[1/4] Compile [x64] GNAudioDirector.cpp`
  - `:28` `Total time in Unreal Build Accelerator local executor: 38.00 seconds`
  - `:31` `Result: Succeeded`
- Suite `-Tag w25sab1_nullrhi`: runner `_staging/roadmap/w25/w25sab1_suite_nullrhi_runner.log`; log copy `_staging/testrun_w25sab1_nullrhi_nullrhi.log.copy` (9418 lines):
  - runner `:28` `found : 407`; `:29` `verdict : 407 (Success 405 + Fail 2)`; `:31` `MISSING : 0`; `:39` `STATE : COMPLETE-FAILED`; `:45` fail `PoolDoesNotSurviveWorldCleanup`; `:46` fail `EscapeAndLoseGatesResolveAgainstRealLevels`; `:47` `EXITCODE 1`
  - log copy `:2824` banner `Found 407 automation tests...`; `:3694` `Result={Fail} Name={PoolDoesNotSurviveWorldCleanup} Path={GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup}`
  - failing assertion `:3698` = `Expected 'decisive: after the OnWorldCleanup broadcast, 1 pooled UAudioComponent(s) outered to the cleaned world are still REGISTERED — HandleWorldCleanup must destroy every voice in the cleaned world before ValidateComponentsRegistration runs later in the same cleanup (World.cpp:6496)' to be 0, but it was 1. [E:\GNight\Source\GrandpaNight\Tests\GNAudioWorldCleanupTests.cpp(360)]`
  - second red `:6436` is the unchanged by-design chase-geometry test.
- Verdict: **VALID** (407 / 405 / 2).
- Restore: `cp -p` from backup → sha256 `f5554fcde55cedb4e9706d5a2d2e58fdf26d0e3e384abad48de7c1e71a6cfcb2` (`F5554FCD...`), 203800 B, `cmp` byte-identical vs backup.
  (Restore caveat: `cp -p` preserved the old mtime — see the stale-binary note under Sabotage 2; the file was subsequently `touch`ed and recompiled in the sabotage-2 rebuild and again in the final build.)

### Sabotage 2 — difficulty commit persistence `Settings.SaveSettings();` (`GNMenuSystem.cpp:3093`)

- Backup: `_staging/roadmap/w25/w25_sab2_GNMenuSystem.cpp.orig` (sha256 `e21ddcc44fb9c3430ea3de569721070ecbe82e346b28786025921a9770fb3b44`, 164598 B, 4045 lines).
- Edit: deleted line 3093 `<TAB><TAB>Settings.SaveSettings();` inside the `EGNSettingKind::Difficulty` arm (anchor included the two comment lines above and the `UE_LOG` below, so the identical `:3071` line in the `SubtitleScale` arm was not touched).
- Sabotaged: `65626b60702a7fe2a64e232411b4b145005d905041291d7cbc1155ae80f48063`, 164571 B, 4044 lines; `diff orig cur` = `3093d3092` only (27 bytes = 2 tabs + 24-char statement + LF).
- **Attempt 1 (stale binary — archived, not used as the proof):** after the sabotage-1 restore `cp -p` kept the old mtime, so the `-SkipLint` build only compiled `GNMenuSystem.cpp` and linked against the still-sabotaged `GNAudioDirector.obj`. That run showed 407 / `Success 404 + Fail 3` with `PoolDoesNotSurviveWorldCleanup` still red alongside `DifficultyPersistsAndDraws` and the by-design red. Artifacts kept: `_staging/roadmap/w25/w25_sab2_build_attempt1_stale.log`, `_staging/roadmap/w25/w25sab2_suite_nullrhi_runner_attempt1_stale.log`, `_staging/testrun_w25sab2_nullrhi_attempt1_stale.log.copy`. Fixed by `touch Source/GrandpaNight/GNAudioDirector.cpp` (mtime 06:15:01) and rebuilding before re-running the suite.
- Clean rebuild `-SkipLint`: `_staging/roadmap/w25/w25_sab2_build.log` (32 lines):
  - `:1` `WARNING: -SkipLint is an EMERGENCY bypass; this build is NOT lint-gated.`
  - `:21` `[1/4] Compile [x64] GNAudioDirector.cpp` (restored content)
  - `:28` `Total time in Unreal Build Accelerator local executor: 27.77 seconds`
  - `:31` `Result: Succeeded`
- Clean suite `-Tag w25sab2_nullrhi`: runner `_staging/roadmap/w25/w25sab2_suite_nullrhi_runner.log`; log copy `_staging/testrun_w25sab2_nullrhi_nullrhi.log.copy` (9432 lines):
  - runner `:28` `found : 407`; `:29` `verdict : 407 (Success 405 + Fail 2)`; `:31` `MISSING : 0`; `:39` `STATE : COMPLETE-FAILED`; `:45` fail `EscapeAndLoseGatesResolveAgainstRealLevels`; `:46` fail `DifficultyPersistsAndDraws`; `:47` `EXITCODE 1`
  - log copy `:2825` banner `Found 407 automation tests...`; `:8599` `Result={Fail} Name={DifficultyPersistsAndDraws} Path={NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws}`
  - failing assertions:
    - `:8604` `Expected 'the persisted value is Horror' to be "Horror", but it was "Normal". [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(5870)]`
    - `:8605` `Expected 'the saved ini carries DifficultyPreset=Horror under the settings section' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(5876)]`
  - second red `:6448` is the unchanged by-design chase-geometry test.
- Verdict: **VALID** (407 / 405 / 2).
- Restore: plain `cp` from backup (fresh mtime 06:19:56) → sha256 `e21ddcc44fb9c3430ea3de569721070ecbe82e346b28786025921a9770fb3b44` (`E21DDCC4...`), 164598 B, `cmp` byte-identical vs backup.

### Sabotage 3 — rain masking preset lookup (`GrandpaNightGameMode.cpp:702`)

- Backup: `_staging/roadmap/w25/w25_sab3_GrandpaNightGameMode.cpp.orig` (sha256 `d2eab0c0ec2f5068d2dcd3391e837d6894091f1fabba32513e4ccc1c96773eb9`, 193139 B, 4095 lines).
- Edit: replaced line 702 `<TAB>return UGNDifficultyProfile::GetPresetRef(Settings->GetDifficultyPreset()).RainMaskingFactor;` with `<TAB>return Fallback;` (the only change).
- Sabotaged: `b7b06612d1a496f29aac01e32a75a3cbe2d11903d024ca3deb6b0456324b7c72`, 193062 B, 4095 lines; `diff orig cur` = `702c702` only (77 bytes delta).
- Build `-SkipLint`: `_staging/roadmap/w25/w25_sab3_build.log` (33 lines):
  - `:1` `WARNING: -SkipLint is an EMERGENCY bypass; this build is NOT lint-gated.`
  - `:21` `[1/5] Compile [x64] GNMenuSystem.cpp`
  - `:22` `[2/5] Compile [x64] GrandpaNightGameMode.cpp`
  - `:29` `Total time in Unreal Build Accelerator local executor: 22.43 seconds`
  - `:32` `Result: Succeeded`
- Suite `-Tag w25sab3_nullrhi`: runner `_staging/roadmap/w25/w25sab3_suite_nullrhi_runner.log`; log copy `_staging/testrun_w25sab3_nullrhi_nullrhi.log.copy` (9432 lines):
  - runner `:28` `found : 407`; `:29` `verdict : 407 (Success 405 + Fail 2)`; `:31` `MISSING : 0`; `:39` `STATE : COMPLETE-FAILED`; `:45` fail `RainMaskingFactorWiring`; `:46` fail `EscapeAndLoseGatesResolveAgainstRealLevels`; `:47` `EXITCODE 1`
  - log copy `:2837` banner `Found 407 automation tests...`; `:4832` `Result={Fail} Name={RainMaskingFactorWiring} Path={GrandpaNight.Difficulty.RainMaskingFactorWiring}`
  - failing assertions:
    - `:4834` `Expected 'Easy resolves to the preset's RainMaskingFactor' to be 0.600000, but it was 0.750000 and outside tolerance 0.000100. [E:\GNight\Source\GrandpaNight\Tests\GNDifficultyTests.cpp(1138)]`
    - `:4835` `Expected 'Horror resolves to the preset's RainMaskingFactor' to be 0.850000, but it was 0.750000 and outside tolerance 0.000100. [E:\GNight\Source\GrandpaNight\Tests\GNDifficultyTests.cpp(1138)]`
    - `:4836` `Expected 'Nightmare resolves to the preset's RainMaskingFactor' to be 0.950000, but it was 0.750000 and outside tolerance 0.000100. [E:\GNight\Source\GrandpaNight\Tests\GNDifficultyTests.cpp(1138)]`
    - `:4837` `Expected 'with settings the preset wins over a different fallback' to be 0.950000, but it was 0.100000 and outside tolerance 0.000100. [E:\GNight\Source\GrandpaNight\Tests\GNDifficultyTests.cpp(1152)]`
  - second red `:6450` is the unchanged by-design chase-geometry test.
- Verdict: **VALID** (407 / 405 / 2).
- Restore: plain `cp` from backup (fresh mtime 06:26:18) → sha256 `d2eab0c0ec2f5068d2dcd3391e837d6894091f1fabba32513e4ccc1c96773eb9` (`D2EAB0C0...`), 193139 B, `cmp` byte-identical vs backup.

### Post-restore hash comparison (all 14 `Source/` files vs `w25_pre_sabotage_hashes.txt`)

All 14 OK (`OK Source/GrandpaNight/...`), measured after the final build; see §7.

---

## 7. Final lint-gated build and end state

Command:
```
pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1
```
Output: `_staging/roadmap/w25/w25_final_build.log` (192 lines, 9149 B, created 06:27:17.133, mtime 06:34:19.934)
Lint receipt: `_staging/lint/lint_report.txt`:
`GeneratedUtc: 2026-12-17T01:30:03.8802002Z`, `DbTimestampUtc: 2026-12-17T01:27:19.5474552Z`, `Verdict: PASS`, `ExitCode: 0`, `Findings: 0`, `OutOfScope: 0`, `SourceFiles: 77`, `FilesLinted: 77`, `BrokenDb: False`, `RunnerExitCode: 0`.

- `w25_final_build.log:3` = `LINT: generating compile database (compile database stale: E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp is newer)`
- `:6` `LINT: 77 project translation units, all present in the compile database.`
- `:9` `LINT: PASS - 0 findings across 77 translation units.`
- `:10` `LINT: receipt = E:\GNight\_staging\lint\lint_report.txt`
- UBT: `:103` `[43/102] Compile [x64] GNAudioDirector.cpp`; `:108` `[48/102] Compile [x64] GNMenuSystem.cpp`; `:113` `[53/102] Compile [x64] GrandpaNightGameMode.cpp`; `:188` `Total time in Unreal Build Accelerator local executor: 253.04 seconds`; `:191` `Result: Succeeded`

End state (measured after the final build):
- sha256 of all 14 `Source/` files equal `_staging/roadmap/w25/w25_pre_sabotage_hashes.txt` (the post-fix baseline). Only `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` differs from `w25_preflight_hashes.txt` (`8574B92B...` → `597AE037...`), and that is the test-only fix of §2.
- `git status --porcelain -- Source/` = the same 14 ` M` lines as preflight (no additions, no deletions).
- `UnrealEditor` / `UnrealEditor-Cmd` process count = 0 (`EDITOR_COUNT=0`).
- The final build compiled the three restored files (§7 lines above), so the built `UnrealEditor.exe` matches the restored source tree.

---

## 8. Timings (local UTC+05:00)

| Stage | Start (log CreationTime or launch) | End (log mtime) | Wall | Internal evidence |
|---|---|---|---|---|
| Preflight hashes | 03:33:54.688 | 03:33:54.690 | — | header 03:33:54+05:00 |
| Merged build 1 (lint-gated) | 03:39:07.921 | 03:46:18.313 | ~7 m 10 s | UBA 244.07 s; `Result: Succeeded` |
| Merged nullrhi suite attempt 1 (fail) | log stamps 22:47:56.983..22:48:39.295 UTC (03:47:57..03:48:39 local) | runner archived | ~42 s log span | archived log copy 9424 lines |
| Merged build 2 (lint-gated, after first test fix) | 04:25:07.941 | 04:32:12.004 | ~7 m 04 s | UBA 250.46 s; `Result: Succeeded` |
| Merged nullrhi suite attempt 2 (fail) | (overwritten runner; diag run below) | — | — | 407 / 405 / 2 |
| Diag build (failed compile) | — | 05:12 | — | 2 compile errors; `Result: Failed` |
| Diag build 2 (`-SkipLint`) | 05:14:14.820 | 05:14:35.640 | ~21 s | UBA 19.53 s; `Result: Succeeded` |
| Diag nullrhi suite | 05:15:03.553 | 05:15:50.334 | ~47 s | log stamps 00:15:34..00:15:48 UTC |
| Merged build 3 (lint-gated, final test fix) | 05:43:11.936 | 05:49:54.712 | ~6 m 43 s | UBA 229.22 s; `Result: Succeeded` |
| Merged nullrhi suite (pass) | 05:51:38.755 (log start) | 05:52:20.190 (runner) | ~54 s wait | log span 00:51:38.755..00:52:19.227 UTC |
| Merged RHI suite (pass) | 05:54:07.094 (runner created) | 05:55:11.410 | ~66 s wait | log span 00:54:12.502..00:55:09.965 UTC |
| Sabotage 1 build (`-SkipLint`) | 06:03:04.652 | 06:03:44.275 | ~40 s | UBA 38.00 s; `Result: Succeeded` |
| Sabotage 1 suite | 06:04:41.571 (runner created) | 06:05:18.079 | ~39 s wait | log span 01:04:46.833..01:05:17.116 UTC |
| Sabotage 2 attempt 1 (stale binary) | 06:10:25.418 | build 06:10:51.971; runner archived 06:12:20.969 | ~27 s build / ~51 s suite wait | archived; 407 / 404 / 3 |
| Sabotage 2 rebuild (`-SkipLint`, touched restore) | ~06:15:52 (launch) | 06:16:22.082 | ~30 s wait | UBA 27.77 s; `Result: Succeeded` |
| Sabotage 2 suite (clean) | ~06:17:17 (launch) | 06:17:49.903 | ~33 s wait | log span 01:17:23.676..01:17:48.912 UTC |
| Sabotage 3 build (`-SkipLint`) | 06:22:30.014 | 06:22:53.811 | ~24 s | UBA 22.43 s; `Result: Succeeded` |
| Sabotage 3 suite | 06:23:50.142 | 06:24:21.124 | ~33 s wait | log span 01:23:55.117..01:24:20.147 UTC |
| Final lint-gated build | 06:27:17.133 | 06:34:19.934 | ~7 m 03 s | UBA 253.04 s; `Result: Succeeded`; lint PASS 0/77 |

Engine log timestamps are UTC (`00:xx`), local file times are UTC+05:00; the two runs of the same stage differ by exactly 5 h.

---

## 9. Commands run (summary)

1. `pwsh -NoProfile -Command "Get-Process UnrealEditor,UnrealEditor-Cmd ..."` (preflight, 0); `Get-FileHash`/`sha256sum` + `git status --porcelain -- Source/` → `w25_preflight_hashes.txt`.
2. Gate-lane test fix in `Tests/GNMenuWidgetTests.cpp` (§2), with attempts 1/2 and the diagnostic run (`w25_diag_build.log`, `w25_diag_build2.log`, `w25diag_runner.log`).
3. `pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1` (detached; logs `w25_merged_build.log`, `w25_merged_build2.log`, `w25_merged_build3.log`).
4. `pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w25merged_nullrhi` and `-Tag w25merged_rhi -Rhi` (detached; runner logs under `_staging/roadmap/w25/`; log copies `_staging/testrun_w25merged_{nullrhi,rhi}_{nullrhi,rhi}.log.copy`; roster diff vs w24 via `Path={...}` extraction + `comm`).
5. Backups `_staging/roadmap/w25/w25_sab{1,2,3}_*.orig`; three single-line sabotage edits; for each: detached `build-msvc.ps1 -SkipLint` and `run_suite.ps1 -Tag w25sab{1,2,3}_nullrhi`; restore from backup; sha256 + `cmp` + `diff` checks.
6. `touch Source/GrandpaNight/GNAudioDirector.cpp` + sab2 rebuild after the stale-binary incident (archived attempt 1 logs kept).
7. Final detached `build-msvc.ps1` → `w25_final_build.log`; lint receipt; 14-file hash comparison; `Get-Process` count 0; `git status --porcelain -- Source/`.

No `UnrealEditor.exe` (editor UI) was launched by this lane; only `UnrealEditor-Cmd.exe` through `run_suite.ps1`, plus UBT/lint. No commit or push; no edits to `docs/ROADMAP.md`, `Config/`, `Content/`, or w24 receipts; `Intermediate/` untouched by hand.

---

## 10. Anomalies and residuals (honest)

- **Gate-lane test fix (§2).** The w25 L2 test `DifficultyPersistsAndDraws` was red on merged runs 1 and 2; the gate lane rewrote only the test's persistence guard/assertions (`GNMenuWidgetTests.cpp`) and re-ran the full merged sequence (build 3 + both suites). The preflight hash for that file is therefore not the end-of-lane hash; both are recorded. No product code was changed by this lane.
- **Sabotage-2 attempt 1 stale binary.** `cp -p` for the sabotage-1 restore preserved the pre-sabotage mtime, so the sabotage-2 `-SkipLint` build recompiled only `GNMenuSystem.cpp` and linked the still-sabotaged `GNAudioDirector.obj`; attempt 1 read 407 / 404 / 3 with `PoolDoesNotSurviveWorldCleanup` also red. The attempted proof was discarded, the restored file was `touch`ed and recompiled (`w25_sab2_build.log:21`), and the clean rerun gave the expected 407 / 405 / 2. Attempt-1 logs are archived (`*_attempt1_stale.log`, `_staging/testrun_w25sab2_nullrhi_attempt1_stale.log.copy`). Restores after that used plain `cp`/`touch`, and the final build compiled all three restored files (`w25_final_build.log:103,108,113`).
- **Lint compile-database regeneration.** Every lint-gated build reported the compile database stale and regenerated it (`...:3`), after which UBT invalidated the makefile and rebuilt **102 actions** (project + Streamline/NIS engine plugin modules) — same behaviour w24 recorded. Non-gating; all four lint-gated builds ended `Result: Succeeded`, lint PASS 0/77.
- **Pre-existing plugin warning noise** (`Warning: Plugin 'Fab' does not list plugin 'ToolsetRegistry' as a dependency...` and the `Unable to find required SDK version 'MainVersion' for platform LinuxArm64/VisionOS` lines in the runner logs) is present in w24 as well; non-gating.
- **`Saved/Config/WindowsEditor/GameUserSettings.ini`.** `DifficultyPersistsAndDraws` snapshots and restores this file's bytes on exit; other menu tests (`MenuRowsEmitCVarReceipts`) legitimately rewrite it during the suite (mtime observed at `00:15:48.860 UTC` in the diag run). `Saved/` is not a source tree and is gitignored; no claim is made that this file is byte-identical across runs.
- **The single red in both populations** is the by-design chase-geometry test `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, identical to w24; `COMPLETE-FAILED` with EXITCODE 1 is expected for it.
- **Not done by this lane:** no git commit/push; no Blender/REAPER; no edits to `docs/ROADMAP.md`, `Config/`, `Content/`, or w24 receipts; no human audio listen; the counts describe the uncommitted working tree on top of HEAD `d7c8b3b`, not a committed revision.
- **Sabotage builds used `-SkipLint`** only for the sabotage steps; the merged builds and the final build were fully lint-gated.
- Artifacts retained under `_staging/roadmap/w25/`: `w25_preflight_hashes.txt`, `w25_pre_sabotage_hashes.txt`, `w25_merged_build{,2,3}.log` (+ `.stderr.log`, `.pid`), `w25merged_suite_nullrhi_runner.log`, `w25merged_suite_rhi_runner.log`, `w25merged_suite_nullrhi_runner_attempt1_fail.log`, `w25merged_nullrhi_attempt1_fail.log.copy`, `w25_diag_build.log`, `w25_diag_build2.log`, `w25diag_runner.log`, `w25_sab{1,2,3}_{GNAudioDirector.cpp,GNMenuSystem.cpp,GrandpaNightGameMode.cpp}.orig`, `w25_sab{1,2,3}_build.log`, `w25sab{1,2,3}_suite_nullrhi_runner.log`, `w25_sab2_build_attempt1_stale.log`, `w25sab2_suite_nullrhi_runner_attempt1_stale.log`, `w25_final_build.log`, this receipt.
