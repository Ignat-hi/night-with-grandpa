# Build and toolchain

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`tooling-contracts.md`](tooling-contracts.md) · [`known-false-claims.md`](known-false-claims.md)

## 1. Engine and project

- **UE 5.9 at HEAD** (measured 2026-12-07), `++UE5+Release-5.9`, CL **60738873** —
  `E:\fortnite\UE_5.9\Engine\Build\Build.version`. The project declares it:
  `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`; `Binaries/Win64/GrandpaNightEditor.target`
  now embeds `"MajorVersion": 5, "MinorVersion": 9, "Changelist": 60738873`.
- **Install:** `E:\fortnite\UE_5.9` (CL 60738873). ⛔ **`C:\Users\Ignat\UE5.8` exists but is an
  EMPTY directory** (measured 2026-12-07: `ls` shows only `.`/`..`; its
  `Engine/Build/Build.version` is absent) — **there is no 5.8 engine tree on this machine**, so
  no 5.8 source is readable at HEAD. The 5.8-era string — **UE 5.8.3**, `++UE5+Release-5.8`,
  CL **58210709** — is **historical (pre-`ce1fa9e`)**. The old note stands as history: the Epic
  Launcher upgraded it on **2026-09-20**, several docs lagged, and **"5.8.2" must not be written**
  ([`known-false-claims.md`](known-false-claims.md) §20).
- **Editor process:** `UnrealEditor.exe`. Editor MCP server: HTTP **`http://127.0.0.1:8000/mcp`**,
  started with flags `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`.
  The `AllToolsets` plugin must be enabled in the `.uproject`.
