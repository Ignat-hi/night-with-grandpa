# w24 merged gate receipt (lane L1)

Date: 2026-12-16 (local, UTC+05:00)
Host: Windows 11, `E:\GNight`, UE 5.9, branch `main`, HEAD `b8efc36`
Working tree: uncommitted w24 wave (voice persistence fix, 61->64 comment fix, ~200 `_staging` script retargets). No commit/push performed by this lane.

Final verdict: **GREEN** — lint PASS 0/77, Editor build `Result: Succeeded`, both suite populations match the expected counts exactly with MISSING 0 and the single by-design red, sabotage proven load-bearing, source restored byte-identical.

---

## 1. Preflight

Command:
```
pwsh -NoProfile -Command "Get-Process UnrealEditor ..."
pwsh -NoProfile -Command "Get-FileHash -Algorithm SHA256 E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.cpp; git status --porcelain -- Source/"
```

- `UnrealEditor` processes before work: **0** (`EDITOR_COUNT=0`).
- Pre-edit `Source/GrandpaNight/GNVoiceSubsystem.cpp`:
  - sha256 = `FE2EA96B58E397356AC10D045F21A6D1E013FEEE46085E6B05E648CCE331C4BE`
  - bytes = 41401, lines = 1045, line endings LF only (CRLF=0, LF=1045), git working-copy normalisation warning noted (`LF will be replaced by CRLF the next time Git touches it`).
  - sabotage target confirmed at line 357: `<TAB>GConfig->SetFile(IniPath, &Persisted);` (first bytes `09 47 43 6F 6E 66`).
- `git status --porcelain -- Source/`:
```
 M Source/GrandpaNight/GNAudioDirector.cpp
 M Source/GrandpaNight/GNVoiceSubsystem.cpp
 M Source/GrandpaNight/GNVoiceSubsystem.h
 M Source/GrandpaNight/Tests/GNSubtitleTests.cpp
```
- Byte backup taken under owned prefix before any edit:
  `_staging/roadmap/w24/w24_sabotage_GNVoiceSubsystem.cpp.orig`
  sha256 = `FE2EA96B58E397356AC10D045F21A6D1E013FEEE46085E6B05E648CCE331C4BE`

---

## 2. Sabotage

Edit: removed exactly the line at `Source/GrandpaNight/GNVoiceSubsystem.cpp:357`:
```
	GConfig->SetFile(IniPath, &Persisted);
```

- Pre-sabotage sha256: `FE2EA96B58E397356AC10D045F21A6D1E013FEEE46085E6B05E648CCE331C4BE` (41401 B, 1045 lines)
- Sabotaged sha256:   `D239470892E181AE643A8ADBCCA2908A9ED16A56B6D0F13766FBCD7A7427B38D` (41361 B, 1044 lines; delta 40 bytes = tab + 38-char statement + LF)
- `git diff --stat -- Source/GrandpaNight/GNVoiceSubsystem.cpp` after sabotage: `1 file changed, 33 insertions(+)`; no other statement touched (`SetString` and `Flush` remain at lines 357-358).

### Sabotage build (`-SkipLint`)

Command (detached `Start-Process pwsh ... -RedirectStandardOutput/-RedirectStandardError`, polled):
```
pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1 -SkipLint
```
Output: `_staging/roadmap/w24/w24_sabotage_build.log` (50 lines, 3014 B; stderr file empty)

- `w24_sabotage_build.log:1` = `WARNING: -SkipLint is an EMERGENCY bypass; this build is NOT lint-gated.`
- `w24_sabotage_build.log:26` = `[3/19] Compile [x64] GNVoiceSubsystem.cpp`
- `w24_sabotage_build.log:46` = `Total time in Unreal Build Accelerator local executor: 54.15 seconds`
- `w24_sabotage_build.log:49` = `Result: Succeeded`

### Sabotage suite (`-nullrhi`)

Command:
```
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w24sab_nullrhi
```
Runner output: `_staging/roadmap/w24/w24sab_suite_nullrhi_runner.log` (47 lines; stderr file empty)
Log copy: `_staging/testrun_w24sab_nullrhi_nullrhi.log.copy` (9150 lines)

