# RHI suite parity receipt — 2026-12-07, HEAD `b0cb55e` (dirty working tree, prebuilt)

Lane: read-only verification. No build, no editor GUI, no file under `Source/`, `Config/`,
`Content/`, `Audio/` touched. Every number below comes from the logs this run produced and was
re-counted from their own `Test Completed` lines with `[System.IO.File]::ReadAllLines` (never
`Measure-Object -Line`), exactly as `run_suite.ps1` does.

## 1. Exact command

Runner (via detached `pwsh`, stdout/stderr redirected, polled with a deadline):

```powershell
Start-Process pwsh -ArgumentList @(
  "-NoProfile","-File","E:\GNight\_staging\run_suite.ps1",
  "-Tag","rhi_w9","-Rhi","-TimeoutSeconds","1200"
) -RedirectStandardOutput "E:\GNight\_staging\w9_suite_final_rhi.log" `
  -RedirectStandardError  "E:\GNight\_staging\w9_suite_final_rhi.err.log" `
  -PassThru -WindowStyle Hidden
```

Wrapper PID 14188; polled every 10 s with a 240 s deadline (state printed each round:
`wrapper_alive`, `ue_procs`, stdout/engine-log byte sizes). Wrapper exited between t=50 s and
t=60 s; the runner's own `-TimeoutSeconds 1200` was never reached and no `OVERRIDE:` block was
printed, so the run was not killed.

The runner's own filter quote (its header, reproduced verbatim in
`w9_suite_final_rhi.log:3-4`):

```
    filter (AS THE ENGINE WILL SEE IT -- quoted, one argv element):
      -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```

Engine-received command line, from the VERDICT block (`w9_suite_final_rhi.log:40`):

```
-unattended -nopause -nosplash -log -NoLiveCoding -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -abslog=E:\GNight\_staging\testrun_rhi_w9_rhi.log
```

Engine-used filter (`w9_suite_final_rhi.log:41`): `'GrandpaNight+NightWithGrandpa'` — matches
`EXPECTED_FILTER`, no truncation, no separator mismatch. Note there is **no `-nullrhi`** on that
line (this is the RHI arm).

## 2. Arithmetic — RHI (from the runner's VERDICT block, `w9_suite_final_rhi.log:36-63`)

| Field | Value |
|---|---|
| file verdicted | `testrun_rhi_w9_rhi.log.copy` (8 661 lines, `2026.12.07-12.14.35:805 .. 2026.12.07-12.15.54:267`) |
| found | **294** |
| verdict | **294** (Success **291** + Fail **3**) |
| no verdict (`Result={None}`) | 0 |
| MISSING | **0** (`found=N completed=294 missing=0`) |
| render (substring count) | **10** |
| roster | 294 paths enumerated under the banner; no roster MISMATCH line |
| TEST COMPLETE marker | 1 (copy `:8659`) |
| Queue Empty | 0 |
| crash lines | 0 |
| STATE | **COMPLETE-FAILED** |
| EXITCODE | **1** |

Independent re-count from `testrun_rhi_w9_rhi.log.copy` (my own extraction, same file):
294 `Test Completed` lines, **294 unique `Path=` values**, 291 `Result={Success}` + 3
`Result={Fail}`, 0 `Result={None}`. The enumerated roster (lines between the `Found 294`
banner at `:3769` and the first `Test Started`) equals the completed-path set exactly:
**0 roster paths without a verdict, 0 verdicts outside the roster**.