- **C++ classes:** `GNCharacter`, `GNThreat`, `GNGameUserSettings`, `GNVoiceSubsystem`,
  `GrandpaNightGameMode`, `GNGameTypes.h`, plus `GNShotDirector`, `GNAudioDirector`,
  `GNNitCalibration`, `GNUIStatics`, `GNSubtitleWidget`, `GNMenuWidget` / `GNMenuSystem` /
  `GNMenuPlayerController`, `GNNitCalibrationWidget` (`GNNitCalibrationWidget.inl`), and
  **30** test `.cpp` files under `Source/GrandpaNight/Tests/` (measured 2026-12-07; this bullet
  said 11 for most of the project's life).

### 1.2 The test denominator — 85 declared, 68 run (5.8-era record; closed 2026-09-30)

> ⛔ **SUPERSEDED AT HEAD — the 68/68 below is a 2026-09-era record, not the current suite.**
> Measured on UE 5.9, 2026-12-07, `-nullrhi`: **287 found / 286 Success / 1 Fail, MISSING 0**
> (`_staging/testrun_w9_final2_nullrhi.log.copy`, banner `:2844`, red `:5287` — the by-design
> chase test). The RHI population at the same wave measures **294 found / 291 Success / 3 Fail**
> (`_staging/testrun_rhi_w9_rhi.log.copy:3769`, reds `:6230`/`:7991`/`:8237`) and is **NOT green
> at this HEAD**: `Loading.Widget.RendersWithMeasuredContrast` (`GNLoadingScreenTests.cpp:2422`)
> and `Menu.Widget.RendersPixels` (`GNMenuWidgetRenderTests.cpp:727`) are real render regressions.
> **Never pair the two populations.** ⚠ **History, superseded by the final2 receipt:** the pre-HUD
> wave measured **270 / 268 / 2** with the cloth red (`_staging/testrun_w99w5_nullrhi.log:2862`,
> `:3876`), and the E1 re-run on the **uncommitted** cloth-repair asset measured **270 / 269 / 1**
> (`_staging/testrun_w99e1_nullrhi.log.copy:3864`).
>
> The 16 mis-rooted `GrandpaNight.*` tests were never renamed; the defect was closed on
> 2026-09-30 by the filter **`Automation RunTests GrandpaNight+NightWithGrandpa`**, which
> selects both roots. Use `_staging\run_suite.ps1` — it carries the quoting.

**Both targets build green.** The 5.8-era Shipping receipt was
`Binaries\Win64\GrandpaNight-Win64-Shipping.exe` — **180 350 976 B, 30.09 2:09:47** (historical).
At HEAD the Editor build is `_staging/w99_wave5_build3.log:60` `Result: Succeeded` (5.9), the
Shipping build is `_staging/w99_build_shipping_1.log:141` `Result: Succeeded`, and the exe on
disk is **190 835 712 B, mtime Dec 6 19:26** — ⚠ **that build predates `a4edfc3`, so a fresh
Shipping of HEAD is owed.**

**The automation suite has a denominator problem, and it is a prefix filter.**

| | Count | Where |
|---|---:|---|
| Tests declared in `Source/GrandpaNight/Tests/` (11 files) | **85** | re-counted from the `IMPLEMENT_*_AUTOMATION_TEST` macros, this session |
| Rooted `NightWithGrandpa.*` | **69** | — |
| Rooted **`GrandpaNight.*`** — a typo'd prefix | **16** | 8 in `GNAudioDirectorTests.cpp`, 8 in `GNSubtitleTests.cpp` |
| Found by `Automation RunTests NightWithGrandpa` | **68** | `_staging\testrun_pc.log:596` `Found 68 automation tests based on 'NightWithGrandpa'` |
| Completed / passed / failed | **68 / 68 / 0** | counted from that file's own `Test Completed` lines |

**So 17 of 85 do not run under the standard filter.** Of those 17, **16 are the mis-rooted ones
and have never executed at all** — they are the entire audio and voice verification surface. The
17th, `NightWithGrandpa.Menu.Widget.SettingsRenders`, is correctly rooted and *was* run — on
its own, in `testrun_settings_render.log:3086` `Result={Success} … SettingsRenders`.

> ⛔ **`RunTests` matches by prefix and a mismatched prefix is a silent skip.** A skipped test
> does not fail, does not warn, and does not appear in any count. **A green automation run is a
> statement about the tests that were found, never about the tests that exist.** Renaming the 16
> is a pure string edit in two files and needs no engine launch to author. Until it happens,
> "68/68 green" is a statement about 68 of 85.

### 1.1 ⚠ The editor MCP silent-reset fix (SOLVED 2026-09-26)

> **If MCP goes silent again, check this file first.**

The editor would start, bind port 8000, and never enter `FEngineLoop::Tick()` — so it never
served HTTP. Cause: `Saved/Autosaves/PackageRestoreData.json` contained `"RestoreEnabled": true`,
and UE tried to restore **54 autosaved packages on the game thread at startup** and never got
there. Fix: `"RestoreEnabled": false` (autosave files themselves were not deleted; original
backed up to `_staging/PackageRestoreData.json.orig`).

**Proven by A/B/A:** `true` → reset, `false` → `HTTP 200` + `Mcp-Session-Id`, `true` → reset.

Full analysis with six refuted hypotheses: `Research/MCP_EDITOR_8000_DIAGNOSIS.md`.
`rebuild_and_launch.ps1:24-32` re-arms this on every relaunch.

## 2. Build

### 2.1 Toolchain — MSVC is the only working path

MSVC 14.44.35207 (`cl` 19.44.35228), Windows SDK **10.0.26100.0** at HEAD (the 5.8-era receipt
said 10.0.22621.0), `/Ox /Ot /GL` compile +
`/LTCG` link, with `bAllowLTCG = true` in **both** `Target.cs` (`GrandpaNight.Target.cs:13`,
`GrandpaNightEditor.Target.cs:13`).

> ⛔ **RETRACTED 2026-10-03 — "full LTO" is REFUTED, not merely unproven.** The earlier wording
> here ("**UNPROVEN** — *no log line shows LTCG running*") is withdrawn and replaced, because the
> question has since been answered against the claim in both directions:
>
> 1. **The project module IS whole-program optimised.** `/GL` appears in **26 of the 98**
>   `.rsp` response files under `Intermediate\Build\Win64\x64\`, `/LTCG` in **3**, `/Ox` and `/Ot`
>   in **25** each.
> 2. ✅ **SETTLED 2026-12-07 — the link response file existed; the count is 1 254.** The
>   persisted Shipping link rsp is
>   `Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`
>   (150 427 B, sha256 `659f7709…`, 1 475 lines, Dec 6 19:20; tied to
>   `_staging\w99_build_shipping_1.log:133` `[82/83] Link` / `:141` `Result: Succeeded`).
>   It carries **1 254 unique `.obj`** — all present on disk (the orchestrator resolved all
>   1 254: 1 180 engine-relative + 74 project-absolute) — plus 129 `.lib` tokens (105 unique,
>   **zero engine import libraries**). **`/LTCG` appears once at `:15`**, no per-object marker.
>   Of the 1 254, **74 objects have a surviving compile rsp and all 74 carry `/GL`** (57
>   project-plugin + 14 project-module + 3 SharedPCH); the **1 180 engine-tree objects are
>   UNKNOWN, not proven non-LTCG**. ⛔ The 1 161 / 1 162 / 1 165 values are three
>   **2026-10-04 snapshots of this same file** (`BUILD_REPORT.md:1699-1714`, `:2681`), and the
>   **1 126 non-LTCG / 35 LTCG** split sums to the retired 1 161 — do not repair it by
>   arithmetic. What is established: **LTO does not cross the engine boundary** — engine code
>   arrives as those `.obj`, not as libraries, so it is outside the whole-program unit.
>   Receipt: `_staging/roadmap/lto_count_receipt.md`.
> 3. ⚠ **`/O2` appears in ZERO of the 98 response files.** The optimisation flags are `/Ox /Ot`.
>   **"Whole-program optimised" therefore does not mean `/O2` and must never be quoted as if it
>   did.**
>
> **Write it as: "the project module is whole-program optimised; LTO does not span the engine."**
> That is the measured claim. The bare phrase "full LTO" is not to travel into a summary as a
> fact.

> ⛔ **RETRACTED 2026-10-03 — "the Shipping link consumes 22 prebuilt engine import libraries" was
> attributed to the WRONG link.** The Shipping link consumes **123 libraries, of which ZERO are
> engine modules.** The **22** figure belongs to the **Editor** link (`UnrealEditor-*.lib`).
> Pointed at the wrong link, it read as proof that prebuilt third-party code blocks LTO — and that
> inference is exactly what item 2 above replaces with a measurement.

**Clang is a dead end — do not spend time on it.** Both installed versions (19.1.5 from VS2022,
23.1.1 standalone) fail at link time for the same reason: the engine is built with MSVC, and
the symbol `Windows::GetCurrentThreadId` does not exist in the C++ mangling. Analysis:
`BUILD_REPORT.md` §3.1.

### 2.1a Build settings — `BuildSettingsVersion.V8` (5.9's latest), landed 2026-12-07

Both targets carried `BuildSettingsVersion.V7` after the 5.9 migration. UBT's enum makes V8 the
5.9 default (`E:\fortnite\UE_5.9\Engine\Source\Programs\UnrealBuildTool\Configuration\Rules\TargetRules.cs:179-190`:
*"New defaults for 5.9: TargetRules.IncludeTestsFolder = false, ModuleRules.bForceIncludeTestsFolder = false"*,
`Latest = V8`), and the engine said so at build time:

```
[Upgrade] Using backward-compatible build settings. ... IncludeTestsFolder = false =>
Folders named "Tests" at the root of a module or target are no longer included for compilation ...
[Upgrade] Suppress this message by setting 'DefaultBuildSettings = BuildSettingsVersion.V8;'
in GrandpaNightEditor.Target.cs ...                       <- _staging/w9_build_1.log, 2026-12-07 16:18
```

Both `Source/*.Target.cs` files now set V8. Verified the way the engine measures it: the next
build re-parsed the modified target (`Invalidating makefile for GrandpaNightEditor
(GrandpaNightEditor.Target.cs modified)`) and printed **no `[Upgrade]` block at all**
(`_staging/w9_build_sab.log`), with its lint preflight reading **60** project translation units.

What V8 changes here, and nothing else: `IncludeTestsFolder` defaults false for non-Editor
targets (`TargetRules.cs:689`: `DefaultBuildSettings < V8 || bForceIncludeTestsFolder ||
Type == TargetType.Editor`), so the Game/Shipping binary stops compiling
`Source/GrandpaNight/Tests/`. The Editor target keeps them unconditionally and the automation
runner is `UnrealEditor-Cmd.exe` (`_staging/run_suite.ps1:482`), so the suite population is
unchanged. No `bForceIncludeTestsFolder` override exists or is wanted. The C++ standard is
untouched: V4 (5.3) already made Cpp20 the default, and no V6–V8 default line changes it.

### 2.2 The command

```powershell
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" `
    GrandpaNightEditor Win64 Development `
    -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

Or the wrapper `E:\GNight\.buildfix\build-msvc.ps1`, or
**`E:\GNight\_staging\rebuild_and_launch.ps1`**, which is the canonical path.

### 2.3 🔨 THE PROCESS TRAP — a live editor holds the Live Coding mutex

This is the most expensive habit in the project and it will be re-hit otherwise.

A running `UnrealEditor.exe` holds the Live Coding mutex, and **every** UBT invocation after it
fails **in under a second**:

```
Unable to build while Live Coding is active. Exit the editor and game, or press Ctrl+Alt+F11
if iterating on code in the editor or game

Result: Failed (OtherCompilationError)
Total execution time: 0.95 seconds
```
<sub>`_staging/build/ubt_full.log:7`, `:9`, `:10`</sub>

**Read that failure mode carefully, because it is actively misleading:**

- It fails in **under a second** (0.95 s measured) — a real compile never is.
- It reports **zero compile errors**. Nothing is wrong with the code.
- It reports `Result: Failed (**OtherCompilationError**)` — a bucket, not a diagnosis.
- The **exit code 6** quoted in an older session briefing is shell-level; **UBT's log does not
  carry exit codes**, so it could not be confirmed from disk. Treat the log text as the
  verified part.

**Why it happens.** A running `UnrealEditor.exe` holds the mutex. Any UBT invocation issued
while it is alive refuses at the top of the run, before the action graph is built.

**⚠ The trap is the *hand-rolled* build issued after the guarded script, not the script.**
`_staging/rebuild_and_launch.ps1` already does the right thing in the right order:

| Step | Line | What it does |
|---|---|---|
| 1 | `:9-10` | `Get-Process UnrealEditor \| Stop-Process -Force`, then `Start-Sleep -Seconds 6` |
| 2 | `:14` | **then** runs the build |
| 3 | `:18-22` | prints `DLL <n> bytes <date>` — free measurement |
| 4 | `:24-32` | pre-arms `PackageRestoreData.json` to `RestoreEnabled: false` (UTF-16LE, no BOM) |
| 5 | `:35-37`, `:39-51` | relaunches the editor with MCP flags, then polls for a real `HTTP 200` |

**The order, in full: kill → build → relaunch.** Do not use Live Coding for a change that
touches `Build.cs` or module dependencies — a dependency change cannot be hot-patched, and the
editor refuses the whole UBT run rather than doing the part it could.

**Read the result line, not the exit code alone.** `Result: Succeeded` + a plausible wall time
(single digits for a link, tens of seconds for a full compile) is a build. `Failed
(OtherCompilationError)` in under a second means step 1 was skipped.

### 2.4 Latest green build

> ⛔ **The receipt below is 5.8-era (late September) and is kept as history.** The current
> green build is UE 5.9: `_staging/w99_wave5_build3.log:60` `Result: Succeeded` on the wave-5
> tree (`a4edfc3`), and `_staging/w99_build_shipping_1.log:141` `Result: Succeeded` for
> Shipping (exe 190 835 712 B, Dec 6 19:26).

`_staging/build/ubt_direct.log:53` `Result: Succeeded`; `:54` `Total execution time: 11.17
seconds`. A **link-only** pass: `[1/2] Link [x64] UnrealEditor-GrandpaNight.dll`,
`[2/2] WriteMetadata GrandpaNightEditor.target` — the makefile was invalidated because
`GrandpaNight.Build.cs` had been modified (`ubt_direct.log:7`).

⚠ **This log alone does not prove the new code compiled.** The proof that all four new pairs
(`GNShotDirector`, `GNAudioDirector`, `GNNitCalibration`, `GNUIStatics`) compile *and link* is a
separate 42-second pass that reported `Generated code is up to date.` / `Target is up to date` /
0 actions (`C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:41-43`).

⚠ **`Log.txt` is overwritten by every UBT run.** The link pass's own log did not survive.
`ubt_direct.log` and `ubt_full.log` are stdout redirections and are all that is left.
**Always redirect UBT output to a file.**

### 2.5 Seven build defects — the traps

From `BUILD_REPORT.md` §0.12.3. The two *opposite* rules are the whole lesson:

- **`TObjectPtr` is a STRONG handle — test it as a pointer.** It has no `IsValid()`; `if (Comp)`
  is the test. (row c)
- **`TWeakObjectPtr::operator bool` is DELETED in 5.9 (unchanged from 5.8)** — `WeakObjectPtr.h:276`,
  `explicit operator bool() const = delete;` — so it needs **`.IsValid()`**. (row d)
- **A missing `Build.cs` entry is a LINK error, not a compile error.** (row g) Every `.cpp`
  compiles clean, IntelliSense is silent, header review is silent, and the only instrument that
  ever finds it is the linker reporting `LNK2001`. **This is the row to remember** — it escapes
  source review entirely.

### 2.6 DLL size — retired figures

⛔ **1 007 616 B, mtime 2026-09-27 14:33:13** was the 5.8-era figure and is now **retired**. The
current DLL at HEAD is **5 411 328 B, mtime 2026-12-07 09:57** — measured this session
(`Binaries/Win64/UnrealEditor-GrandpaNight.dll`), and it is a 5.9 build. Also retired, do not
cite the old sizes: `700 416` (26.09 13:41:18), `701 440` (no source at all), `459 264`
(25.09 21:25:39). Provenance: `BUILD_REPORT.md` §0.12.2.

⚠ **A note kept from the original pass:** its bytes were not re-measured then — no
filesystem-metadata tool was available. The figure above is a fresh measurement and supersedes
it. Close future sizes with
`Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select Length, LastWriteTime`
— or just read it from the next `rebuild_and_launch.ps1` run, which prints `DLL <n> bytes <date>`
itself (`:18-22`).

## 3. Crash inventory — TRIAGED 2026-12-08 (84 bundles / 58 processes / 7 defects); the 28.09/30.09 snapshot below is history

### 3.0 The current population — G-10 triage, 2026-12-08

**Source: `_staging/roadmap/ensure_triage_2026-12-08.md` (read-only lane; every bundle parsed from its
own `CrashContext.runtime-xml`).** The inherited "36 bundles (17 Ensure + 12 Crash + 5 Assert + 2
GPUCrash)" is **not what is on disk**, and the specific defects it named are gone.

| Measure | Value |
|---|---|
| Bundle files (`UECC-Windows-*/` dirs) | **84** |
| Distinct process GUIDs | **58** (a `_0000/_0001` suffix is a second crash in the same process) |
| `CrashType` | **81 Ensure · 2 Crash · 1 OutOfMemory · 0 Assert · 0 GPUCrash** |
| Engine | **5.8.4** on every bundle (`++UE5+Release-5.8-CL-58902052`) — pre-migration; every engine line number is a 5.8 pointer |
| Locations | 78 under `_ship\Beta1Dev`, 2 `_ship\Beta0Dev`, 3 `Saved\Crashes`, 1 `_staging\w45_crash_optix` |

**Seven distinct defects**, not 84:

| id | Defect | Bundles | Class |
|---|---|---|---|
| **D1** | Chaos Cloth non-finite sim data (`bSimDataIsFinite`) | 46 | already diagnosed (w98/w30); last bundle 2026-11-07, constraint authoring landed 2026-11-08, **packaged unverified** |
| **D2** | **Audio components outered to the World survive `CleanupWorld`** — 20 bundles, all `L_ParkNight` | 20 | **(c) PRODUCT — OPEN, no fix attempted.** `GNAudioDirector.cpp:2213` `NewObject<UAudioComponent>(World)` + `bAutoDestroy=false` (`:2216`); `FWorldDelegates::OnWorldCleanup` appears **0** times in the file; `DestroyVoice` is only called from `Deinitialize()`. Engine ensure is `World.cpp:6277` in 5.9 (`:6275` is the closing brace) |
| **D3** | Procedural-wave payload width ≠ declared format (`QueueAudio`) | 14 | **(c) PRODUCT — fixed-in-source (December change), unproven at runtime.** Pooled wave kept the wrong class across a slot; the guard is `GNAudioDirector.cpp:2130`/`:2163-2170`. The packaged Nov binary contains **0** `GNFloatProceduralWave`, so it predates the fix |
| **D4/D5** | Interchange ensure + access violation, one process, 12 s apart | 2 | **(b) INSTRUMENT** — unscoped `ResavePackages` commandlet; already documented in `Research\handover_2026-11-26.md:357-369`; attempt 3 (scoped) was green |
| **D6** | Cook OOM at 707/861 packages | 1 | (d) external / already diagnosed — commit/page-file exhaustion |
| **D7** | Shipping delay-load `OptiXDenoiseBase.dll` never staged | 1 | (a) diagnosed + fixed |

⛔ **The inherited 36 are gone from `Saved\Crashes` — that folder now holds 3 bundles, all dated
2026-12-06/07 (5.9-migration era).** A string sweep across all 84 contexts for the four signatures
the old inventory named (`RF_ClassDefaultObject`, `InvocationList`, `PipelineStateCache`,
`ScriptDelegates.h`) returns **0**. The honest register entry is **"pruned, not triaged"** — the
16-save ensures, the `ScriptDelegates.h:1551` ensure and the `PipelineStateCache.cpp:730` assert
cannot be triaged from disk because they are not on disk.

The **two `GPUCrash` bundles from 14.09 are also not on disk** (no `.nv-gpudmp` exists anywhere);
they survive only as decoded JSON under `_staging\aftermath\` and are analysed in
`Research\gpu_crash_decode_2026-10-01.md` (null bindless write at GPU VA 0, driver 616.92,
`Error_DMA_PageFault`, two identical signatures) — **already diagnosed, not re-triaged**.

### 3.1 The 28.09/30.09 snapshot, kept as history

`Saved/Crashes/` held **7 real bundles** when this section was written
(`glob Saved/Crashes/*/CrashContext.runtime-xml` → exactly 7). **By 30.09 the count was
re-measured at 15, each with a `.dmp`.** The honest formulation is **"stable AFTER the startup
crashes of 14.09"**, not "there were no crashes."

⚠ **The two counts are both correct for their dates and the heading now says so.** Do not
inherit either number — recount. `AGENTS.md` §4 currently says 15 and carries this warning.

| Time | `CrashType` | Message / artefact |
|---|---|---|
| 14.09 02:27 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` reading `0x0b8` |
| 14.09 02:38 | `Assert` | `Fatal error: PipelineStateCache.cpp] [Line: 730]` |
| 14.09 02:51 | **`GPUCrash`** | `D3D12.0.2026.09.14-02.51.07.nv-gpudmp`, `D3DDeviceRemovedReason -2005270522` |
| 14.09 03:02 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` reading `0x0` |
| 14.09 03:14 | **`GPUCrash`** | `D3D12.0.2026.09.14-03.14.52.nv-gpudmp`, `-2005270522` |
| 15.09 10:07 | `Ensure` | `InvocationList[ CurFunctionIndex ] != InDelegate` — `ScriptDelegates.h:1551` |
| **26.09 05:03** | **`Assert`** | the seventh, newest, and the only one after 15.09 |

> ⚠ **The seventh bundle changes the diagnosis, not just the count.** It has `RHI.DRED=true`,
> whereas **both** GPU dumps were taken **with Aftermath but without DRED**
> (`RHI.DREDHasBreadcrumbData=false`) — which is exactly why there are no command-list
> breadcrumbs and no allocation history, and why the cause is undetermined after 12 days. The
> old claim "DRED was never enabled" is **wrong**; what is true is that **the two dumps that
> would have settled it were taken before DRED was enabled**, and that the later session
> enabled it and did not crash.
> Both dumps read as **`DEVICE_HUNG`** (`-2005270522` = `0x887A0006` as unsigned 32-bit), not
> as a page fault.
>
> The 15.09 `Ensure` is closed by the `IsAlreadyBound` guard at `GNThreat.cpp:1495-1497` (worktree; the `:51-57` this line carried was the nav-projection comment), which
> **compiled 25.09 but has never been verified in PIE** (`BUILD_REPORT.md` §1.3).
> The 17-hour session in `rt_evidence.md` §45/§73 is real, and it began **after** the GPU
> crashes.

### 3.2 Decoding the two `.nv-gpudmp` — the highest-value unblocked step

The decoder was believed missing for eleven days. **It is installed:**

```powershell
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"
```

**Two commands, two minutes, no engine launch, no config change.** Until this runs, the
17-hour stability session rests on "stable after the startup crashes", not "no crashes".

## 4. The git recovery repo

**`E:\GNight` is a git repository.** Its `.gitignore` states its own purpose in its header:
recovery of authored work — C++, config, cooked content, docs, and the scripts that generated
the content. It is **not** an archive of every byte on the machine; everything excluded is
either regenerated by a command in the repo or downloadable from a source the docs already
record.

**"If you add a path, put the reason next to it. 'Excluded' is a claim that someone can
reconstruct it; without a reason it is just data loss."**

Notable exclusions and their stated reasons:
- `Saved/` — editor runtime state, with `!Saved/shots/` kept deliberately as visual evidence.
- `.tools/`, `.tts/` — ~26 GB of re-fetchable llama.cpp / Qwen / Ollama weights.
- `Plugins/**/Binaries/`, `*.dll`, `*.zip` — re-installable from the NVIDIA package recorded
  at `DefaultEngine.ini:372` (the zip + SHA256 record; the `:308-311` this line carried was `r.GPUCrashDebugging`/`vr.*`).
- `Audio/Rendered/*.wav`, `Audio/Raw/`, `Audio/QUARANTINE_NONSHIPPABLE/` — the `.md` reports
  that *measure* the masters stay tracked, so the evidence survives without ~740 MB of bulk.
  **The four `NO`-status commercial tracks must not be in the repo either — the repo is shared.**
- `Audio/Voice` WAVs **are** tracked (the TTS output is the source of truth, not an
  intermediate).

⚠ `Content/` is **not** independently restorable: `_staging/animfix/BP_WIRING_PLAN.md:475` records
that there is no `git checkout` for it and the backup is the only restore point.

## 5. Other tooling

- **Blender 5.2 + blend-ai MCP:** TCP server on `127.0.0.1:9876`. The `execute_blender_code`
  sandbox blocks `os`, `subprocess`, `open()` — scripts are bpy/bmesh/mathutils/math/json only.
  Scene files: `E:\GNight\Art\WIP\GN_Endo_v*.blend`. See
  [`ai-and-npc.md`](ai-and-npc.md) for the current scene.
- **VLM gate — status changed 2026-09-25.** `ask-eyes.ps1` / `llama-server` are **out of the
  role of mandatory image gate.** The orchestrator now looks at renders with **native vision via
  `read`**. The tool remains available and is described here, but it is no longer blocking.
  - llama.cpp b10950 CUDA 13.3 in `E:\GNight\.tools\llamacpp\`.
  - Launch: `llama-server -m "...Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf" --mmproj "...mmproj-BF16.gguf" -ngl 32 -c 8192 --host 127.0.0.1 --port 8081 --jinja --no-warmup`
  - Request: `E:\GNight\.tools\ask-eyes.ps1 -Image <png/jpg> -Prompt "..."` — it frames the
    image itself (≥1024 px long side, cap 1600), compresses to JPEG q88, POSTs to
    `:8081/v1/chat/completions`, prints the reply.
  - **⚠ Lesson worth keeping:** the first qwen3-vl look at `viewport_v5` showed garbage
    because it was an **unframed viewport** (small model in a corner, random angle), not
    because the scene was bad. **Before any render goes on trial: `view_selected` + MATERIAL
    shading.** This rule did not expire with the gate.
  - **VRAM policy:** 8 GB. With UE5 open, llama.cpp offloads the layer tail to RAM (32/36 on
    GPU) and works. Heavy inference → close UE5.
  - Ollama is kept as a fallback for text LLMs (`E:\GNight\.tools\ollama\`), but **vision via
    Ollama does not work in v0.34** — the Modelfile does not support mmproj. Vision = llama.cpp only.
- **MediaPipe venv:** `E:\GNight\.tools\mp-venv\Scripts\python.exe` (mediapipe 0.10.35;
  import `from mediapipe.tasks.python import vision`; `.task` model at
  `E:\GNight\.tools\face_landmarker.task`). Used for 478 landmarks of `antag.png` →
  `Art\WIP\antag_landmarks.txt`.
- **TTS — ⛔ the model label was wrong.** The 44 voice lines in `E:\GNight\.tts\` / `Audio\Voice`
  are **VoxCPM2, not XTTS-v2** (established by SHA256). Streamed WAV from disk in
  `GNVoiceSubsystem`. Do not regenerate without reason, and **do not cite the XTTS licence**
  — see `licensing-and-provenance.md`.
- **Proxy:** `http://127.0.0.1:4444` for all external downloads (`curl -x`). GitHub/HF/PyPI work
  through it.
- **HF token, if needed:** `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` (access to unsloth repos).

## 6. Quick commands

```powershell
# Blender (via MCP blend-ai) — is the TCP port alive?
(Test-NetConnection 127.0.0.1 -Port 9876).TcpTestSucceeded

# UE5 editor MCP (should be listening on :8000)
(Test-NetConnection 127.0.0.1 -Port 8000).TcpTestSucceeded

# AUDIT: cvar live? — a boot log CANNOT establish this in either direction.
#         The only correct method is SearchCVars <name> in the editor console.
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'Set CVar \[\[t\.Streamline|dummy variable created'

# AUDIT: the real NVIDIA plugin picture (evidence for rendering-and-dlss.md)
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'PluginBaseDir|DLSS supported|lowLatencyAvailable|NGX DLSS Feature'

# AUDIT: how many assets actually exist (669 .uasset + 4 .umap, measured 2026-12-07)
Get-ChildItem E:\GNight\Content -Recurse -Include *.uasset,*.umap -File | Measure-Object

# AUDIT: how many crash bundles (7 on 28.09, 15 on 30.09, 84 bundle files / 58 processes on 2026-12-08 - RECOUNT, do not inherit; see §3.0)
Get-ChildItem E:\GNight\Saved\Crashes -Directory | Measure-Object

# Decode the two .nv-gpudmp — TWO COMMANDS, TWO MINUTES, no engine launch (§3.1)
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"

# BUILD — kill the editor FIRST (Live Coding mutex: 0.95 s, zero compile errors)
& "E:\GNight\_staging\rebuild_and_launch.ps1"   # kill -> build -> relaunch, the canonical path
# manual equivalent: Stop-Process -Name UnrealEditor -Force; Start-Sleep 6; then Build.bat … -WaitMutex -2022

# llama-server eyes (if it died)
Start-Process -FilePath "E:\GNight\.tools\llamacpp\llama-server.exe" -ArgumentList "-m","E:\GNight\.tools\ollama\gguf\Qwen3-VL-8B-Instruct-UD-Q4_K_XL.gguf","--mmproj","E:\GNight\.tools\ollama\gguf\mmproj-BF16.gguf","-ngl","32","-c","8192","--host","127.0.0.1","--port","8081","--jinja","--no-warmup" -WindowStyle Hidden

# Download / state
Get-Content E:\GNight\.tools\ollama\dl-status.txt -ErrorAction SilentlyContinue
Get-Content E:\GNight\.tools\llamacpp\server.log -Tail 12 -ErrorAction SilentlyContinue
```
