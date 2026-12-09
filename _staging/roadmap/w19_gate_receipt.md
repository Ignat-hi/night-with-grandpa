# w19 MERGED BUILD + SUITE GATE — receipt

**Date:** 2026-12-10
**Lane:** w19-gate (the only lane permitted to touch UBT / launch the editor this wave)
**Tree:** `E:\GNight`, branch `main`, working tree with the whole w19 wave uncommitted
**Nothing was committed or pushed. No `Config/` file was touched. No editor was launched interactively.**

> **Amendment 2026-12-10 02:45 — CORRECTION TO §3 AND §8.** The first version of this receipt
> attributed the build-2 `C2653` to a stale-UHT/stale-DB artifact and marked the mechanism
> `UNVERIFIED`. **That was wrong.** A byte-level check (prompted by team-lead's diagnosis) shows the
> test file spelled the class with an uppercase `P` — `UGNSPatialDownmixLibrary` — while the product
> declares a lowercase `p` — `UGNSpatialDownmixLibrary` (`GNSpatialDownmix.h:614`). It was a real
> one-letter case defect, fixed by team-lead at 01:34:06 (3 occurrences). The same check at 02:45
> confirms the fix is in place: **0 uppercase-P, 13 lowercase-p in the test; 0 uppercase / 1 lowercase
> in the header.** §3 and §8 are corrected; the retracted claim is preserved there as retracted.

---

## 1. Result in one table

| Gate | Result | Evidence |
|---|---|---|
| clang-tidy lint gate (final) | **PASS — 0 findings, 76/76 TUs, exit 0** | `_staging/lint/lint_report.txt`, build-3 log `:9` |
| Editor build (final, gated) | **`Result: Succeeded`, 0 errors** | `_staging/roadmap/w19_gate_build3.log:201` |
| Suite `-nullrhi` | **391 found / 390 Success / 1 Fail / 0 no-verdict / MISSING 0** | `_staging/testrun_w19gate_nullrhi.log.copy` |
| Suite RHI | **398 found / 397 Success / 1 Fail / 0 no-verdict / MISSING 0** | `_staging/testrun_w19gate_rhi_rhi.log.copy` |
| Reds | **exactly one in each population — the by-design chase-geometry test** | §4 |
| Roster diff vs w18merged | **+35 added / 0 removed in both populations** | §5 |
| Processes left behind | **0** | §7 |

The only red in both populations is
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — the test the brief
names as red on purpose. No other test is red, none is missing, and no previously existing test
changed verdict.

---

## 2. Tree stability — the build certified a quiet tree

The brief stated all source lanes had released. They had not. Measured Source/ write times:

| Time (local) | File | Owner |
|---|---|---|
| 00:09:38 | `Tests/GNMenuWidgetRenderTests.cpp` | wave |
| 00:40:15 · 00:41:03 · 00:41:20 | `GNThreat.cpp`, `GNAudioDirector.cpp`, `Tests/GNAudioDirectorTests.cpp` | wave |
| 01:15:46 | `GrandpaNightGameMode.cpp` | **me** (missing include, §6) |
| 01:15:51 | `Tests/GNSubtitleWidgetTests.cpp` | **me** (missing include, §6) |
| 01:34:06 | `Tests/GNSpatialDownmixTests.cpp` | **team-lead — the one-letter case fix (§3)** |
| 01:39:06 | `GNSpatialDownmix.h` | wave |
| 02:07:07 | `Tests/GNPhysicsProfileTests.cpp` | **physics-profile lane, still writing** |
| 02:08:56 · 02:09:44 | `Tests/GNNThreatCollisionTests.cpp` | **physics-profile lane, still writing** |
| 02:10:32 · 02:11:41 | `Tests/GNAudioDirectorTests.cpp` | wave lane, still writing |

At 02:08 I reported this to team-lead and stopped rather than build a moving tree. I then polled
`Source/` every 45 s until it had been quiet for **5 minutes** (last write 02:11:41; quiet window
reached 02:17). The final build launched at **02:17:47**.

**Proof no write raced the build:** a post-build sweep for any `Source/` file with
`LastWriteTime > 2026-12-10 02:17:47` returned **count=0**. The build verdict therefore describes the
tree currently on disk.

Two earlier builds describe trees that no longer exist and are kept only as history (§3).

---

## 3. Build attempts — all three, including the one that failed

All builds: `pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1`
(UBT: `Build.bat GrandpaNightEditor Win64 Development -WaitMutex -2022`, MSVC 14.44.35207).

### Attempt 1 — gated, BLOCKED by the lint gate (exit 3)

Log: `_staging/roadmap/w19_gate_build.log` (tail quoted):

```
LINT: PASS - 0 findings across 76 translation units.
BUILD BLOCKED: lint gate failed (0 findings) - fix them or rerun with -SkipLint
  lint exit code: 3; receipt: E:\GNight\_staging\lint\lint_report.txt
```

Exit 3 is the gate's **RUNNER-ERROR** code, not a finding. Cause, measured: 66 of 76 clang-tidy
processes died with `Allocation failed` — free commit was 4.9 GB because a stray clangd background
indexer held 28.48 GB private commit. I killed that clangd (PID 10808) and its parent `cmd`
(PID 24388), which freed commit to 17.8 GB. Reversible: the LSP plugin respawned it.

### Attempt 1b — same gate, `-Jobs 3`, to get a real verdict

Command: `E:\GNight\.buildfix\lint.ps1 -Jobs 3` → `_staging/roadmap/w19_gate_lint_jobs3.log`:

```
LINT: FAIL - 9 finding(s) across 76 translation units.
```

All nine were `clang-diagnostic-error`:

| File:line | Kind | Action |
|---|---|---|
| `Tests/GNSubtitleWidgetTests.cpp:72,106,146,247` | `NewObject<T>(GetTransientPackage())` — `UPackage` incomplete | **fixed** (§6) |
| `GrandpaNightGameMode.cpp:1100` | `member access into incomplete type 'UPackage'` | **fixed** (§6) |
| `GrandpaNightGameMode.cpp:1118` | `UCFS_FChecker` (format-string check) | known stale-UHT artifact; not edited |
| `Tests/GNSpatialDownmixTests.cpp:557,573` | `UGNSPatialDownmixLibrary` not a class/namespace | did not reproduce on a matching stub (§3, attempt 2/3) |

### Attempt 2 — `-SkipLint`, FAILED (emergency bypass, declared)

⛔ **This build used `-SkipLint`. I am declaring it explicitly:** the lint runner was still
unreliable after the OOM and I needed the compiler's own verdict. It is not the final gate; attempt 3
is fully gated.

Log `_staging/roadmap/w19_gate_build2.log`, 4 errors, all in the new untracked file:

```
GNSpatialDownmixTests.cpp(557,24): error C2653: 'UGNSPatialDownmixLibrary': is not a class or namespace name
GNSpatialDownmixTests.cpp(557,50): error C3861: 'AttachOutcomeName': identifier not found
GNSpatialDownmixTests.cpp(573,24): error C2653: 'UGNSPatialDownmixLibrary': is not a class or namespace name
GNSpatialDownmixTests.cpp(573,50): error C3861: 'ChainStateName': identifier not found
```

`Result: Failed (OtherCompilationError)`, `[56/111]`.

**Diagnosis — CORRECTED: a one-letter case mismatch, fixed by team-lead at 01:34:06.** The test
spelled the class `UGNSPatialDownmixLibrary` (uppercase `P`) while the product declares
`UGNSpatialDownmixLibrary` (lowercase `p`, `GNSpatialDownmix.h:614`); the class and both static
functions exist, and `C2653 'is not a class or namespace name'` was the *qualifier* failing, not a
missing member. This also explains what looked like a contradiction: only the two newly added call
sites carried the wrong spelling — `ResolveChainState` (`:512`/`:522`) and
`SetGNSpatialOutputMode`/`DescribeGNSpatialOutputState` (`:613`/`:615`) were spelled correctly and
compiled, in the same translation unit. I had preprocessed the real TU with MSVC `/P`
(`_staging/roadmap/w19_spatial_msvc.i`, 26 MB) and confirmed the class is fully defined 637 lines
earlier (`:830592` vs uses at `:831229`/`:831245`), with no shadowing declaration in between — which
rules out every "invisible definition" theory, and pointed at the identifier itself.

Byte-level re-check at 02:45: **test 0 uppercase-P / 13 lowercase-p; header 0 uppercase / 1
lowercase.** Build 3 then compiled the file clean at `[57/112]`.

⛔ **RETRACTED: my first version of this receipt called the `C2653` a stale-UHT/stale-DB artifact and
marked the mechanism `UNVERIFIED`.** That was wrong — I had compared line numbers and text shape but
not the case of the identifier. The correction came from team-lead's byte comparison and is confirmed
by the counts above.

### Attempt 3 — gated, FINAL: GREEN

Command: `pwsh -NoProfile -File E:\GNight\.buildfix\build-msvc.ps1`, output
`_staging/roadmap/w19_gate_build3.log` (202 lines), stderr `w19_gate_build3.err.log` (**0 bytes**),
launched 02:17:47.

| Line | Text |
|---|---|
| `:9` | `LINT: PASS - 0 findings across 76 translation units.` |
| `:117` | `[57/112] Compile [x64] GNSpatialDownmixTests.cpp` — **the previously failing TU** |
| `:198` | `Total time in Unreal Build Accelerator local executor: 269.91 seconds` |
| `:201` | **`Result: Succeeded`** |

- Error lines (`error C…`) in the whole log: **0**.
- No `WARNING: -SkipLint` line: the gate ran.
- Final lint receipt (`_staging/lint/lint_report.txt`): `Verdict: PASS`, `ExitCode: 0`,
  `Findings: 0`, `FilesLinted: 76`, `Jobs: 8`, `ResponseFiles: 187`, `RunnerExitCode: 0`,
  `BrokenDb: False`, generated `2026-12-09T21:23:28Z` (= 02:23:28 local).
- Artefact: `Binaries/Win64/UnrealEditor-GrandpaNight.dll`, **6,593,536 B**, mtime
  **2026-12-10 02:27:14**.
- ⚠ **UNVERIFIED: the wrapper process's own exit code.** The `Start-Process -PassThru` object did not
  survive the poll boundary, so I quote the compiler's own `Result: Succeeded` rather than a number I
  did not read. The artefact mtime and the 0-byte stderr corroborate it.

---

## 4. Suites — commands, counts, reds

Run one at a time with the project's own runner, each detached to a log and polled:

```
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w19gate
pwsh -NoProfile -File E:\GNight\_staging\run_suite.ps1 -Tag w19gate_rhi -Rhi
```

| | `-nullrhi` | RHI |
|---|---|---|
| runner log | `_staging/roadmap/w19_gate_suite_nullrhi_runner.log` | `_staging/roadmap/w19_gate_suite_rhi_runner.log` |
| engine log (copy the runner counted) | `_staging/testrun_w19gate_nullrhi.log.copy` | `_staging/testrun_w19gate_rhi_rhi.log.copy` |
| engine log (as written) | `_staging/testrun_w19gate_nullrhi.log` (1,297,724 B) | `_staging/testrun_w19gate_rhi_rhi.log` |
| filter as the engine received it | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`; `engine used : 'GrandpaNight+NightWithGrandpa'` | same |
| `Found N automation tests` banner | **391** (`:2843`) | **398** (`:3594`) |
| `Test Completed.` lines (counted by me) | **391** | **398** |
| `Result={Success}` | **390** | **397** |
| `Result={Fail}` | **1** | **1** |
| `Result={None}` (missing verdict) | **0** | **0** |
| MISSING (found − verdict) | **0** | **0** |
| runner state | `COMPLETE-FAILED`, `EXITCODE 1` | `COMPLETE-FAILED`, `EXITCODE 1` |

> **Note on an earlier run.** A `-nullrhi` run on the pre-fix tree measured 386 Success + 5 Fail. The
> four extra reds were stale test assertions that the `w19-suite-fix` lane fixed by 02:11:41. The runs
> in this table started 02:29:39 and 02:32:13 on a `Source/` tree frozen since 02:11:41 (0 writes
> after the build stamp 02:17:47, re-verified at 02:45), so they measure the current tree and
> supersede that earlier run.

Exit code 1 is the runner's documented **"COMPLETE, and at least one Fail"** — a real, finished, red
run, not an infrastructure error (no `EMPTY`, no `INCOMPLETE`, no crash lines, `Queue Empty: 0`).
Counts are from each log's own `Test Completed.` lines; `Measure-Object -Line` and `.Matches.Count`
were not used.

### The one red (identical in both populations)

`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`

Its own failure text (`_staging/testrun_w19gate_rhi_rhi.log.copy:6921`; nullrhi `:6131`):

> `CONTRACT NOT EXERCISED - this test is RED on purpose, and the residual is LEVEL GEOMETRY, not a
> missing seam. … NOT decided: that those gates are SATISFIABLE IN THEIR OWN LEVELS. … UNTIL THEN the
> proof is a PIE run … [E:\GNight\Source\GrandpaNight\Tests\GNChaseTests.cpp(2164)]`

This is the brief's permitted red. **No other red exists in either population.**

### Warnings that are not passes (not regressions, present in both populations)

Three tests log `Warning: CONTRACT NOT EXERCISED (this is not a pass)` and still report
`Result={Success}` — three in `-nullrhi`, the same three with RHI:

- `NightWithGrandpa.GNChase.Geometry.ContractIsDeclaredNotAssumed`
- `NightWithGrandpa.GNChase.Geometry.FallDeathIsAsymmetricAndPinned`
- `NightWithGrandpa.GNChase.Geometry.StalkAcceptanceRadiusIsParkWideOnAParkSizedDeck`

They are pre-existing, count as Success by the engine's own verdict, and are recorded here so the
word "green" is not read as more than it is.

---

## 5. Roster diff vs the w18merged receipts

Bases: `_staging/testrun_w18merged_nullrhi.log.copy` (356 paths) and
`_staging/testrun_w18merged_rhi.log.copy` (363 paths). Paths were extracted from each log's own
`Path={…}` fields, sorted and compared (`comm`). Evidence files:
`_staging/roadmap/w19_gate_roster_{base,w19,added,removed}_{nullrhi,rhi}.txt`.

**`-nullrhi`: 356 → 391. RHI: 363 → 398. Added 35 / removed 0 in BOTH populations.** The 7-test
nullrhi↔RHI gap is the render roster, unchanged from w18 (356 vs 363).

Added (all 35 report `Result={Success}` in both populations — checked test-by-test):

| Family | Count | Paths |
|---|---|---|
| `GrandpaNight.SpatialDownmix.*` | 11 | EveryStateHasAGreppableName · ChainStateIsPresentPendingOrAbsent · AttachVerdictRefusesAMissingMixerDevice · EngineWidthContractLeavesTheStageDormant · FoldAppliesItsTwoDocumentedCorrections · FoldEngagesOnlyWhenTheDeviceIsNarrower · ForcedBypassIsHonestAtEveryWidth · ModeWidthsAndAutoResolution · StateStringNamesTheDormancyAndTheOwner · StatusAndBypassAgreeOnEveryWidth · WideDeviceGetsABitExactCopy |
| `GrandpaNight.SubtitleWidget.*` | 4 | FreshWidgetIsInvisibleAndHasNoBinding · PollsTheSubsystemLanguageItWasGiven · ScaleMultiplierDerivesFontAndBand · VisibilityIsDerivedFromTextOnly |
| `NightWithGrandpa.Loading.Seam.*` | 3 | InstantiatesDrivesAndDismisses · LevelNameMapsToTheAuthoredArea · RefusedSourceStillDismisses |
| `NightWithGrandpa.Menu.Widget.Credits*` | 3 | CreditsComeFromTheProvenanceRegister · CreditsPageIsBilingual · CreditsPageIsReachableFromTheMainMenu |
| `GrandpaNight.Difficulty.*` | 3 | NormalWritesTheShippedValues · PhaseMultipliersReachTheConsumer · SelectionPersistsThroughTheSettingsRoundTrip |
| `GrandpaNight.Audio.*` + `GrandpaNight.MetaSound.*` | 4 + 4 | EarModeReaimsTheOneShotRing · MusicOneShotFollowsTheTrim · OneShotEntryPointsSyncTheMixWorld · PcmParser.MalformedChunkTables · ContractMapping · FootstepKeepsTheLoosePath · MissingAssetFallsBackAndLogsOnce · StingerPlaysThroughTheSeam |
| `NightWithGrandpa.GNThreat.Collision.*` (physics-profile lane) | 3 | EndoskeletonProfileIsDeclaredInTheProjectIni · EndoskeletonProfileResolvesToTheDesignedTable · ThreatCdoCarriesTheNamedProfile |

The brief's arithmetic estimate was "+32 plus the physics-profile tests"; the measured figure is
**+35 = 32 + 3 physics-profile**, which matches exactly. **0 removed**, so no test that existed in w18
is missing.

---

## 6. Source edits I made (both mechanical, both in this wave's files)

1. **`Source/GrandpaNight/GrandpaNightGameMode.cpp:24-27`** — inserted before `#include "EngineUtils.h"`:

   ```cpp
   // UPackage is only forward-declared by Engine/World.h; BeginNightLoadingScreen
   // calls GetOutermost()->GetName() and needs the complete type.
   #include "UObject/Package.h"
   ```

   Why: lint finding at `:1100` — `member access into incomplete type 'UPackage'` on
   `World->GetOutermost()->GetName()`. A missing include, nothing else. The second finding at that
   file (`:1118`, `UCFS_FChecker`) was **not** edited; it is the known stale-UHT diagnostic and the
   final gated lint is clean.

2. **`Source/GrandpaNight/Tests/GNSubtitleWidgetTests.cpp:56-58`** — inserted after
   `#include "Misc/ConfigCacheIni.h"`:

   ```cpp
   // GetTransientPackage() returns UPackage*, which the NewObject overloads take as
   // UObject*: the derived-to-base conversion needs the complete type.
   #include "UObject/Package.h"
   ```

   Why: four lint findings (`:72,106,146,247`) — `NewObject<T>(GetTransientPackage())` needs the
   complete `UPackage` for the derived-to-base conversion. Missing include only; no test logic touched.

**No other file was edited by this lane.** I did not touch `Config/`, `_staging/roadmap/w19/*.py`,
`w19_run.ps1`, or any other lane's sources. `GNSpatialDownmixTests.cpp` and `GNSpatialDownmix.h`
were **not** edited by me: the build-2 failure was the one-letter case mismatch in the test file,
fixed by team-lead at 01:34:06 (§3), and `GNSpatialDownmix.h`'s last write was team-lead's 2-line
comment at 01:39:06.

---

## 7. Process cleanup

After the final build and after both suite runs:

```
(Get-Process UnrealEditor,UnrealEditor-Cmd).Count  ->  0
```

No editor, no `UnrealEditor-Cmd`, no UBT process was left behind. The suite runner terminates its own
engine process; I verified the count after each run rather than assuming it.

---

## 8. UNVERIFIED, and what this receipt does not claim

- ~~The exact mechanism of the build-2 `C2653`~~ — **RESOLVED, not `UNVERIFIED`:** a one-letter case
  mismatch in the test file (`UGNSPatialDownmixLibrary` vs `UGNSpatialDownmixLibrary`), fixed by
  team-lead at 01:34:06 and byte-verified at 02:45 (§3, amendment at the top).
- **The build-3 wrapper process exit code** — not captured; the compiler's own `Result: Succeeded`,
  the 0-byte stderr and the fresh DLL are the evidence.
- **Nothing about runtime behaviour.** This lane proves the tree compiles and the headless suite is
  green apart from the by-design red. It ran no PIE, no packaged build, no render gate.
- The 3 "CONTRACT NOT EXERCISED (this is not a pass)" warnings (§4) are recorded as warnings, not
  passes.

---

## 9. Log and artefact index

| Path | What |
|---|---|
| `_staging/roadmap/w19_gate_build.log` | build attempt 1 — blocked by lint, exit 3 |
| `_staging/roadmap/w19_gate_lint_jobs3.log` | lint at `-Jobs 3`: 9 findings |
| `_staging/roadmap/w19_gate_build2.log` | build attempt 2 — `-SkipLint`, 4× C2653/C3861, Failed |
| `_staging/roadmap/w19_gate_build3.log` | **build attempt 3 — gated, `Result: Succeeded`** |
| `_staging/roadmap/w19_gate_build3.err.log` | 0 bytes |
| `_staging/lint/lint_report.txt` | final lint receipt: PASS, 0 findings, 76/76 |
| `_staging/roadmap/w19_gate_suite_nullrhi_runner.log` | runner verdict, `-nullrhi` |
| `_staging/roadmap/w19_gate_suite_rhi_runner.log` | runner verdict, RHI |
| `_staging/testrun_w19gate_nullrhi.log` / `.log.copy` | engine log, `-nullrhi` (copy = what was counted) |
| `_staging/testrun_w19gate_rhi_rhi.log` / `.log.copy` | engine log, RHI |
| `_staging/roadmap/w19_gate_roster_*.txt` | base / w19 / added / removed rosters, both populations |
| `_staging/roadmap/w19_spatial_msvc.i` | MSVC `/P` output of the failing TU (diagnostic, 26 MB) |
| `_staging/roadmap/w19_probe_spatial.cpp`, `w19_probe_spatial.i` | minimal probe (diagnostic) |
| `_staging/roadmap/w19_spatial_testA.i`, `w19_spatial_testB.i`, `w19_*.log` | bisection copies (diagnostic) |

Scratch probe artefacts placed in `Intermediate/` during diagnosis
(`W19ProbeSpatial.cpp.obj.rsp`, `.dep.json`, `.sarif`) were **deleted**; a re-scan returns 0.

---

## 10. LEAD CORRECTION — 2026-12-10, appended by the orchestrator after the gate

This section corrects one claim above. It does not delete the gate's record; it supersedes the
flagged passages.

### 10.1 The build-2 `C2653` was a REAL one-letter case mismatch, not stale-UHT generation

The receipt's §5 ("Diagnosis, and what is UNVERIFIED"), its §3 table row `Tests/GNSpatialDownmixTests.cpp:557,573`
("did not reproduce on a matching stub") and its residual list are **superseded for this item**. The
mechanism is measured, not unverified:

- Product declaration (`Source/GrandpaNight/GNSpatialDownmix.h:612`, functions at `:694`/`:700`):
  the class name after `UGNS` is a **lowercase 'p'** — bytes `55 47 4e 53 70 61 74 69 61 6c` = `UGNSpatialDownmixLibrary`.
- As authored, the test referenced a name that does not exist: `UGNSPatialDownmixLibrary` —
  bytes `55 47 4e 53 50 61 74 69 61 6c`, **uppercase 'P'**, at `Tests/GNSpatialDownmixTests.cpp:557`
  and `:573` plus a comment at `:35`. The rest of the same file already used the correct spelling
  (13 occurrences at `:416`–`:522` before the fix).
- The lead replaced the 3 wrong occurrences at **01:34:06** — the very mtime this receipt lists in
  §5 — BEFORE build attempt 3. The call sites did **not** compile "unchanged": the identifier's case
  changed at those two lines, which is exactly why they compiled. "Stale-UHT cascade" was a valid
  factor for the `UCFS_FChecker` / `NewObject` findings (resolved by the gate's two include fixes and
  the UHT regen), but it was **not** the cause of the C2653.

Also for attribution: the two writes listed as "the owning lane wrote … (01:34:06) / … (01:39:06)"
were made by the orchestrator — the case fix, and a 2-line comment in `GNSpatialDownmix.h` correcting
the Resonance Audio ini pointer from `Config/DefaultEngine.ini:24` (stale) to `:29` (re-measured).
No audio lane was editing those files at that time.

### 10.2 Double corroboration: two fully gated post-fix builds and two suite pairs agree exactly

| Run | Build log | Result | Suite logs | Counts |
|---|---|---|---|---|
| suite-fix lane | `_staging/w19gate2_build.log` (285.16 s, ended 02:20:44, `Result: Succeeded` :201) | green | `_staging/testrun_w19gate2_nullrhi.log.copy` / `_staging/testrun_w19gate2_rhi_rhi.log.copy` | 391/390/1 and 398/397/1, MISSING 0 |
| gate lane | `_staging/roadmap/w19_gate_build3.log` (269.91 s, ended 02:28:03, `Result: Succeeded` :201) | green | `_staging/testrun_w19gate_nullrhi.log.copy` / `_staging/testrun_w19gate_rhi_rhi.log.copy` | 391/390/1 and 398/397/1, MISSING 0 |

The orchestrator independently recounted both `w19gate2` copies (`grep -c "Test Completed."` = 391
and 398; `Result={Success}` = 390/397; `Result={Fail}` = 1/1; banners at `:2835` and `:3605`) and
independently diffed the rosters against the w18 baselines: **+35 added / 0 removed in both
populations, identical lists**, RHI-only set = the 7 render tests. The `w19gate` copy pair was
produced by the gate's parallel runs and matches on every count, so the numbers are corroborated by
two independent executions.