Measured (matches expectation 405 / 403 / 2, MISSING 0):
- `w24sab_suite_nullrhi_runner.log:28` = `    found       : 405`
- `w24sab_suite_nullrhi_runner.log:29` = `    verdict     : 405   (Success 403 + Fail 2)`
- `w24sab_suite_nullrhi_runner.log:31` = `    MISSING     : 0`
- `w24sab_suite_nullrhi_runner.log:39` = `  STATE          : COMPLETE-FAILED`
- `w24sab_suite_nullrhi_runner.log:41` = `  FAIL[1] COMPLETE but 2 test(s) FAILED. This is a real, finished, red run.`
- `w24sab_suite_nullrhi_runner.log:45` = `    [2026.12.16-15.33.20:902][950]LogAutomationController: Error: Test Completed. Result={Fail} Name={LanguagePersistsToAnIniFile} Path={GrandpaNight.Voice.LanguagePersistsToAnIniFile}`
- `w24sab_suite_nullrhi_runner.log:46` = `    [2026.12.16-15.33.22:285][109]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
- `w24sab_suite_nullrhi_runner.log:47` = `  EXITCODE 1`

Failing assertion in the log copy:
- `_staging/testrun_w24sab_nullrhi_nullrhi.log.copy:2819` = `Found 405 automation tests based on 'GrandpaNight+NightWithGrandpa'`
- `...:2974` = `GrandpaNight.Voice.LanguagePersistsToAnIniFile` (in roster)
- `...:5517` = `Test Started. Name={LanguagePersistsToAnIniFile} Path={GrandpaNight.Voice.LanguagePersistsToAnIniFile}`
- `...:5520` = `[2026.12.16-15.33.20:902][950]LogAutomationController: Error: Test Completed. Result={Fail} Name={LanguagePersistsToAnIniFile} Path={GrandpaNight.Voice.LanguagePersistsToAnIniFile}`
- `...:5522` = `[2026.12.16-15.33.20:902][950]LogAutomationController: Error: Expected 'SetLanguage created Saved/GNVoice.ini' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNSubtitleTests.cpp(1166)]`

Sabotage verdict: **VALID** — removing `GConfig->SetFile` turns exactly the new w24 test red with the predicted assertion; the other red is the unchanged by-design chase-geometry test.

---

## 3. Restore

- Restored line 357 via Edit (same tab, same text, LF endings).
- Restored sha256 = `FE2EA96B58E397356AC10D045F21A6D1E013FEEE46085E6B05E648CCE331C4BE` — `MATCH_PRE=True`.
- Byte-for-byte comparison against `w24_sabotage_GNVoiceSubsystem.cpp.orig`: `BYTES=41401 EQUAL_BYTES=True`.
- `git diff --stat -- Source/GrandpaNight/GNVoiceSubsystem.cpp` back to `1 file changed, 34 insertions(+)` (the original w24 diff).
- End-of-lane `git status --porcelain -- Source/`: identical four modified files; file sha256 still `FE2EA96B...`.

---

## 4. Lint-gated merged build

Command (detached via `cmd /c ... > log 2>&1`, polled):
```
pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1
```
Output: `_staging/roadmap/w24/w24_merged_build.log` (184 lines, 8496 B)
Lint receipt: `_staging/lint/lint_report.txt` (1049 B)

Lint lines:
- `w24_merged_build.log:3` = `LINT: generating compile database (compile database stale: E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.cpp is newer)`
- `w24_merged_build.log:6` = `LINT: 77 project translation units, all present in the compile database.`
- `w24_merged_build.log:9` = `LINT: PASS - 0 findings across 77 translation units.`
- `w24_merged_build.log:10` = `LINT: receipt = E:\GNight\_staging\lint\lint_report.txt`
- `_staging/lint/lint_report.txt: GeneratedUtc: 2026-12-16T16:31:31.6806422Z`, `Verdict: PASS`, `ExitCode: 0`, `Findings: 0`, `OutOfScope: 0`, `SourceFiles: 77`, `FilesLinted: 77`, `BrokenDb: False`, `DbTimestampUtc: 2026-12-16T16:28:27.6263796Z`.

UBT lines:
- `w24_merged_build.log:180` = `Total time in Unreal Build Accelerator local executor: 114.89 seconds`
- `w24_merged_build.log:183` = `Result: Succeeded`
- (build ran 94 actions `[94/94]`; `w24_merged_build.log:15` recorded `Invalidating makefile for GrandpaNightEditor (StreamlineExtension.Shared.rsp modified)` after the lint compile-database regeneration touched rsp files — see residuals.)

---

## 5. Merged suites

Commands:
```
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w24merged_nullrhi
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w24merged_rhi -Rhi
```
Runner outputs (merged stdout+stderr):
- `_staging/roadmap/w24/w24merged_suite_nullrhi_runner.log` (46 lines)
- `_staging/roadmap/w24/w24merged_suite_rhi_runner.log` (61 lines)
Log copies:
- `_staging/testrun_w24merged_nullrhi_nullrhi.log.copy` (9115 lines)
- `_staging/testrun_w24merged_rhi_rhi.log.copy` (10257 lines)

### nullrhi verdict (from `w24merged_suite_nullrhi_runner.log`)

- `:21` `=== VERDICT (nullrhi) ===`
- `:22` `  file          : testrun_w24merged_nullrhi_nullrhi.log.copy`
- `:23` `  lines         : 9115   [2026.12.16-16.44.33:058 .. 2026.12.16-16.45.13:583]`
- `:26` `    engine used : 'GrandpaNight+NightWithGrandpa'`
- `:28` `    found       : 405`
- `:29` `    verdict     : 405   (Success 404 + Fail 1)`
- `:31` `    MISSING     : 0`
- `:33` `    roster      : 405 paths enumerated under the banner`
- `:39` `  STATE          : COMPLETE-FAILED`
- `:41` `  FAIL[1] COMPLETE but 1 test(s) FAILED. This is a real, finished, red run.`
- `:45` `    [2026.12.16-16.45.10:071][110]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
- `:46` `  EXITCODE 1`