Corroboration (the runner's own header says the marker is corroboration only, never decisive):
the engine printed `**** TEST COMPLETE. EXIT CODE: -1 ****` at `:8659` followed by
`FPlatformMisc::RequestExitWithStatus(1, 255, <NoCallSiteInfo>)` and
`LogCore: Engine exit requested`. The same `EXIT CODE: -1` / `255` pair is present in the
nullrhi baseline's own log (`:7646`), so it is the platform's normal Quit path here, not a
crash signature; the runner's exit code (1) is computed from arithmetic, not from this marker.

RHI was genuinely up: `testrun_rhi_w9_rhi.log.copy` contains **0** `NullRHI` matches, and
`LogD3D12RHI: Found D3D12 adapter 0: NVIDIA GeForce RTX 3070` at `:595`,
`Driver Version: 617.14` at `:598`, `Chosen D3D12 Adapter Id = 0` at `:605`. The widget render
tests also read back real pixels (`921600 opaque of 921600 px`, copy `:7993`, `:8241`).

## 3. Fail list — exact `Test Completed` lines (RHI copy)

```
testrun_rhi_w9_rhi.log.copy:6230
[2026.12.07-12.15.48:696][481]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}
```

```
testrun_rhi_w9_rhi.log.copy:7991
[2026.12.07-12.15.51:200][684]LogAutomationController: Error: Test Completed. Result={Fail} Name={RendersWithMeasuredContrast} Path={NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast}
```

```
testrun_rhi_w9_rhi.log.copy:8237
[2026.12.07-12.15.51:892][726]LogAutomationController: Error: Test Completed. Result={Fail} Name={RendersPixels} Path={NightWithGrandpa.Menu.Widget.RendersPixels}
```

The two render reds quote their own assertion text (surrounding context, same copy):

- `:8005` `Error: Expected 'the only significant element below the 3:1 non-text floor is the light pool: 3 sub-floor cluster(s), largest 55068 px (pool floor 50000 px), peak 1.72:1, floor 3.00:1' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNLoadingScreenTests.cpp(2281)]`
- `:8007` `Error: Expected 'the rain is drawn across the empty upper frame, not only over the lockup (0 px above, 1462 total)' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNLoadingScreenTests.cpp(2422)]`
- `:8253` `Error: Expected 'the accent bar has real geometry (0.0,0.0 0.0x0.0), one Spacing().AccentWidth = 3 px wide' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetRenderTests.cpp(727)]`
- `:8255` `Error: Expected 'the accent bar's own pixel is redder than the slab beside it (bar R-B -3 at x=0 vs slab R-B -3 at x=4)' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetRenderTests.cpp(750)]`

## 4. nullrhi baseline — the population compared against

Source: `_staging/w9_suite_final.log` (pre-existing, not produced by this lane) and its log
`testrun_w9_final_nullrhi.log.copy`. I re-counted the copy myself: 287 `Test Completed` lines,
287 unique paths, 286 `Success` + 1 `Fail`, 0 `None`; roster enumeration equals the completed
set (0/0 mismatch).

| Field | RHI | nullrhi |
|---|---|---|
| found | 294 | 287 |
| Success | 291 | 286 |
| Fail | 3 | 1 |
| MISSING | 0 | 0 |
| render (substring) | 10 | 3 |
| STATE | COMPLETE-FAILED | COMPLETE-FAILED |
| EXITCODE | 1 | 1 |

Shared red in both populations, byte-identical assertion target:

```
testrun_w9_final_nullrhi.log.copy:5336
[2026.12.07-12.04.26:325][905]LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}
```

So `EscapeAndLoseGatesResolveAgainstRealLevels` is **red in RHI too**, not a nullrhi artifact.

## 5. Roster delta — measured, not assumed

Path-based (authoritative; `Path=` is unique in both logs). **RHI 294 unique paths, nullrhi
287; RHI-only = 7, nullrhi-only = 0.**

Present in RHI, absent in nullrhi (all 7 are widget render tests):

1. `NightWithGrandpa.Calibration.Widget.RendersThePatch` — Success
2. `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` — **Fail**
3. `NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState` — Success
4. `NightWithGrandpa.Menu.Widget.NightResultPageRenders` — Success
5. `NightWithGrandpa.Menu.Widget.PausePageRenders` — Success
6. `NightWithGrandpa.Menu.Widget.RendersPixels` — **Fail**
7. `NightWithGrandpa.Menu.Widget.SettingsRenders` — Success

Present in nullrhi, absent in RHI: **none (0)**.

> Re-confirmed later the same day against the DEFEND final tree: the nullrhi roster
> `_staging/testrun_w9_final2_nullrhi.log.copy` (287 paths) diffs against the same RHI
> roster as exactly these 7 RHI-only / 0 nullrhi-only, and the current source scan
> (§8) finds exactly 7 `NonNullRHI`-flagged declarations — the same seven. §5 stands.

The `LogAutomationCommandLine: Display:` roster enumeration inside each log's banner block
gives the same result: 7 roster paths RHI-only, 0 nullrhi-only, and both rosters equal their
own completed sets. So the population delta is exactly these 7 render tests; **there is no
non-render test present in only one population.**

Name-vs-path nuance: the short `Name={...}` is **not a unique key** — `LaysOutTheCanvas`
exists under both `NightWithGrandpa.Loading.Widget` (`:7952`) and `NightWithGrandpa.Menu.Widget`
(`:8085`), so RHI has 294 paths / 293 names (nullrhi 287 / 286, same duplicate). The
name-based delta is still 7 vs 0, and the duplicate cancels; `Path=` is the key of record.

The runner's `render` counter is a **substring match on completed lines, not a census of
render-output tests**: nullrhi's 3 are `RenderMaterialIsTheProjectsCloth`,
`RenderMeshIsPopulatedAndSkinned`, `RenderedHeightMatchesTheCapsule` (all Success, all also in
RHI); RHI's 10 = those 3 + the 7 widget render tests above. Hence 10 − 3 = 7, the same delta.

## 6. Log files (name, size, hash)

| File | Size | Notes |
|---|---|---|
| `E:\GNight\_staging\w9_suite_final_rhi.log` | 5 296 B | runner stdout + VERDICT for this RHI run |
| `E:\GNight\_staging\w9_suite_final_rhi.err.log` | 0 B | no stderr output |
| `E:\GNight\_staging\testrun_rhi_w9_rhi.log` | 1 271 902 B | engine `-abslog` |
| `E:\GNight\_staging\testrun_rhi_w9_rhi.log.copy` | 1 271 902 B | byte-identical to the raw log; sha256 `da75e8ff5e78f687ff7affaf90033a04a32c9b8d36ac5794675181fd159a0693` on both — the file the verdict was computed from |
| `E:\GNight\_staging\w9_suite_final.log` | 2 784 B | nullrhi VERDICT (pre-existing baseline) |
| `E:\GNight\_staging\testrun_w9_final_nullrhi.log` | 1 105 423 B | nullrhi engine `-abslog` |
| `E:\GNight\_staging\testrun_w9_final_nullrhi.log.copy` | 1 105 423 B | byte-identical to its raw log; sha256 `a352026ca289c01a2a55181b40e27d132c0884eae4fa59a89e63180875f39b07` on both |

Engine-internal timestamps: RHI `2026.12.07-12.14.35:805 .. 12.15.54:267` (~79 s);
nullrhi `12.03.42:181 .. 12.04.29:198` (~47 s). Banners: RHI `Found 294 ...` at copy `:3769`,
nullrhi `Found 287 ...` at copy `:2891`.

## 7. UNVERIFIED / not checked by this lane

- **Root cause of the two RHI-only render failures.** The assertion text is quoted verbatim
  above; whether they are product regressions, probe/layout drift (the accent bar's own
  geometry reports `0.0x0.0`), or something specific to the D3D12 path (driver 617.14) is
  **not determined here**. I did not open the cited test sources, the widget code, or the
  written PNGs (`Saved/shots/gn_loading_screen.png`, `Saved/shots/gn_menu_main.png`).
- **Repeatability.** Single RHI run. The arithmetic is complete (found = verdict = roster,
  MISSING 0), but no second RHI run was made.
- **"By-design" status of `EscapeAndLoseGatesResolveAgainstRealLevels`.** I measured it red in
  both populations; that it is red *on purpose* is the orchestrator's brief, not something I
  verified from source in this lane.
- **The meaning of the engine's `**** TEST COMPLETE. EXIT CODE: -1 ****` marker.** Observed
  identically in both logs; the runner treats it as corroboration only, and its exit code comes
  from arithmetic. I did not decode the platform's 255 → −1 mapping.
- **Coverage beyond the enumerated roster.** A green/red count is a statement about the tests
  the filter *found* (287 / 294 here), never about tests that may exist and were not selected.
- **Test durations / per-test timing.** Not extracted; only the whole-log span is reported.

## 8. Predicted next run (pre-w12) — roster and counts only

Written before w12's run lands. **No suite, build or editor was run for this section**; every
number below is a count of declarations or of roster lines already on disk.

### 8.1 Basis

| Input | Value |
|---|---|
| RHI roster | **294** paths, `_staging/testrun_rhi_w9_rhi.log.copy`, `Found 294 ...` at `:3769` |
| nullrhi roster | **287** paths, `_staging/testrun_w9_final2_nullrhi.log.copy` (the DEFEND final tree, 1 096 432 B; same arithmetic as `testrun_w9_final_nullrhi.log.copy`) |
| Roster diff | **7 RHI-only / 0 nullrhi-only** — identical to §5 |
| Current source | `Source/GrandpaNight/Tests/*.cpp`: **309** `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declarations, **309 unique paths**, 0 duplicate, 0 `_PRIVATE`, 0 `Disabled`, no `#if 0` |
| Removals | **0** — all 294 RHI and all 287 nullrhi roster paths are still declared in source |
| New since the w9 runs | **15**, all with **no `NonNullRHI`** and no `RequiresUser` → listed in both populations |
| `NonNullRHI` declarations now | exactly **7**, the §5 list; all 7 in the RHI roster, 0 in the nullrhi roster |

Population mechanism (verified in engine source, not assumed):
`EAutomationTestFlags::NonNullRHI = 0x00000100` (`AutomationTest.h:106`).
`FAutomationTestFramework::GetValidTestNames` (`AutomationTest.cpp:899`) removes the flag from
the supported feature mask when `nullrhi` is on the command line (`:943-946`),
so `bPassesFeatureRequirements` (`:966-967`) omits every `NonNullRHI` test from the roster —
they are never listed, hence never counted. `RequiresUser` is stripped likewise under
`FApp::IsUnattended()`; the suite runs `-unattended`, so a test carrying it would vanish for
a second reason. The new tests carry neither.

Custom flag constants resolved from source: `GNAudioTestPrivate::GAudioTestFlags`
(`GNAudioDirectorTests.cpp:146`) = `EditorContext | ClientContext | ProductFilter`;
`GNVoiceTriggerTestPrivate::GNVoiceTestFlags` (`GNVoiceTriggerTests.cpp:70`) =
`EditorContext | CommandletContext | ProductFilter`. Neither has feature flags. The four
`Hud.StaminaBar` tests use the literal `EditorContext | ProductFilter`. None of the 15 new
files contains `FWidgetRenderer`, `GUsingNullRHI`, `IsRunningNullRHI` or `GDynamicRHI`
(grep: 0 hits in `GNAudioDirectorTests.cpp`, `GNHudWidgetTests.cpp`, `GNVoiceTriggerTests.cpp`),
so no new test needs the RHI.

### 8.2 Predicted found counts

| Population | w9 base | + new (BOTH) | Predicted found |
|---|---|---|---|
| RHI | 294 | 15 | **309** |
| `-nullrhi` | 287 | 15 | **302** |

Cross-check: 309 − 302 = 7 = the unchanged `NonNullRHI` set. Predicted RHI-only population
stays exactly the 7 render tests in §5; predicted nullrhi-only stays 0.

### 8.3 The 15 new names (declared after the w9 build)

Audio — `GNAudioDirectorTests.cpp` (2):

1. `GrandpaNight.Audio.RelevelSkipsRetiringVoice`
2. `GrandpaNight.Audio.MusicTrimSkipsTheRetiringBed`

Hud.StaminaBar — `GNHudWidgetTests.cpp` (4):

3. `GrandpaNight.Hud.StaminaBar.VisibleOnlyDuringAChaseOrAHide`
4. `GrandpaNight.Hud.StaminaBar.ColourBandsFlipExactlyAtTheirEdges`
5. `GrandpaNight.Hud.StaminaBar.PulsesAtTwoHertzOnlyWhenLowAndHeld`
6. `GrandpaNight.Hud.StaminaBar.PaletteIsTheClockPairPlusOneDirtyRed`

Voice — `GNVoiceTriggerTests.cpp` (9):

7. `NightWithGrandpa.Voice.PlayMap.EveryLevelCueNamesARealLine`
8. `NightWithGrandpa.Voice.PlayMap.LevelCueRowsAreUniqueAndSorted`
9. `NightWithGrandpa.Voice.PlayMap.ShouldFireLevelCue`
10. `NightWithGrandpa.Voice.LevelCue.DriverFiresEachRowOnce`
11. `NightWithGrandpa.Voice.Flashlight.FirstUseFiresOnce`
12. `NightWithGrandpa.Voice.Sprint.RisingEdgeOnlyOnce`
13. `NightWithGrandpa.Voice.Carousel.ProximityPredicate`
14. `NightWithGrandpa.Voice.LevelCue.TowerHourZeroFallback`
15. `NightWithGrandpa.Voice.PlayMap.CutsceneOwnedLinesAreNotDoubleOwned`

### 8.4 Exact lines to check when the w12 logs land

1. Banner, RHI log: `Found 309 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
   Banner, nullrhi log: `Found 302 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
2. Runner VERDICT arithmetic (`run_suite.ps1` prints it): `found : 309`,
   `verdict : 309   (Success N + Fail M)`, `MISSING : 0` for RHI; `found : 302` likewise for
   nullrhi. `MISSING > 0` means the run did not finish — stop, do not report the count.
3. Each of the 15 paths above appears exactly once as
   `LogAutomationController: ... Test Completed. Result={...} Name={...} Path={...}` in
   **both** populations.
4. RHI roster: still contains all 7 `NonNullRHI` paths of §5. nullrhi roster: contains
   **none** of them. Any `NonNullRHI` path in the nullrhi roster, or any of the 15 missing
   from the RHI roster, refutes this prediction and points at a source change after this scan.
5. The by-design red `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
   still appears in both. Predicted **fail** status is out of scope here (§8.5).
6. To absorb the run: record its `found / Success / Fail / MISSING / STATE / EXITCODE`, then
   diff its `Path=` set against 309/302. Delta ≠ 0 means the tree changed after this scan.

### 8.5 UNVERIFIED for this prediction

- **That the current tree compiles and registers these 15.** No build was run (lane rule);
  the prediction assumes the 309 declarations link and register.
- **That the tree does not change before w12 runs.** `Source/GrandpaNight/Tests/` files carry
  mtimes up to 21:30 on 2026-12-07 and other lanes are active; this scan is a snapshot.
  Re-run the source-vs-roster diff if anything under `Tests/` is edited.
- **Pass/fail of any test, including the two render reds.** `GNLoadingScreenTests.cpp`
  (20:49) and `GNMenuWidgetRenderTests.cpp` (21:04) were edited after the w9 run, so their
  red state may have changed; the roster counts are unaffected either way.
- **Whether w12 adds tests of its own** before running. This predicts the tree as scanned,
  not the tree after w12's own edits.

