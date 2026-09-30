# BUILD_REPORT rewrite — verification pass of 2026-09-30

**Lane:** BUILD_REPORT (objective #1). **Files written:** `BUILD_REPORT.md`,
`Research/build_report_rewrite_2026-09-30.md`. Nothing else was touched.

**Nature of this pass.** Read-only. **No compiler ran, no editor was launched, no UBT
invocation was made, no test was run, `Config\` was not modified.** Every number below was read
off disk in this session, by the command named beside it. Where a number could not be read, it
is `UNVERIFIED` rather than inherited.

**Instrument notes (this box, and they change results).**
- `[System.IO.File]::ReadAllLines` is used for every line count. `Measure-Object -Line` skips
  blank lines and under-counts, and `Select-String -AllMatches` returns an empty `.Matches` on
  this box for strings that are genuinely present — both were avoided.
- A naive count of `IMPLEMENT_SIMPLE_AUTOMATION_TEST` in `Source\GrandpaNight\Tests\*.cpp`
  returns **100**. That is **wrong**: the test files document the macro in their own header
  comments, and 15 of the 100 hits are comment lines. The real declaration count is **85**.
  This is recorded because it is the same failure class as the retired log citations — a
  measurement that looks like evidence and is not.

---

## 1. The brief's premises, checked before acting — three of four are not true

The brief said the document "still carries refuted DLSS-inert claims and 5.8.2" and "says
700416, live 701440". I grepped the inherited file for each before changing anything.

| Brief's premise | What is actually in the file | Verdict |
|---|---|---|
| "carries refuted DLSS-inert claims" | The inert-dummy claim is **already retracted in six places** — lines 57, 289–290, 2040–2044, 3434, 3512–3515, 3935, 3943. The two remaining occurrences are inside `~~struck-through~~` text that is itself labelled `RETRACTED 27.09` (line 3478–3479, 3693–3694). | ❌ **PREMISE FALSE.** Nothing to fix; re-asserting it would be the error. |
| "and 5.8.2" | All five occurrences (54–55, 2016, 2046, 3026–3027) are *retractions about* 5.8.2. The file says 5.8.3 in its title and throughout. | ❌ **PREMISE FALSE.** |
| "says 700416, live 701440" | The file's **newest** DLL figure is **2 224 640 B** (§0.17.2). 700,416 and 701,440 were retired in §0.12.2 and carry explicit "do not cite, ever" marks. | ❌ **PREMISE FALSE, and the real staleness is worse than described** (below). |
| The document has drifted from disk | **TRUE.** | ✅ premise holds |

**The real staleness, which is larger than the brief states:** the newest 30.09 session is
**entirely absent**. Between 30.09 00:00 and 02:19 there were **24 build invocations** and
**6 full test runs**, and the document's newest receipt stops at 29.09 17:40. The live DLL,
the shipping `.exe`, the test count and the link object list had all moved.

---

## 2. Ground truth established this pass

### 2.1 Binaries on disk — `Get-ChildItem E:\GNight\Binaries\Win64\`

| File | Bytes | LastWriteTime |
|---|---|---|
| `GrandpaNight-Win64-Shipping.exe` | **180 350 976** | **2026-09-30 02:09:47** |
| `GrandpaNight-Win64-Shipping.pdb` | 268 414 976 | 2026-09-30 02:09:47 |
| `GrandpaNight-Win64-Shipping.exp` | 84 201 | 2026-09-30 02:09:32 |
| `GrandpaNight-Win64-Shipping.target` | 123 602 | 2026-09-30 02:09:48 |
| `GrandpaNight-Win64-Shipping.lib` | 145 682 | **2026-09-29 22:13:39** ⚠ |
| `UnrealEditor-GrandpaNight.dll` | **2 452 480** | **2026-09-30 02:14:46** |
| `UnrealEditor-GrandpaNight.pdb` | 85 446 656 | 2026-09-30 02:14:46 |
| `UnrealEditor.modules` | 102 | 2026-09-30 02:14:47 |

- ✅ **The brief's 180 350 976 B is confirmed exactly.**
- ⚠ **`GrandpaNight-Win64-Shipping.lib` is 4 h 56 min OLDER than the `.exe` it belongs to.** The
  30.09 shipping link emitted the `.exe` and the `.target` but not the import library. Recorded
  as an observation about artefact freshness, **not** as a defect claim — Shipping games do not
  consume an import lib at runtime.

### 2.2 Engine — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version`

```json
{ "MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 3,
  "Changelist": 58210709, "CompatibleChangelist": 55116800,
  "IsPromotedBuild": 1, "BranchName": "++UE5+Release-5.8" }
```

✅ **UE 5.8.3 / CL 58210709 confirmed** — the brief and the project are both right.

🚩 **Path correction worth propagating:** the engine is **not** inside the project. It lives at
`C:\Users\Ignat\UE5.8\UE_5.8\`. `E:\GNight\Engine\` **does not exist** — the first command of
this pass failed on it. `AGENTS.md` §1 cites `Engine/Build/Build.version` in a way that reads as
a project-relative path; it is not one. (Not corrected here: `AGENTS.md` is not this lane's file.)

### 2.3 Toolchain — read from the two newest build logs

Both `_staging\build_shipping9.log` and `_staging\build_setrender.log` carry the same
`===== Toolchain Information =====` block:

- `Using Visual Studio 2022 14.44.35228 toolchain (…\VC\Tools\MSVC\14.44.35207) and Windows 10.0.22621.0 SDK`
- `Intel(r) ISPC, 1.24.0 (build commit @ 20250404, LLVM 18.1.2)`
- `Using bundled DotNet SDK version: 10.0 win-x64`
- UBA host: `12 physical cores, 20 logical cores`, `Memory 31.74 GB physical`, `UBA Storage capacity 40 GB`

### 2.4 Optimisation flags — re-read from the `.rsp` files

| Flag | File:line | Value |
|---|---|---|
| Compile | `Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\GrandpaNight.Shared.rsp:21-24` | `/Ox` `/Ot` `/GF` `/GL` |
| Compile (also) | same `:3`, `:19` | `/Oi`, `/Ob2` |
| Link | `…\UnrealEditor-GrandpaNight.dll.rsp:14` | `/LTCG` |
| Link | same `:15-16` | `/OPT:NOREF` `/OPT:NOICF` |
| Import lib | `…\UnrealEditor-GrandpaNight.lib.rsp:5` | `/LTCG` |
| Permitted | `Source\GrandpaNightEditor.Target.cs:13` | `bAllowLTCG = true;` |
| Permitted | `Source\GrandpaNight.Target.cs:13` | `bAllowLTCG = true;` |
| Override | `Source\GrandpaNightEditor.Target.cs:14` | `bOverrideBuildEnvironment = true;` |
| Override | `Source\GrandpaNight.Target.cs:25` | `bOverrideBuildEnvironment = true;` |

⚠ **The two `Target.cs` files do not have matching line numbers** for
`bOverrideBuildEnvironment` — `:14` in the Editor target, `:25` in the Game target, because the
Game file carries a 12-line explanatory comment between them. Citing one number for both would
be a wrong-line citation, which is precisely the failure this project keeps retracting.

`GrandpaNight.Shared.rsp` LastWrite **27.09 13:18:32**; both link `.rsp` LastWrite **30.09
02:14:16**. ✅ The inherited §0.0.1 citations of `:21-24`, `dll.rsp:14`, `lib.rsp:5` and
`Target.cs:13` are **all still correct** — they survived the rotation. I re-read each rather
than inheriting it.

### 2.5 The LTO question — the honest answer, and why

**What is proven.**
- `bAllowLTCG = true` in both targets (`:13` each), so link-time code generation is *permitted*.
- Every one of the **6** project objects in the current link was compiled with `/GL`.
- Both link steps carry `/LTCG` (`dll.rsp:14`, `lib.rsp:5`).
- `Generating code` / `Finished generating code` appear **between** the link and
  `WriteMetadata` in both newest logs — that is the linker running LTCG codegen.
  (`build_shipping9.log`, `build_setrender.log`.)

**What is NOT proven, and is not claimed.**
- **No `LTCG` and no `/GL` string appears in ANY of the 24 build logs from 30.09.** Verified by
  scanning every one. The flag's presence is established from the `.rsp` files, not from the logs.
- **Whole-program LTO across the module and the engine is structurally unavailable here.** The
  link consumes **22 prebuilt engine/plugin import libraries** (`UnrealEditor-*.lib`: Core,
  CoreUObject, Engine, RenderCore, RHI, Slate, SlateCore, UMG, NavigationSystem, AIModule,
  GameplayTasks, Json, LevelSequence, MovieScene, MovieSceneTracks, AudioMixer, AudioExtensions,
  ImageCore, InputCore, EnhancedInput, Niagara, StreamlineDLSSGBlueprint) alongside the 6
  project objects. LTCG cannot optimise across an import library's opaque boundary.
- **Full LTO in UE is a runtime configuration concern** (plugin/console-variable state), not a
  compile flag. Nothing in this pass observed a runtime configuration.

**Therefore the sentence this report now carries is:** *"`/GL` + `/LTCG` confirmed on the
current link; full LTO not proven and not claimed."* The objective asks for full LTO. **It is
not demonstrated, and the new document says so in those words rather than implying otherwise.**

### 2.6 The build exit code — what the artefacts do and do not contain

- The 30.09 builds were **direct `dotnet … UnrealBuildTool.dll` invocations** (visible in each
  log's second line), **not** routed through `Build.bat`.
- `.buildfix\build-msvc.ps1` is 5 lines and ends `:5 exit $LASTEXITCODE`, so the *wrapper* would
  propagate a numeric code — but **none of the 24 logs from 30.09 record one.** Scanned for
  `exit code` / `LASTEXITCODE`: **zero hits across all 24.**
- 🚩 **The project's own rebuild script is the structural reason.** 
  `_staging\rebuild_and_launch.ps1:16` reads
  `$out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 8` — it
  keeps three text patterns and discards everything else, including the code that
  `build-msvc.ps1:5` returns. No exit code has ever been recorded here, and that is by
  construction rather than by oversight in any one log.
- `Result: Succeeded` **is** verified, in `build_setrender.log` and `build_shipping9.log`.

⇒ **The new document does not say "exit 0".** It says the outcome is green and that a numeric
exit code is absent from every artefact. The only exit-0 receipt on this machine belongs to a
different program: `_staging\testrun_pc.log:3770`.

### 2.7 The 30.09 session — 24 builds, 8 real compile errors, all closed

Read from the `Result:` line of every `build_*.log` dated 30.09. **7 failed, 17 succeeded, and
every failure is followed by a success.** The 8 distinct errors, all in project source, all
closed:

| # | Log | Error |
|---|---|---|
| 1 | `build_renderfix.log` | C2039 `'SetWidgetStyle': is not a member of 'UButton'` — `GNNitCalibrationWidget.inl:149` |
| 2 | `build_renderfix3.log` | C2065 `'Title': undeclared identifier` — `GNMenuWidget.cpp:615` |
| 3 | `build_menupresent.log` | C2039 `'AddToScreen': is not a member of 'UGNMenuWidget'` — `GrandpaNightGameMode.cpp:376` |
| 4 | `build_gate.log` | C2248 `'AGrandpaNightGameMode::ShouldPresentMainMenu': cannot access private member` — `GNMainMenuGateTests.cpp:51` |
| 5 | `build_pause.log` | C2065 `'bShouldPerformFullTickWhenPaused': undeclared identifier` — `GNCharacter.cpp:138` |
| 6 | `build_pause2.log` | C2248 `'APlayerController::bShouldPerformFullTickWhenPaused': cannot access protected member` — `GNCharacter.cpp:248` |
| 7 | `build_pctest.log` | C2039 `'TicksWhilePaused': is not a member of 'APlayerController'` — `GNMainMenuGateTests.cpp:228` |
| 8 | `build_pctest2.log` | C2665 `'TestEqual': no overloaded function could convert all the argument types` — `GNMainMenuGateTests.cpp:243` |

**This is directly material to the objective's "no compiler/ABI failures".** Errors 5 and 6 are
the *same* line of work hit twice — first as *undeclared*, then as *protected*. Verified closed
in source, not just in the logs:
- `Source\GrandpaNight\Character\GNCharacter.cpp:234-238` carries a comment stating the flag is
  deliberately **not** set there, because it is protected with no public setter.
- The write now lives in the derived class: `Source\GrandpaNight\GNMenuPlayerController.cpp:15`
  `bShouldPerformFullTickWhenPaused = true;`, with `:19` `bTicksWhilePaused = bShouldPerformFullTickWhenPaused;`.

**One warning survives, deliberately:** `build_setrender.log` carries
`warning C4996: 'FImageUtils::CompressImageArray': … use PNGCompressImageArray or
ThumbnailCompressImageArray` at `Tests\GNMenuWidgetRenderTests.cpp:144`. It is a deprecation
warning, not an error, and the engine states it will become a compile error in a future release.

### 2.8 Tests — 68/68 green, and the 17 that have never run

**The green run, measured in `_staging\testrun_pc.log` (524 808 B, 3 772 lines, opens
`Log file open, 09/30/26 02:04:36`):**

- **68** lines carry `Result={Success}`; **0** lines carry `Result={Fail`. Counted with
  `[System.IO.File]::ReadAllLines`, not `.Matches.Count`.
- `:2680` `Found 68 automation tests based on 'NightWithGrandpa'` — **the engine's own count**.
- `:3770` `**** TEST COMPLETE. EXIT CODE: 0 ****`
- `:33` / `:2645` invocation: `-ExecCmds="Automation RunTests NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi`
- All 68 names are unique, across **16 suites**. Largest: `GNNit.TransferFunctions` 10,
  `GNFearTools.Battery` 8, `Calibration.Widget` 7, `Menu.Widget` 6, `GNTerminal` 5.

**Progression across the session** (same counting method):

| Log | Time | Success | Fail |
|---|---|---|---|
| `testrun_full_65.log` | 00:27:50 | 63 | **2** |
| `testrun_nullrhi_final.log` | 00:34:24 | 65 | 0 |
| `testrun_gate.log` | 01:07:02 | 66 | 0 |
| `testrun_playloop.log` | 01:25:58 | 67 | 0 |
| **`testrun_pc.log`** | **02:05:23** | **68** | **0** |
| `testrun_settings_render.log` | 02:19:40 | **1** | 0 |

🚩 **`testrun_settings_render.log` is the newest log and is NOT a suite result** — 1 success in
3 096 lines. It must never be cited as "the tests pass". `testrun_full_65.log` also shows a
**2-failure run that was subsequently fixed**; the fix is evidenced by the 65/66/67/68 runs
after it, and the two failures are not itemised here.

**The finding the old document did not have — 17 of 85 tests have never executed.**

I extracted every real `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declaration (path string is on the
line *after* the macro; comment lines excluded):

- **85** declarations total, across 11 `.cpp` test files.
- **69** are rooted at `NightWithGrandpa.`
- **16** are rooted at **`GrandpaNight.`** — a *different* root.

`Automation RunTests NightWithGrandpa` filters on the leading path segment, so **those 16 are
silently skipped** and have never run under the project's documented test command:

| Suite | Count | Source file |
|---|---|---|
| `GrandpaNight.Audio.*` | 8 | `GNAudioDirectorTests.cpp` |
| `GrandpaNight.Voice.*` | 8 | `GNSubtitleTests.cpp` |

This matters beyond bookkeeping: those are **exactly** the two areas the project reports on —
the 61-clip audio director, and the 44 voice lines plus subtitles. Any claim that those are
*test-covered* is unsupported by the run that is on disk.

The 17th never-run test is different and benign: **`NightWithGrandpa.Menu.Widget.SettingsRenders`**
(`GNMenuWidgetRenderTests.cpp`, file mtime **30.09 02:14:04**) was declared **after** the
02:05:23 run and compiled in at 02:14:46. It has never been run at all.

⚠ **`-nullrhi` caveat:** the run used `-nullrhi`, so the two widget *pixel* tests
(`Menu.Widget.RendersPixels`, `Calibration.Widget.RendersThePatch`) executed without a real RHI.
They are in the 68, but they are not evidence about rendered output.

### 2.9 Content census — `Get-ChildItem -Recurse`

**306 `.uasset`**: `Art` 143 · `Audio` 78 · `Audio_Lossy` 61 · `GN_Character` 21 ·
`GrandpaNight` 3.
`Audio` breaks down as 49 SFX + 12 Music + 9 Reverb + 4 Attenuation + 4 MetaSound = **78**.
Also present: `Art\Foliage` (1), `Art\Home` 20, `Art\Tower` 18, `Art\Factory` 11.

**4 `.umap`, all rewritten 29.09 21:06:52** — `L_ParkNight` 216 250 B · `L_FactoryNight`
263 119 B · `L_TowerNight` 156 333 B · `L_HomeDawn` 145 245 B. Plus 3 cutscene assets
`CS_01_Gate` / `CS_02_Factory` / `CS_03_Dawn`.

### 2.10 Link object list — the 30.09 shape

The current `dll.rsp` links **6** project objects at lines **44-49** (was 5 in §0.17.5, 9 in §0.0.2):

```
SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.h.obj
Module.GrandpaNight.1.cpp.obj   Module.GrandpaNight.2.cpp.obj
Module.GrandpaNight.3.cpp.obj   Module.GrandpaNight.4.cpp.obj
GNMenuWidgetRenderTests.cpp.obj
```

`Module.GrandpaNight.4.cpp.obj` is new — a fourth unity blob, from the 30.09 source growth.

---

## 3. DLSS / Reflex — current truth, and what replaced the refuted claim

The brief asked me to find what the document says and what the truth is. **The document's
verdict was already correct and is preserved.** The truth, re-verified with **fresh line numbers
this session** in the current `Saved\Logs\NightWithGrandpa.log` (3 259 lines, opens
`Log file open, 09/29/26 23:48:34`):

| Fact | Line | Text |
|---|---|---|
| RHI / feature level | `:549`, `:550` | `Using Default RHI: D3D12` · `Using Highest Feature Level of D3D12: SM6` |
| Adapter | `:555` | `NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488, …)` |
| Streamline plugin | `:573` | `Loaded Streamline plugin version 8.8.0-SL2.14.1` |
| Streamline SDK | `:1525` | `Streamline v2.14.1.98614dad6 … host SDK v2.14.1` |
| **DLSS SR + RR live** | `:2931` | `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` |
| DLSS in editor module | `:2938` | `LogDLSSEditor: DLSS supported DLSS-SR=1, DLSS-RR=1` |
| **Reflex live** | `:2959` | `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` |
| Features loaded | `:1709-1710` | `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` |
| **DLSS-G declined** | `:1553` | `Disabling DLSS-G since it is not supported on current hardware` |
| Why | `:1554` | `Loaded plugin 'sl.dlss_g' … adapter mask 0x0` (vs `sl.reflex … adapter mask 0x1` at `:1560`) |
| Denial record | `:1644` | `Feature dlssg, denial value 0 for Cms ID 86aa7b4` |

**Preset letters, verified from plugin source rather than from the ini's own comment:**
`E:\GNight\Plugins\DLSS\Source\DLSS\Public\DLSSSettings.h:43` → `L=12`; `:61` → `F=6`. Against
`Config\DefaultEngine.ini:495` `r.NGX.DLSS.Preset=12` and `:500` `r.NGX.DLSSRR.Preset=6`, that
is **SR Preset L** and **RR Preset F**, as the brief stated. ✅ Both confirmed.

**Config state** (read-only; `DefaultEngine.ini`): `:485` `r.NGX.DLSS.Enable=1` · `:495`
Preset 12 · `:500` RR Preset 6 · `:502` `DenoiserMode=1` · `:503` `BuiltInDenoiserOverride=0` ·
`:536` `r.Streamline.DLSSG.Enable=1` · `:543` `FramesToGenerate=2` · `:547`
`DynamicResolutionMode=0` · `:556` `r.Streamline.UnregisterReflexPlugin=0` · **`:577-578`
`t.Streamline.Reflex.Enable=1` / `.Mode=1`** · `:585-586` `bEnableDLSSInEditorViewports=True`,
`bEnableDLSSInPlayInEditorViewports=True`.

**Plugins installed** (`E:\GNight\Plugins\`): `DLSS`, `Streamline`, `StreamlineCore`,
`StreamlineDLSSG`, `StreamlineReflex`, `StreamlineNGXCommon`, `StreamlineDeepDVC`, `NIS`,
`DLSSMoviePipelineSupport`.

**So the refuted claim, and what replaced it:**

> ⛔ **RETRACTED (twice, independently):** "the `r.NGX.*` / `r.Streamline.*` cvars are inert
> dummies."
> **Replaced by:** the Streamline plugin family is installed and mounted; DLSS SR and RR are
> reported supported at `:2931`; Reflex reports `lowLatencyAvailable=1` at `:2959`. The Reflex
> prefix is **`t.`**, not `r.` (`DefaultEngine.ini:577-578`). The string
> `deferred - dummy variable created` in a log means the cvar write is **deferred**, not dead.
> Frame Generation is **hardware-gated and declined on this machine** (`:1553`, adapter mask
> `0x0` at `:1554`) — which is a *hardware* verdict, not an inertness verdict, and the two must
> not be conflated.

⚠ **One caveat the new document carries:** this log's session opened **29.09 23:48:34**, which
**predates the 30.09 02:14 DLL**. So the DLSS/Reflex runtime evidence describes a *previous*
binary. It is the newest such evidence on disk, and it is not evidence about the current DLL.

`UNVERIFIED`: the precise reason DLSS-G is refused (hardware generation vs driver vs OS) is not
in the log. The RTX 3070 is Ada, and `adapter mask 0x0` is what the log actually says; the
"Ada-only" framing the brief carried is **not** something I could confirm from these artefacts.

---

## 4. What was written

`BUILD_REPORT.md` rewritten from 4 201 lines / 365 752 B to a receipt of ~250 lines.

**Method for the history.** The prior 365 KB text is **not deleted** — it is committed and
recoverable verbatim:

```
commit 82b6a004bf2b84dd78cd750d402b9b94b2ad432d   2026-09-29 18:01:51 +0500
blob    e8ef899028045a1692c0683c0216cdcd984f5b2a   361 555 B / 4 201 lines
git show 82b6a00:BUILD_REPORT.md
```

The new document carries the full prior text by reference and preserves every retraction as a
visible retraction, per the project's rule. The retired-figure chain is extended rather than
reset, so the history of the number survives.

### Corrected
| # | Was | Now |
|---|---|---|
| 1 | Live DLL **2 224 640 B** (§0.17.2) | **2 452 480 B**, 30.09 02:14:46 — measured. Old figure retired. |
| 2 | Tests **52/52** (§0.16, §0.17.6) | **68/68**, engine-confirmed, `EXIT CODE: 0` |
| 3 | No shipping `.exe` receipt anywhere | **180 350 976 B**, 30.09 02:09:47, `Result: Succeeded` |
| 4 | Link = **5** objects (§0.17.5) | **6** objects — `Module.GrandpaNight.4.cpp.obj` is new |
| 5 | Newest receipt 29.09 17:40 | **30.09 02:19**, covering 24 builds and 6 test runs |
| 6 | 278 `.uasset` (§0.0.3) | **306**, with the `Audio` 78 / `Attenuation` 4 / `Reverb` 9 / `MetaSound` 4 breakdown |
| 7 | Engine path read as project-relative | Absolute: `C:\Users\Ignat\UE5.8\UE_5.8` |
| 8 | "52 tests" as the suite size | **85 declared**, 68 run, **17 never run** — the new headline finding |
| 9 | — | Build **exit code** stated honestly: not recorded in any artefact |

### Retracted (kept visible, with the replacement)
- **Full LTO is not proven.** Retained verbatim from §0.0.2, which had already reached the right
  answer, and now hardened with the 22-import-library count and the zero-LTCG-lines-in-logs
  measurement.
- **"Build exit 0" is not claimed for any 30.09 build.** `Result: Succeeded` only.
- **The whole 30.09 session's 7 failed builds** are listed rather than omitted, so the green
  result is not presented as if it were the first attempt.
- **"Inert dummies"** — already retracted in the inherited file; kept retracted, with the
  re-verified log lines and the `t.` prefix restated.

### Preserved as still-accurate (re-read, not inherited)
`/Ox /Ot /GF /GL` at `Shared.rsp:21-24` · `/LTCG` at `dll.rsp:14` and `lib.rsp:5` ·
`bAllowLTCG = true` at both `Target.cs:13` · UE 5.8.3 CL 58210709 · MSVC 14.44.35207 /
SDK 10.0.22621.0 · the four `.ini` fix verdicts and the GC-cvar regression of §4.3 · the
Live Coding mutex procedure of §0.12.4 · the mesh-scale defect and navmesh-agent correction ·
the navmesh-disconnection retraction · the exposure measurement-artifact finding.

### Carried forward as `UNVERIFIED`
Full LTO · the numeric build exit code · the 17 never-run tests · the DLSS runtime evidence
predating the current DLL · why DLSS-G is refused · the 2 failures in `testrun_full_65.log`
(not itemised) · `GrandpaNight-Win64-Shipping.lib` older than its `.exe` · whether widget pixel
tests are meaningful under `-nullrhi` · no PIE session against the 30.09 binaries.

---

## 5. Recommended next actions, cheapest first

1. **Fix the test filter.** Change the run to `Automation RunTests GrandpaNight; Quit` (or run
   both roots) so the **16 audio + voice tests actually execute**. One command, and it converts
   two `UNVERIFIED` areas into evidence. Until then, do not describe the audio director or the
   44 voice lines as test-covered.
2. **Re-run the suite against the 30.09 02:14 DLL.** The 68/68 run predates it by 9 minutes, and
   `SettingsRenders` has never run. Expect 69.
3. **Capture the build exit code** by routing through `.buildfix\build-msvc.ps1` (which already
   ends `exit $LASTEXITCODE`) and teeing the numeric value into the log.
4. **One PIE session** on `L_ParkNight` with the current DLL — the cheapest gap in the register.
5. Do **not** spend a lane on full LTO. It is not available against 22 prebuilt import libraries.
