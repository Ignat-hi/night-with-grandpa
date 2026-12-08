# Suite timing and flake audit — 2026-12-07

**Lane:** read-only. The only file written is this one. No build, no editor, no project edits.

**Inputs**

| run | log | date (log stamps, UTC) | roster |
|---|---|---|---|
| Suite of record (post-E1) | `_staging/testrun_w99e1_nullrhi.log.copy` | 2026-12-07 06:54:58 | 270 found / 269 Success / 1 Fail |
| Pre-E1 | `_staging/testrun_w99w5_nullrhi.log` | 2026-12-07 05:00:56 | 270 / 268 / 2 |
| Last RHI (pre-5.9 tree) | `_staging/testrun_w91e_rhi.log` | 2026-11-05 11:03:58 | 263 / 262 / 1 |

`.copy` was compared byte-for-byte with `testrun_w99e1_nullrhi.log`: identical (`cmp` → equal), so the suite-of-record receipt and its source are the same file.

**Method.** Each log carries one `LogAutomationController: … Test Started. Name={…} Path={…}` line
and one `Test Completed. Result={…} Name={…} Path={…}` line per test. Per-test duration was taken
as the line-prefix timestamp delta (`[YYYY.MM.DD-HH.MM.SS:mmm]`, millisecond resolution), pairing
Start→Complete by Path. All three runs are **strictly serial** — max concurrent tests = 1, and
every Completed path matched the immediately preceding Started path (0 mismatches, checked), so
the pairing is exact rather than assumed.

---

## 0. Headline

1. **The suite is fast.** 270 tests in **10.844 s** of wall clock (E1), **13.148 s** (pre-E1),
   **20.934 s** (RHI, 5.8-era). The engine process around it is ~30 s / ~45 s / ~56 s
   (log-open → exit), so the suite is the last third of a run.
2. **No test exceeds 5 s in any of the three runs.** The slowest is
   `GrandpaNight.Audio.MixerStateDump` at **2.569 s** — and **2.5 s of that is ten deliberate
   0.25 s quiescence windows** guarding the asynchronous log sink, not product work. It cost
   0.043 s in the 14:59 w99 run, so the guard landed during the w99 wave and is now 23.7 % of
   the whole suite wall time.
3. **No timing flake was observed in the current suite.** Across the three requested logs the
   only verdict difference on a common test is the known E1 cloth repair. A wider scan of the
   nine same-version `testrun_w99*` runs found six cross-run verdict flips, and **every one has a
   deterministic (non-timing) failure message** — none is a timing flake. The one historical
   timing flake in the archive is the 2026-09-30 async-sink ordering failure, and its fix is
   exactly why `MixerStateDump` now costs 2.5 s (§6.3).
4. **The stated `StartTime`/`EndTime` fields do not exist on the UE 5.9 `Test Completed` line.**
   The line carries no timing at all; the engine's real per-test duration is
   `FAutomationTestResults::Duration`, measured with `FPlatformTime::Seconds()` on the worker and
   never printed. The only derivable timing is the line-prefix stamp, which is **UTC wall clock**
   (§1). Every duration in this report is that proxy.

---

## 1. Where the timing actually comes from (engine source)

### 1.1 The `Test Completed` line has no timing fields

- Format string: `AutomationControllerManager.cpp:43`
  `#define AutomationStateFormat TEXT("Test Completed. Result={%s} Name={%s} Path={%s}")`.
- Emitted by `FAutomationControllerManager::ReportAutomationResult`,
  `AutomationControllerManager.cpp:1680-1688`. On **Fail the verbosity is `Error`, not `Display`**
  (`:1681-1684`). Measured: E1 has **269 `Display:` + 1 `Error:` = 270** Completed lines; a
  parser that matches only `Display:` undercounts by exactly the number of red tests (this is
  the same shape `_staging/run_suite.ps1:167` already guards against with `(Display|Error)`).