Log-copy confirmation: `testrun_w24merged_nullrhi_nullrhi.log.copy:2830` `Found 405 automation tests based on 'GrandpaNight+NightWithGrandpa'`; red at `:6303`; new test Success at `:5486` (`Result={Success} Name={LanguagePersistsToAnIniFile} Path={GrandpaNight.Voice.LanguagePersistsToAnIniFile}`); roster entry `:2985`.

### RHI verdict (from `w24merged_suite_rhi_runner.log`)

- `:36` `=== VERDICT (rhi) ===`
- `:37` `  file          : testrun_w24merged_rhi_rhi.log.copy`
- `:38` `  lines         : 10257   [2026.12.16-16.52.19:436 .. 2026.12.16-16.53.17:658]`
- `:41` `    engine used : 'GrandpaNight+NightWithGrandpa'`
- `:43` `    found       : 412`
- `:44` `    verdict     : 412   (Success 411 + Fail 1)`
- `:46` `    MISSING     : 0`
- `:48` `    roster      : 412 paths enumerated under the banner`
- `:54` `  STATE          : COMPLETE-FAILED`
- `:56` `  FAIL[1] COMPLETE but 1 test(s) FAILED. This is a real, finished, red run.`
- `:60` `    [2026.12.16-16.53.06:731][293]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
- `:61` `  EXITCODE 1`

Log-copy confirmation: `testrun_w24merged_rhi_rhi.log.copy:3571` `Found 412 automation tests based on 'GrandpaNight+NightWithGrandpa'`; red at `:7191`; new test Success at `:6337` (`Result={Success} Name={LanguagePersistsToAnIniFile} Path={GrandpaNight.Voice.LanguagePersistsToAnIniFile}`); roster entry `:3726`.

End of suites: `UnrealEditor` / `UnrealEditor-Cmd` process count **0**.

---

## 6. Counts and roster delta vs w23 (measured from log copies)

| Population | w23 file:line banner | w23 found/success/fail | w24 file:line banner | w24 found/success/fail | Unique verdict paths | Roster count | MISSING | Single red (line) |
|---|---|---|---|---|---|---|---|---|
| `-nullrhi` | `testrun_w23merged_nullrhi_nullrhi.log.copy:2844` | 404 / 403 / 1 | `testrun_w24merged_nullrhi_nullrhi.log.copy:2830` | **405 / 404 / 1** | 405 | 405 | 0 | `:6303` `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |
| RHI | `testrun_w23merged_rhi_rhi.log.copy:3597` | 411 / 410 / 1 | `testrun_w24merged_rhi_rhi.log.copy:3571` | **412 / 411 / 1** | 412 | 412 | 0 | `:7191` `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |

Roster delta (unique `Path=` names; banner-enumerated roster agrees):

| Population | Added | Removed | Added name |
|---|---|---|---|
| `-nullrhi` | 1 | 0 | `GrandpaNight.Voice.LanguagePersistsToAnIniFile` |
| RHI | 1 | 0 | `GrandpaNight.Voice.LanguagePersistsToAnIniFile` |

Populations are reported separately and never paired; the 7-test gap is the render roster (`render : 3` nullrhi vs `render : 10` RHI per runner logs).

---

## 7. Timings

| Stage | Launched (local) | Log mtime (local) | Wall | Internal evidence |
|---|---|---|---|---|
| Sabotage build (`-SkipLint`) | 20:15:19.015 | 20:16:21.076 | ~62 s | UBA local executor 54.15 s; `Result: Succeeded` |
| Sabotage suite nullrhi | 20:32:37.263 | 20:33:26.742 | ~49 s | log stamps 15:32:47.509..15:33:25.808 UTC |
| Restore + verify | — | — | — | sha256 byte-identical |
| Lint-gated build | 21:28:25.013 | 21:33:29.726 | ~5 m 05 s | lint GeneratedUtc 16:31:31.681Z; UBA 114.89 s; `Result: Succeeded` |
| Merged nullrhi suite | 21:44:23.668 | 21:45:14.520 | ~51 s | log stamps 16:44:33.058..16:45:13.583 UTC |
| Merged RHI suite | 21:52:14.045 | 21:53:19.103 | ~65 s | log stamps 16:52:19.436..16:53:17.658 UTC |

---

## 8. Commands run (summary)

1. `pwsh -NoProfile -Command "Get-Process UnrealEditor ..."` (preflight, 0 found)
2. `Get-FileHash -Algorithm SHA256 E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.cpp`; `git -C E:\GNight status --porcelain -- Source/`
3. `Copy-Item ... -> _staging/roadmap/w24/w24_sabotage_GNVoiceSubsystem.cpp.orig`
4. Edit remove `GConfig->SetFile(IniPath, &Persisted);` from `GNVoiceSubsystem.cpp:357`
5. `pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1 -SkipLint` (detached, logs under `_staging/roadmap/w24/w24_sabotage_build.*`)
6. `pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w24sab_nullrhi` (detached, runner `_staging/roadmap/w24/w24sab_suite_nullrhi_runner.log`)
7. Edit restore line 357; `Get-FileHash` + byte-equality check vs backup + `git diff --stat`
8. `pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1` (detached via `cmd /c ... > _staging/roadmap/w24/w24_merged_build.log 2>&1`, polled)
9. `pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w24merged_nullrhi` (detached, runner `_staging/roadmap/w24/w24merged_suite_nullrhi_runner.log`)
10. `pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w24merged_rhi -Rhi` (detached, runner `_staging/roadmap/w24/w24merged_suite_rhi_runner.log`)
11. Log-copy verification and roster diff vs `_staging/testrun_w23merged_nullrhi_nullrhi.log.copy` and `_staging/testrun_w23merged_rhi_rhi.log.copy`
12. `Get-Process UnrealEditor,UnrealEditor-Cmd` post-run: 0; `git status --porcelain -- Source/`: unchanged 4 files.

No Unreal Editor was launched by this lane; only the suite runner (`UnrealEditor-Cmd.exe`) and UBT/lint.

---

## 9. Anomalies and residuals (honest)

- **Lint compile-database invalidation:** `w24_merged_build.log:3` regenerated the clang database because `GNVoiceSubsystem.cpp` was newer; UBT then reported `Invalidating makefile for GrandpaNightEditor (StreamlineExtension.Shared.rsp modified)` (`:15`) and rebuilt **94 actions**, including Streamline/NIS engine plugin modules, versus 19 actions in the sabotage build. Non-gating; build finished `Result: Succeeded` and lint PASS 0/77. Not investigated further.
- **Pre-existing plugin warning:** `w24_sabotage_build.log:11` and the merged build carry `Warning: Plugin 'Fab' does not list plugin 'ToolsetRegistry' as a dependency...`; pre-existing, non-gating.
- **Wall-clock timings** are derived from the launch timestamps printed by the launcher and file mtimes; the engine's own log stamps in `run_suite.ps1` output run ~5 h behind local (UTC). Suite durations quoted are engine-log span and runner wall clock.
- **The single red in both populations** is the by-design chase-geometry test `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`, identical to w23; not a regression. `COMPLETE-FAILED` state with EXITCODE 1 is expected for that by-design red.
- **Not done by this lane:** no git commit/push; no Blender/REAPER; no edits to docs/ROADMAP.md, Config, Content, or Source beyond the transient sabotage write+restore; no human audio listen; only the working-tree state was measured (uncommitted w24 changes on top of HEAD `b8efc36`), so these counts describe that tree, not a committed revision.
- **Sabotage build used `-SkipLint`** only for the sabotage step; the final merged build was fully lint-gated.
- Artifacts retained under `_staging/roadmap/w24/`: `w24_sabotage_build.log`, `w24_sabotage_build.stderr.log`, `w24_sabotage_build.pid`, `w24_sabotage_GNVoiceSubsystem.cpp.orig`, `w24sab_suite_nullrhi_runner.log`, `w24sab_suite_nullrhi_runner.stderr.log`, `w24sab_suite.pid`, `w24_merged_build.log`, `w24merged_build.pid`, `w24merged_suite_nullrhi_runner.log`, `w24merged_suite_nullrhi.pid`, `w24merged_suite_rhi_runner.log`, `w24merged_suite_rhi.pid`, `w24_gate_receipt.md`.