- The engine's per-test duration is a **separate field that is not logged**:
  - `IAutomationReport.h:141` — `FAutomationTestResults { … float Duration; }` (there is **no
    `StartTime`/`EndTime` member** in UE 5.9's struct, `IAutomationReport.h:86-156`).
  - `AutomationTest.h:312` — `FAutomationTestExecutionInfo { … double Duration; }`.
  - `AutomationTest.cpp:1427` `StartTime = FPlatformTime::Seconds();`,
    `:1520-1521` `double EndTime = FPlatformTime::Seconds(); double TimeForTest = …`,
    `:1536` `OutExecutionInfo.Duration = TimeForTest;` — i.e. **monotonic engine/platform time**.
  - Transport: `AutomationWorkerMessages.h:381` `float Duration = 0;` →
    `AutomationWorkerModule.cpp:214` `Message->Duration = ExecutionInfo.Duration;` →
    `AutomationControllerManager.cpp:1740` `TestResults.Duration = Message.Duration;`.
  - The only `StartTime` members in `AutomationTest.h` belong to `IAutomationLatentCommand`
    (`:662`) and latent-command timeouts (`:5245`, `:5279`). This project uses **zero latent
    commands** (`grep ADD_LATENT_AUTOMATION_COMMAND` over `Source/GrandpaNight` = 0 hits), so none
    of that applies.
- **Consequence:** the `Test Started` line is written at **controller dispatch**
  (`AutomationControllerManager.cpp:916-927`: `Sending RunTest …`, `SendMessage(…RunTests…)`,
  then `UE_LOG(… AutomationTestStarting …)`), and `Test Completed` when the reply is processed.
  The stamp delta is therefore a **superset** of the engine `Duration`: it includes the
  controller→worker handoff and the result message return. Cross-check against tests with known
  internal fixed waits: 0.260 s of wait measures 0.282-0.306 s; 2.500 s of quiet windows measures
  2.569 s — i.e. 20-70 ms of overhead, all in-process.

### 1.2 The line-prefix stamp is UTC wall clock, not engine time

- Stamp formatter: `Runtime/Core/Private/Misc/OutputDeviceHelper.cpp:10-39`
  (`FOutputDeviceHelper::AppendFormatLogLine`). The three branches:
  - `SinceGStartTime`: `Appendf("[%07.2f][%3llu]", FPlatformTime::Seconds() - GStartTime, …)` (`:21-24`)
  - `UTC`: `FDateTime::UtcNow().ToString("[%Y.%m.%d-%H.%M.%S:%s]")` (`:28-30`)
  - `Local`: `FDateTime::Now().ToString(…)` (`:33-34`)
- Which branch is live is the cvar `log.Timestamp`, **default 1 = UTC**
  (`Runtime/Launch/Private/LaunchEngineLoop.cpp:6356-6365`:
  `"1 = Log time stamps in UTC and frame time (default) e.g. [2015.11.25-21.28.50:803][376]"`).
  `GPrintLogTimes` starts at `ELogTimes::None` (`CoreGlobals.cpp:444`) and is set from that cvar
  at startup.
- **Measured confirmation of UTC, not local:** the `Log file open, 12/07/26 11:54:39` banner is
  local time (`OutputDeviceFile.cpp:540` → `FPlatformTime::StrTimestamp()` →
  `FPlatformTime::SystemTime` → `GetLocalTime`, `WindowsPlatformTime.cpp:45-58`), while the same
  run's in-log stamps are **06:54:58** — a 5-hour offset on a UTC+5 host. So `[2026.12.07-06.54.58:569]`
  is UTC, and per-test deltas are UTC wall-clock deltas.
- Caveat: a UTC wall clock can jump under NTP correction. No jump is present in any of these
  runs (strictly increasing stamps, serial execution), but this is a property of the instrument,
  not of the tests.

---

## 2. Total suite wall time

| run | found | first `Test Started` | last `Test Completed` | suite span | `Found` banner → `TEST COMPLETE` | Σ test durations | outside-tests gap | slowest |
|---|---|---|---|---|---|---|---|---|
| E1 (`-nullrhi`) | 270 | 06:54:58.559 | 06:55:09.403 | **10.844 s** | **10.870 s** | 10.488 s | 0.356 s | 2.569 s |
| pre-E1 (`-nullrhi`) | 270 | 05:00:56.519 | 05:01:09.667 | **13.148 s** | 13.174 s | 12.870 s | 0.278 s | 2.567 s |
| RHI (`w91e`) | 263 | 11:03:58.479 | 11:04:19.413 | **20.934 s** | 21.013 s | 17.402 s | 3.532 s | 0.840 s |

Notes:

- "outside-tests gap" = suite span − Σ durations. E1/pre-E1 spend ~0.3 s in dispatch; the RHI run
  spends **3.5 s** in inter-test gaps (largest single gap 0.205 s), consistent with the editor
  ticking a rendering frame between automation steps when RHI is up. The null-rhi population does
  not pay that.
- The engine's `**** TEST COMPLETE. EXIT CODE: N ****` marker is **not** a test count and **not**
  used here. `AutomationCommandline.cpp:495-500` sets `ExitCode = bHasFailures ? -1 : 0`; all
  three logs print `-1` (each has at least one Fail) and `RequestExitWithStatus(1, 255, …)`.
  `run_suite.ps1` maps its own exit codes from the arithmetic; keep using it.
- Process wall time, for context only (log open local → exit local): E1 ≈ 30 s, pre-E1 ≈ 45 s,
  RHI ≈ 56 s. The pre-suite part is editor boot, not tests.

---

## 3. Top-20 slowest tests — suite of record (E1, 270 tests)

| # | seconds | result | test |
|---|---|---|---|
| 1 | **2.569** | Success | `GrandpaNight.Audio.MixerStateDump` |
| 2 | **1.006** | Success | `GrandpaNight.Module.NoEditorOnlyDependency` |
| 3 | 0.395 | Success | `GrandpaNight.Cloth.SimStaysFiniteAndSeated` |
| 4 | 0.295 | Success | `GrandpaNight.AudioFootstep.ShippingPath.FiresOnPlayerMovement` |
| 5 | 0.282 | Success | `GrandpaNight.AudioFootstep.ShippingPath.RePrimesTheCadenceOnAPawnSwap` |
| 6 | 0.268 | Success | `GrandpaNight.Audio.FootstepRateLimit` |
| 7 | 0.252 | Success | `GrandpaNight.Audio.ClipInventory` |
| 8 | 0.246 | **Fail** | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` |
| 9 | 0.140 | Success | `GrandpaNight.Module.GateDetectsUnrealEd` |
| 10 | 0.079 | Success | `NightWithGrandpa.Cutscene.ActuallyPlays` |
| 11 | 0.072 | Success | `GrandpaNight.Cloth.RenderMeshIsPopulatedAndSkinned` |
| 12 | 0.065 | Success | `GrandpaNight.Cloth.AssetHasSimulationData` |
| 13 | 0.064 | Success | `GrandpaNight.Cloth.SimSheetProvenance` |
| 14 | 0.060 | Success | `GrandpaNight.Voice.AllFilesArePcm16Mono48k` |
| 15 | 0.046 | Success | `NightWithGrandpa.GNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce` |
| 16 | 0.042 | Success | `NightWithGrandpa.Audio.Reachability.AllThirteenZonesSurviveInTheExport` |
| 17 | 0.035 | Success | `GrandpaNight.PhysicalMaterial.CensusDistinguishesTwoMeshes` |
| 18 | 0.033 | Success | `NightWithGrandpa.GNChase.Beats.ChaseLureReachesItsOwnGates` |
| 19 | 0.033 | Success | `GrandpaNight.PhysicalMaterial.SharedMaterialIsRefused` |
| 20 | 0.033 | Success | `GrandpaNight.Audio.Volume.VolumeRowsAreOnTheSettingsPage` |

Distribution (E1): n=270, mean **0.039 s**, median **0.017 s**, p95 **0.046 s**, max **2.569 s**.
Nine tests ≥ 100 ms; fourteen ≥ 50 ms. **The top 20 are 6.015 s = 57.4 % of the 10.488 s test
sum; #1 alone is 24.5 %.**

Pre-E1's top rows are the same tests with two I/O-driven stand-outs:
`NoEditorOnlyDependency` **2.316 s** and `Voice.AllFilesArePcm16Mono48k` **0.891 s** (cold file
cache — E1 measures 1.006 s and 0.060 s for the same code). RHI's slowest is
`NoEditorOnlyDependency` **0.840 s**, then `Cloth.SimStaysFiniteAndBounded` 0.388 s (pre-rename),
then `Settings.CVars.GraphicsRowsWriteTheirCVars` 0.354 s. **No run has any test above 5 s.**

---

## 4. Flags: > 5 s, and wait/sleep/elapsed patterns

### 4.1 Tests > 5 s

**None** in `testrun_w99e1_nullrhi.log.copy`, `testrun_w99w5_nullrhi.log`, or
`testrun_w91e_rhi.log`. Largest observed in any of the three: **2.569 s**.

For scale: the runner's process timeout is 3600 s (`_staging/run_suite.ps1:78`), so the current
margin is ~330×. Nothing is near a timeout.

### 4.2 Real-time waits in the test sources (quoted)

There are exactly six wall-clock wait constructs in the suite. Everything else that looks like
time is simulated time (§4.4).

| source | pattern | owning test(s) | measured cost |
|---|---|---|---|
| `GNAudioDirectorTests.cpp:1184-1201` | `WaitForLineContaining(const FString& Needle, double TimeoutSeconds = 5.0)` — `Deadline = FPlatformTime::Seconds() + TimeoutSeconds`, `FPlatformProcess::Sleep(0.005f)` | `MixerStateDump` (calls at `:2436`, `:2487`) | part of 2.569 s |
| `GNAudioDirectorTests.cpp:1221-1238` | `WaitForStableCount(double QuietSeconds = 0.25, double TimeoutSeconds = 3.0)` — returns only after the captured line count has not moved for `QuietSeconds`, 5 ms sleep poll | `MixerStateDump` (`:2562`, `:2564`) — **2 calls × 5 states = 10 × 0.25 s = 2.5 s** | 2.5 s |
| `GNAudioDirectorTests.cpp:1500-1509` | `FPlatformProcess::ConditionalSleep([Deadline](){ return FPlatformTime::Seconds() >= Deadline; }, …)` with a gate + 60 ms margin | `GrandpaNight.Audio.FootstepRateLimit` (`:1436`) | 0.268 s |
| `GNAudioDirectorTests.cpp:2075-2094` | inline `Deadline = FPlatformTime::Seconds() + 5.0` + `FPlatformProcess::Sleep(0.005f)` per clip | `GrandpaNight.Audio.ClipInventory` (49 clips → ≥ 245 ms of poll sleeps) | 0.252 s |
| `GNAudioFootstepTests.cpp:488-492` | `Deadline = FPlatformTime::Seconds() + 0.260` + `ConditionalSleep` — comment: *"the seconds gate is real and reading FPlatformTime, so skipping the wait would make this a flaky test whose failure says nothing about the defect"* | `AudioFootstep.ShippingPath.FiresOnPlayerMovement` | 0.295 s |
| `GNAudioFootstepTests.cpp:710-714` | same 0.260 s deadline | `AudioFootstep.ShippingPath.RePrimesTheCadenceOnAPawnSwap` | 0.282 s |

Related but not a test sleep: `GNClothAssetTests.cpp:3019` `Comp->bWaitForParallelClothTask = true;`
— required so the engine's clothing-data reader (`GetCurrentClothingData_GameThread`) can wait for
the parallel cloth task; that wait is inside the engine, per tick, and is part of the 600-tick sim
in `SimStaysFiniteAndSeated` (0.395 s).

### 4.3 Per-test log output scan

Mining every test's own bracketed output (`BeginEvents` → `EndEvents`) for
`wait|sleep|elapsed|deadline|timeout|settle|stable` finds **0 tests emitting a wait/timing
telemetry line**. Exactly two tests mention timing words, and both occurrences are design prose,
not measurements:

- `NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` — "…hold for FlashlightScareTime 1.20 s; wait until he is close and you die…"
- `NightWithGrandpa.GameplayPark.Night.TheObjectiveIsATenthOfTheNightSoTheClockCannotBeIt` — "…a 360 s night (6 h x RealSecondsPerGameHour 60…)"

### 4.4 Premise corrections (measured)

- **"`StartTime`/`EndTime` on `Test Completed` lines" — false for this engine.** No such fields;
  the line prints `Result/Name/Path` only (§1.1). The `Duration` field exists but is not printed.
- **"the chase tests use real elapsed-seconds windows" — false at the wall-clock level.** The
  chase/terminal tests advance **simulated** time by feeding `DeltaSeconds`:
  `FGNCharacterTestAccessor::Tick(*Pawn, 0.1f)` (`GNChaseTests.cpp:1039`),
  `World.TickFrames(800, 0.1f)` (`GNTerminalStateTests.cpp:2136`), `TickFrames` helpers at
  `GameplayHomeTests.cpp:575` and `GNTerminalStateTests.cpp:1008`. Their measured durations are
  20-50 ms. The 20 s / 26 s beat windows are game-time, not host-time.
- `AddSeconds`: 0 hits under `Source/GrandpaNight`.
- `StartTimeSeconds`/`Elapsed` hits in test files are product row fields and simulated-time
  accumulators (`GNFearToolsTests.cpp:545`, `:826-843` `Elapsed += Step`), not waits.

---

## 5. Test sets across the three logs

### 5.1 E1 vs pre-E1 (same 5.9 wave, 06:54 vs 05:00)

**Identical rosters: 270 paths each, zero names in one and not the other.** One verdict differs:

| test | pre-E1 | E1 | interpretation |
|---|---|---|---|
| `GrandpaNight.Cloth.SimConstraintsAreAuthored` | **Fail** | **Success** | the documented E1 cloth-constraint repair (working tree), not a flake. AGENTS §4 and `_staging/roadmap/e1_cloth_receipt.md`. |

No other verdict differs on any of the 270 common tests. This is the cleanest flake test available:
same machine, same tree, same roster, ~2 h apart — **zero non-deterministic verdict movement**.

### 5.2 E1 vs RHI (`w91e`, 2026-11-05, pre-5.9)

254 common paths. The differences are **population + version**, not flakes:

**RHI-only (9)** — 7 are the render tests that `-nullrhi` never lists, and 2 are pre-rename names:

| RHI-only name | why |
|---|---|
| `NightWithGrandpa.Calibration.Widget.RendersThePatch` | render test (needs RHI) |
| `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` | render test |
| `NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState` | render test |
| `NightWithGrandpa.Menu.Widget.NightResultPageRenders` | render test |
| `NightWithGrandpa.Menu.Widget.PausePageRenders` | render test |
| `NightWithGrandpa.Menu.Widget.RendersPixels` | render test |
| `NightWithGrandpa.Menu.Widget.SettingsRenders` | render test |
| `GrandpaNight.Cloth.SimStaysFiniteAndBounded` | renamed → `SimStaysFiniteAndSeated` |
| `NightWithGrandpa.GNChase.Noise.FootstepRateLimitRejectsBurst` | renamed → `FootstepRateLimitDrivesTheRealTick` (source says so at `GNChaseTests.cpp:219`) |

**E1-only (16)** — the two rename targets plus 14 tests added after 2026-11-05:
`Cloth.SimStaysFiniteAndSeated`, `Chase.Noise.FootstepRateLimitDrivesTheRealTick`,
`Cloth.SimConstraintsAreAuthored`, `Calibration.Widget.{ApplyAndCancelCloseTheScreen,
FinishedSessionDoesNotRestart, ManualEntryCommitsOnEnter, PagesDoNotInheritMeasurements}`,
`Cutscene.ScriptTableMatchesTheAssets`,
`GNChase.Beats.{ChaseLureReachesItsOwnGates, ContactMustBeEstablishedBeforeItCanBeLost,
NoThreatIsNotContact}`, `GNChase.Noise.FootstepCadenceFollowsTheTwoSpeeds`,
`GNFearTools.Battery.ShippedTunablesMatchTheTranscription`,
`GNThreat.Mesh.{AnimationsDoNotScaleBones, RenderedHeightMatchesTheCapsule}`,
`Settings.Ownership.PreFixProfileLoadsConfigOwned`.

**Verdicts on the 254 common paths: zero differences.** In particular the by-design red
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` is **Fail in all
three logs**.

Never pair an RHI count with a `-nullrhi` delta: the render tests are absent from the null-rhi
roster, not skipped, so they cannot appear in any null-rhi count (`run_suite.ps1:349` says the
same).

---

## 6. Flake candidates

### 6.1 Across the three requested logs

**None.** One verdict difference, and it is the known E1 cloth repair.

### 6.2 Wider same-version scan — the nine `testrun_w99*` runs (2026-12-06/07)

Because three logs can miss a flake that only fires occasionally, every `testrun_w99*` log was
scanned. Six tests change verdict across the wave. **Every failure message is a deterministic
value/state assertion; none is timing-flavoured.** In the whole wave there is **not one failure
line containing `elapsed|timeout|wait|settle|stable|deadline|frame|delta`**.

| test | where red | failing assertion (quoted) | reading |
|---|---|---|---|
| `GrandpaNight.Audio.MixerStateDump` | `w99e` only | `Expected 'state=…::Wander reports a numeric gain for the rain bed' to be true` (×15 across all 5 states) | The MIXER line **was found** (no "emits one MIXER line" failure); 15 gain fields failed to parse. Deterministic format/product mismatch during the wave, **not** the async capture going missing. |
| `NightWithGrandpa.Calibration.Widget.ButtonsGreyUntilActive` | `w99e` only | `Expected 'Cancel is greyed on the last page, where cancelling is over' to be false` | Deterministic widget-state assertion. Green in `w99` before and `w99f` after → intermediate tree state while the wave edited files, not timing. |
| `NightWithGrandpa.GNNit.Clamping.PaperWhite` | `w99e` only | `Expected 'a NaN policy floor falls back to the 100-nit SDR reference white' to be 100.000000, but it was 250.000000` | Deterministic value. Same green→red→green shape. |
| `NightWithGrandpa.Settings.CVars.MenuRowsEmitCVarReceipts` | `w99`, `w99e`, `w99f` | `Expected 'row GlobalIllumination actually moved a cvar it owns' to be true` | Deterministic CVar behaviour; green from `w99g` on. |
| `GrandpaNight.PhysicalMaterial.SharedMaterialIsRefused` | `w99g` only | refusal log: `slot.material_owned_by_another_surface: /Game/Art/Tower/SM_TowerDecks slot 0 holds … ordinal 1, requested ordinal 2 -- DUPLICATE the material first` | Deterministic asset/slot state (content was being re-saved in the wave). |
| `GrandpaNight.Menu.ButtonAnim.EveryReachableStateMeetsWCAAG` | `w99w4` only | `Expected 'the page's own backdrop is the constant this ratio is measured against' to be true` — exact equality, `GNMenuButtonAnimTests.cpp:530-531` | Deterministic constant/CDO equality, and its own comment at `:516-522` documents the fix that makes it pass. `w99w4b`, 10 min later, is green. Not a render flake — this is pure colour math, no pixels. |

Also tracked, not a flake: `Cloth.SimConstraintsAreAuthored` is Success in `w99` (14:59),
**Fail in `w99e`…`w99w5`**, Success again in E1 after the repair. The AGENTS §4 account matches
this timeline exactly.

**Timing variance without verdict change** (the real flake surface, all I/O-bound, all far from
any timeout):

| test | RHI 11-05 | pre-E1 05:00 | E1 06:54 | cause |
|---|---|---|---|---|
| `Module.NoEditorOnlyDependency` | 0.840 | **2.316** | 1.006 | cold/warm file cache over `Engine/Source` + `Engine/Plugins` scans |
| `Voice.AllFilesArePcm16Mono48k` | 0.074 | **0.891** | 0.060 | decodes 44 WAV files from disk |
| `PhysicalMaterial.MoreThanOneSurfaceIsResolvable` | — | 0.282 | 0.030 | asset load cache |
| `PhysicalMaterial.CensusDistinguishesTwoMeshes` | — | 0.276 | 0.035 | asset load cache |
| `Audio.MixerStateDump` | 0.049 | 2.567 | 2.569 | **structural**: quiet windows added during the wave |

None of these has ever changed a verdict in the observed runs.

### 6.3 The one genuine timing flake in the archive — and its fix

The 2026-09-30 async-sink ordering failure is the historical instance, and it is worth keeping as
the canonical example because the failure text looks like a product bug:

- `_staging/testrun_two_fixes.log` (10:49:45) — `MixerStateDump` Fail:
  `Expected 'state=…::Wander emits one MIXER line' to be false.` for all five states.
- `_staging/testrun_mixer_diag.log` (10:52:01) — same, but now with the capture count:
  `(captured 2 line(s) this iteration)`, `3`, `3`, `0`, `0` — i.e. the lines were **in flight**
  when the test read once.
- `_staging/testrun_after_race_fix.log` (10:56:57) — still Fail, same `captured 2/3/3/0/0`.
- `_staging/testrun_after_wait.log` (10:58:34) — **Success** after the bounded wait.

The fix is the `WaitForLineContaining` / `WaitForStableCount` pair quoted in §4.2, and its own
comment (`GNAudioDirectorTests.cpp:1171-1182`) says exactly this: *"a line that SetThreatState
emitted synchronously is not yet in Lines when the call returns. Reading once therefore found
nothing… the ordering has to be waited out rather than locked."*

### 6.4 Verdict

- Current suite: **no observed timing flake**; no timing-flavoured failure in any w99 run.
- The flake risk is real but **contained and bounded**: the four async-log-sink tests
  (`MixerStateDump`, `ClipInventory`, the two ShippingPath footstep tests, `FootstepRateLimit`)
  are the only tests with host-time waits, and every wait is deadline-bounded (3-5 s for the log
  sink, 260 ms for the footstep gates). The maximum exposure if a wait times out is a red test,
  not a hang.
- A future flake should be sought in those five tests first; a timing flake elsewhere is not
  supported by any evidence on disk.

---

## 7. Can the slow tests be shortened? (one line each, top 20)

| # | test | one-line verdict |
|---|---|---|
| 1 | `Audio.MixerStateDump` (2.569 s) | **The duration is the safety margin, not the subject.** 2.5 s = ten 0.25 s quiescence windows; lowering `QuietSeconds` re-opens the exact Sep-30 flake. Only defensible saving: reuse the previous iteration's settled count for the next "before" wait (~1.25 s), and only with a measured sink-latency receipt. |
| 2 | `Module.NoEditorOnlyDependency` (1.006 s) | Duration is a filesystem scan of `Engine/Source` + `Engine/Plugins`, not the assertion. Safe optimization: memoize the module-type map for the process (engine tree cannot change mid-run); do **not** cut the scan, which is what makes the gate non-blind. |
| 3 | `Cloth.SimStaysFiniteAndSeated` (0.395 s) | 30 warmup + **600 sim ticks at 1/60 s** (`GNClothAssetTests.cpp:3081-3084`); the 10 simulated seconds are the subject. Keep. |
| 4 | `AudioFootstep.ShippingPath.FiresOnPlayerMovement` (0.295 s) | A real 0.260 s `FPlatformTime` gate wait; the test's own comment says skipping it makes it flaky. Keep. |
| 5 | `AudioFootstep.ShippingPath.RePrimesTheCadenceOnAPawnSwap` (0.282 s) | Same 0.260 s gate wait, same reason. Keep. |
| 6 | `Audio.FootstepRateLimit` (0.268 s) | Deliberate wait past the real seconds gate + 60 ms margin. Keep. |
| 7 | `Audio.ClipInventory` (0.252 s) | 49 clips × 5 ms poll for the async "loaded" line; the poll granularity is the async-sink guard. Shortening the sleep risks the same class of flake for ~0.15 s. Keep. |
| 8 | `GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` (0.246 s, red by design) | Loads the real levels; the real-level geometry is the subject (a synthetic fixture would make the test meaningless). Keep. |
| 9 | `Module.GateDetectsUnrealEd` (0.140 s) | Second `BuildModuleTypeMap` call, warm cache; benefits from the same memoization as #2, nothing else to cut. |
| 10 | `Cutscene.ActuallyPlays` (0.079 s) | Creates a world + GameInstance and plays a sequence; the fixture is the subject. Keep. |
| 11-13 | `Cloth.RenderMeshIsPopulatedAndSkinned` / `AssetHasSimulationData` / `SimSheetProvenance` (0.072/0.065/0.064 s) | Asset loads and collection walks; the authored data is the subject. Keep. |
| 14 | `Voice.AllFilesArePcm16Mono48k` (0.060 s) | Decodes all 44 delivered WAVs; the file set is the subject (and it is already the cheapest of the I/O tests). Keep. |
| 15 | `GNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce` (0.046 s) | 800 simulated frames; the frames past the win are the subject. Keep. |
| 16 | `Audio.Reachability.AllThirteenZonesSurviveInTheExport` (0.042 s) | Reads four real `.umap` files; the real maps are the subject. Keep. |
| 17-20 | `PhysicalMaterial.CensusDistinguishesTwoMeshes`, `ChaseLureReachesItsOwnGates`, `PhysicalMaterial.SharedMaterialIsRefused`, `Audio.Volume.VolumeRowsAreOnTheSettingsPage` (0.033-0.035 s) | Asset/widget fixtures; already negligible. No action. |

**Bottom line on shortening:** only #1 and #2 have real time in them, and both are instruments
(file-scan breadth and async-sink quiescence). The rest of the suite is already ~40 ms average;
there is no meaningful speed-up to win, and the risky cuts would trade a 2.5 s guard for the
class of flake this project has already paid for once.

---

## 8. Residual / UNVERIFIED

1. **The engine's own `Duration` is unmeasurable from these logs.** It is computed
   (`AutomationTest.cpp:1427/1520-1521/1536`) and transported (`AutomationWorkerModule.cpp:214` →
   `AutomationControllerManager.cpp:1740`) but never printed. Every duration here is the
   `Test Started` → `Test Completed` stamp delta, a superset of engine `Duration` including
   dispatch and reply. The cross-check against known internal fixed waits agrees within 20-70 ms.
   If an exact engine duration is ever needed, it requires `-ReportExportPath` (the JSON/CSV
   report path at `AutomationControllerManager.cpp:670-677`), which these runs do not pass.
2. **The 2.5 s `MixerStateDump` guard's exact landing run is inferred, not bisected.** Measured:
   0.043 s in `w99` (14:59) and 2.5-2.8 s in every run from `w99e` (20:22) on. The current source's
   ten 0.25 s windows account for it exactly, but no per-revision bisect was performed.
3. **RHI was not re-run on 5.9.** `testrun_w91e_rhi.log` is the 2026-11-05 pre-5.9 tree; its
   20.9 s wall and 3.5 s of inter-test gaps are 5.8-era numbers and must not be paired with a
   5.9 null-rhi count.
4. **The w99 verdict flips are labelled by failure text, not by bisect.** The assertion messages
   are deterministic and the tree was being edited by parallel lanes between runs; no timing word
   appears in any of them. Attributing each flip to a specific edit is outside this lane.
5. **The UTC stamp can jump** under system-clock (NTP) correction. No jump exists in these runs
   (strictly increasing, serial), but the instrument is wall clock, not a monotonic timer.
