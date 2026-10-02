# RT / DLSS / Reflex / HDR — evidence inventory for outcomes #2, #3, #8

**Lane:** read-only forensic inventory. No editor launched, no build, no file modified except this
one. **Every count below was produced by a command run in this session**; every `file:line` was
re-read in this session. Nothing is inherited from a brief.

**Date of the pass:** 2026-10-02 (the "today" of this document). **Live log read:**
`E:\GNight\Saved\Logs\NightWithGrandpa.log` — **3 355 lines**, `Log file open, 10/01/26 12:56:02`,
closes `[2026.10.01-07.56.26:409] Log file closed, 10/01/26 12:56:26`. **Session duration 24 s.**
This is the *current* instance of a rotating file — see §1 Trap 1.

---

## 0. Headline

| Outcome | Verdict |
|---|---|
| **#2** D3D12 SM6 + Agility + sustained RT | **SM6 and Agility: PROVEN, today, with quotes.** Sustained RT: **the headline "17-hour soak" is not reproducible — its log does not exist on disk.** The strongest surviving artefact is a **27-minute** RT-on session with a live DLSS feature. Frame-gen/hardware-recognition evidence is strong. **Sign-off blocked on one 2-minute command.** |
| **#3** Reflex, DLSS SR L(12) / RR F(6), FG | **Half-proven, and one half is refuted by runtime evidence.** RR F(6) + `DenoiseMode=DLSSRR`: **280/280 real DLSS features, PROVEN.** SR **`Preset L(12)`: REFUTED — every one of those 280 features reports `NGXDLSSPreset=Default(0)`, never 12.** Reflex: loads, hooks register, `lowLatencyAvailable=1` — **but there is no measurement of its effect anywhere, and no menu row.** FG: hardware-gated, proven. |
| **#8** HDR nits calibration | **The screen is REAL and complete in C++** — a 4-step SDR / 3-step HDR wizard with genuine GPU read-back (`MeasurePatchNits` → `RHIGetDisplaysInformation` → `SignalToNits`). **Not one line of it has ever run in a log.** No measurement, no banner, no `HDR calibration committed`, anywhere in 573 logs. **The blocker is the panel, not the code.** |

---

## 1. Traps this pass hit, and what they cost

**Trap 1 — a rotating log is not a citation.** `docs/topic/rendering-and-dlss.md` §2.1 quotes
`log:543`, `:650-654`, `:2813`, `:2814`, `:3643`. Re-read against **today's** 3 355-line live log:

| Doc's cited line | What is actually at that line **today** |
|---|---|
| `:543` "Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1" | `InternalLoadLibrary: 'RivermaxRendering'` |
| `:650` `r.NGX.DLSS.Enable:1` | `r.AntiAliasingMethod:4` |
| `:2813` "DLSS supported DLSS-SR=1 DLSS-RR=1" | `LogDLSS: QualityMode 0: bSupported = 1, ResolutionFraction = 0.5800` |
| `:3643` "Creating NGX DLSS Feature … Preset L(12)" | **past EOF** (file is 3 355 lines) |

The content still exists, shifted: DLSS-SR version at **`:546`**, the `r.NGX.*` block at
**`:653-656`**, "DLSS supported DLSS-SR=1 DLSS-RR=1" at **`:2821`**,
`FDLSSDenoiserWrapper(Active)` at **`:2822`**. **The doc's numbers are stale; its content is not.
Cite by string, never by line, in that section.**

**Trap 2 — `Saved\Logs\AutoSDKInfo.txt` is NOT the Agility SDK.** It reads
`Registering build platform: UnrealBuildTool.AndroidPlatformFactory` … `Found Windows 10 SDK version
10.0.22621.0`. It is **UnrealBuildTool's mobile-SDK autodetect**, written next to the log on every
launch (7 dated backups exist). **Do not cite it as Agility evidence.** A full-tree search for
`AgilitySDK` (0 hits), `D3D12SDKVersion` (0 hits), `DXIL` (0 hits) returns nothing — **the Agility
SDK *version* is never logged**, only the runtime's presence.

**Trap 3 — a whitespace variant makes a real string look absent.** The DLSS feature-creation line is
spelled `Creating   NGX DLSS Feature` (three spaces). Searching `*Creating NGX DLSS Feature*`
returns **0 hits across the whole tree** and reads exactly like "the feature is never created."
With the real spelling: **280 hits in 128 log files.** This is the same species as §2.5's ambientCG
glob. **A glob that matches nothing is indistinguishable from a missing feature.**

**Trap 4 — `-cmatch 'nits'` is case-insensitive.** A naive `*nits*` sweep reports **1 945** "nits"
hits. Every sampled one is `r.DefaultFeature.LightUnits` — the substring is inside `LightUnits`.
**There are zero real nits lines in any log.**

**Trap 5 — `GPUCrash` as a substring is the cvar, not a crash.** Every one of the ~160 "GPUCrash"
hits across the tree is the single line `LogConfig: Set CVar [[r.GPUCrashDebugging:1]]`.
`CrashType=GPUCrash` in a crash bundle is the real field.

### Positive controls (per the project's own rule)

A zero is only reported next to a working instrument.

| Instrument claim | Zero reported | Positive control on the same instrument |
|---|---|---|
| `RHIInterruptThread` in any log | **0 hits, 573 `.log` files** | `Ray tracing is enabled` → **214 hits**, same loop, same `-like` |
| `GN settings: HDR calibration committed` | **0** | `GN settings` → **18 hits** (real lines, listed in §4) |
| `no HDR-capable display` (the SDR banner) | **0** | same 18 |
| `Unapplied` | **0** | same 18 lines are precisely the "did not take" reports |

---

## 2. The evidence table

`valid today?` means: does the artefact still exist on disk, and does it still say what it is cited
for?

### #2 — D3D12 SM6 + Agility SDK + sustained RT

| Requirement | Artefact that exists | Valid today? | What it actually proves |
|---|---|---|---|
| SM6 is the active feature level | `Saved\Logs\NightWithGrandpa.log` **:549-566**, **:1187-1193**, **:1259-1260**, **:1316** | ✅ **YES — re-read this session** | SM6 chosen, D3D12 adapter 0 = RTX 3070, shader model 6.7 / binding tier 3, and **ray tracing enabled at runtime** (`:1316`) |
| Agility SDK is loaded | same log **`:564`** `DirectX Agility SDK runtime found.` — **214 of 573 logs** carry it | ✅ **YES** | The Agility **runtime DLL** was found and bound. **The version is never logged** — "Agility SDK 1.x.y" is `UNVERIFIED` |
| Sustained RT, no `RHIInterruptThread`, no GPU crash | **128 logs** have RT on **and** a real DLSS feature. Best: `Saved\Logs\runM_levels-backup-2026.10.01-08.40.34.log` — **1 634 s (27 min)**, 8 feature create/destroy pairs | ✅ exists, ⚠️ **too short for "sustained"** | A DLSS feature stayed alive for 27 min with RT on and no crash signature. **27 minutes is not a soak.** |
| The **"17-hour soak"** | `Research\rt_evidence.md:45`, `:73`, `:169`; `gpu_crash_rt_stability_audit.md:64`, `:518` | ❌ **THE LOG IS GONE** | `rt_evidence.md:45` claims *"05:25:20 → 22:19:29 … 17 hours of continuous editor uptime"*. **Searched every `.log` on the machine: exactly ONE file carries any `[2026.09.15-*]` stamp — `Saved\Crashes\UECC-Windows-2386062D42E183E225CB05864E63DBC5_0000\NightWithGrandpa.log`, 3 719 lines, opening `09/15/26 05:17:56` and ending `[2026.09.15-05.07.35]`.** That is a ~10-minute crash session, not a 17-hour soak. **The claim is now `UNVERIFIED` — it may well have been true on 15.09, but no artefact of it survives and it cannot be re-read.** |
| The two `DEVICE_HUNG` dumps decoded | 2 bundles with `.nv-gpudmp`; decoder `nv-aftermath-format.exe` present | ❌ **never run** | `D3DDeviceRemovedReason -2005270522` = `0x887A0006` = `DXGI_ERROR_DEVICE_HUNG`, re-derived from the XML this session. **Root cause still unknown.** |
| Frame Generation hardware gate | live log `:2536`, `:1593`, `:2539` | ✅ **YES** | `kFeatureDLSS_G -> (6, eErrorNoSupportedAdapterFound)`, absent from `SupportedFeatures`. Ampere, as documented |
| SER / LSS honest limits | live log **`:1248`** `NVIDIA Shader Execution Reordering NOT supported!`, **`:1250`** `LSS not supported on this device.` | ✅ **YES** | The honest Ampere limits, quoted from a live file |
| Path Tracing user-selectable | live log **`:651`** `Set CVar [[r.PathTracing:0]]` | ✅ off at boot | Config-only. Matches the established `ECVF_ReadOnly` finding |

### #3 — Reflex, DLSS SR L(12) / RR F(6), FG

| Requirement | Artefact that exists | Valid today? | What it actually proves |
|---|---|---|---|
| **DLSS RR preset F(6)** | **280 feature-creation lines, 128 files.** e.g. `_staging\build\logs\NightWithGrandpa_20260928_100039.log:3070` | ✅ **YES** | `NGXDLSSRRPreset=Preset F(6)` and `DenoiseMode=DLSSRR` in a **really-created** NGX feature, 280/280. Plus live log `:2807` `DlssRRAvailable = 1`, `:2822` `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser` — the denoiser is genuinely swapped, not merely enabled |
| **DLSS SR preset L(12)** | — | ❌ **REFUTED BY RUNTIME EVIDENCE** | **All 280 real features report `NGXDLSSPreset=Default(0)`. Zero report 12.** The doc's `log:3643` "Preset L(12)" is a **line that does not exist on disk** and a value that has never appeared in a created feature. `GNGameUserSettings.cpp:1033` writes `0` — and the created features agree with it. |
| DLSS SR actually running | live log `:2813-2821` `QualityMode` sweep; 280 features split **`MaxQuality(2)` ×166 / `DLAA(5)` ×114** | ✅ **YES** | SR is engaged, not just loaded. Quality-mode split is real |
| **Reflex loads and hooks** | live log `:416`, `:1445`, `:2838-2850`, `:2545` | ✅ **YES** | `sl.reflex` v2.14.1 loaded; `RegisterStreamlineReflexHooks Enter/Leave`; **`lowLatencyAvailable=1`**; `SLisFeatureSupported(kFeatureReflex) -> (0, eOk)` |
| **Reflex measurable / user-selectable** | — | ❌ **MISSING** | Live log `:1402`: **`Setting bUseSlSetTag to 0 default`**. All 14 Reflex hits are init-time. **No latency figure, no frame-time delta, no before/after anywhere in 573 logs.** No menu row (`GNMenuSystem.h` has no Reflex enum member). **"Reflex works" is a load receipt, not a result.** |
| FG / DLSS-G verification | live log `:2536` `(6, eErrorNoSupportedAdapterFound)`, `:2530`/`:1533` `snippet is using newer GPU arch 190 > 170` | ✅ **YES** | Hardware-gated, Ampere, two independent reasons. **This one is fully done.** |
| cvar precedence, proven at runtime | `Research\logs\boot_20260926-0354_PID9024_preMCPwedge.log:2529` | ✅ exists | `GN settings: 'r.NGX.DLSS.Preset' did not take - requested 11, effective 12` — the menu losing to `[SystemSettings]` **logged**, not inferred. Same file `:2531` GI method `requested 1, effective 3`; `:2536` `r.RayTracing.Shadows` `requested 0, effective 1` |
| Lumen software fallback | live log `:990` `r.Lumen.DiffuseIndirect.Allow:1`, `:1034` `r.Lumen.Reflections.Allow:1`, `:1026` HW-RT hit-lighting allowed | ⚠️ config only | These are `Set CVar` config echoes. **No log shows Lumen falling back** — no GPU without RT has ever run |
| RTX 3070 honest limits | live log `:555-559` (adapter, 8 017 MB VRAM, driver 617.14), `:1248`/`:1250` (SER/LSS) | ✅ **YES** | Quoted from a live file |

### #8 — HDR nits calibration

| Requirement | Artefact that exists | Valid today? | What it actually proves |
|---|---|---|---|
| Screen exists with real paper-white/peak measurement | `GNNitCalibration.h/.cpp` (1 336 lines), `GNNitCalibrationWidget.inl`, `GNMenuSystem.cpp:732 OpenNitsCalibration` | ✅ **source-verified this session** | **Not a stub.** `MeasurePatchNits` (`:1009`) does a real GPU read-back → `AverageLinearLuminance` → `SignalToNits`; the ceiling comes from `RHIGetDisplaysInformation` (`:735`). Steps: `SDR 1/4`…`4/4` and `HDR 1/3`…`3/3` (`GNNitCalibration.h:526-544`). **Implemented, not stubbed.** |
| SDR fallback banner | `GNGameUserSettings.cpp:2149-2165` | ✅ source-verified | *"the display never advertised `DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020`, and `r.AllowHDR` is `ECVF_ReadOnly`, so there is no code or config fix — the panel, the cable or the Windows HDR toggle is the fix."* Honest, and it names the actual blocker |
| The screen renders | `Research\evidence\gn_calib_screen.png` (56 091 B, 30.09) — **committed to git** | ⚠️ one render, 30.09 | Renders and is functional; `Saved\shots\gn_settings.png` (01.10) is **not committed**. `FWidgetRenderer` returns byte-identical captures either way, so a PNG cannot prove the scrollbar |
| **Any runtime measurement** | — | ❌ **NONE** | `GN settings: HDR calibration committed` → **0 hits in 573 logs**. Neither SDR banner string → **0**. **The screen has never been driven to a measurement in any recorded session.** |
| Display HDR capability in a log | — | ❌ **NONE** | Live log contains **zero** EDID / display-capability / `IsHDR` lines. It exits in 24 s and never opens a viewport |

---

## 3. The exact SM6 + Agility lines

From **`E:\GNight\Saved\Logs\NightWithGrandpa.log`** (3 355 lines, opens `10/01/26 12:56:02`).
Line numbers are 1-based and were produced by this session's read; the file exists now, but it
**rotates on every editor launch** — re-verify before quoting.

**Pre-RHI capability probe (engine's own text, before the RHI module loads):**

```
549: LogRHI: Using Default RHI: D3D12
550: LogRHI: Using Highest Feature Level of D3D12: SM6
554: LogRHI: Checking if RHI D3D12 with Feature Level SM6 is supported by your system.
555: LogD3D12RHI: Found D3D12 adapter 0: NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488, SubSysId: 88321043, Revision: 00a1
556: LogD3D12RHI:   Max supported Feature Level 12_2, shader model 6.7, binding tier 3, wave ops supported, atomic64 supported
558: LogD3D12RHI:   Driver Version: 617.14 (internal:32.0.16.1714, unified:617.14)
564: LogD3D12RHI: DirectX Agility SDK runtime found.
565: LogD3D12RHI: Chosen D3D12 Adapter Id = 0
566: LogRHI: RHI D3D12 with Feature Level SM6 is supported and will be used.
```

**RHI initialisation — the lines that make it runtime rather than intent:**

```
1188: [2026.10.01-07.56.04:024][  0]LogRHI: Using Highest Feature Level of D3D12: SM6
1193: [2026.10.01-07.56.04:094][  0]LogD3D12RHI: Display: Creating D3D12 RHI with Max Feature Level SM6
1194: [2026.10.01-07.56.04:100][  0]LogD3D12RHI: NVIDIA Architecture=368
1240: [2026.10.01-07.56.04:339][  0]LogD3D12RHI: Shader Model 6.6 atomic64 is supported
1242: [2026.10.01-07.56.04:339][  0]LogD3D12RHI: Bindless is enabled (Configuration=RayTracing). Initializing allocators with 32768 Resource and 2048 Sampler descriptors
1259: [2026.10.01-07.56.04:454][  0]LogCsvProfiler: Display: Metadata set : rhifeaturelevel="SM6"
1260: [2026.10.01-07.56.04:454][  0]LogCsvProfiler: Display: Metadata set : shaderplatform="PCD3D_SM6"
1316: [2026.10.01-07.56.04:639][  0]LogRendererCore: Ray tracing is enabled (dynamic). Reason: r.RayTracing=1 and r.RayTracing.EnableOnDemand=1.
```

**The strongest single line for #2 is `:1316`.** SM6 alone is a capability claim; `Creating D3D12 RHI
with Max Feature Level SM6` (`:1193`) plus `Bindless is enabled (Configuration=RayTracing)`
(`:1242`) plus `Ray tracing is enabled (dynamic)` (`:1316`) is SM6 **actually driving an RT
configuration**.

**Agility, honestly stated:** `:564` proves the runtime was found and bound. `Architecture=368` at
`:1194` is the adapter's ABI generation. **No line anywhere reports an Agility SDK version**
(0 hits for `AgilitySDK`, `D3D12SDKVersion`, `DXIL`). If a version string is needed for the sign-off,
it has to come from the DLL on disk, not from a log.

**Cross-check:** the Agility line is present in **214 of 573** logs on the tree — e.g.
`_staging\build\logs\NightWithGrandpa_20260928_100039.log:561`. It is one of the most stable
boot lines in the project, because it is emitted before anything can rotate.

---

## 4. The crash-decode commands

### 4.1 Read-only — confirms what is there, from disk

`Saved\Crashes\` holds **57 bundles**, not 15. `docs/topic/build-and-toolchain.md:183` says 7 on
28.09, 15 on 30.09; the directory has grown a lot since. **Both numbers are now historical — this
is 57, measured this session.** 57/57 have a `.dmp`. **Exactly 2 have a `.nv-gpudmp`:**

| Bundle | `.nv-gpudmp` | Size | `CrashType` | `D3DDeviceRemovedReason` |
|---|---|---|---|---|
| `UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000` | `D3D12.0.2026.09.14-02.51.07.nv-gpudmp` | 401 028 B | `GPUCrash` | `-2005270522` |
| `UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000` | `D3D12.0.2026.09.14-03.14.52.nv-gpudmp` | 451 748 B | `GPUCrash` | `-2005270522` |

Both `CrashContext.runtime-xml` files read, this session:
`ErrorMessage = GPU Crash dump Triggered`, `EngineMode = Editor`,
`BuildVersion = ++UE5+Release-5.8-CL-56702186`, `PCallStack` = five frames in
`UnrealEditor-D3D12RHI` then `UnrealEditor-Core`. **`RHI.DRED=false`** and
**`RHI.DREDHasPageFaultData=false`** in both — which is exactly why no breadcrumbs exist and why
the cause is still unknown. `-2005270522` + `2^32` = `0x887A0006` = `DXGI_ERROR_DEVICE_HUNG`.
`GPUBreadcrumbs` element is present but **empty**.

### 4.2 The decoder — confirmed present, exactly where the project doc says

```
C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe
```

Also present in the same directory and relevant: `nv-aftermath-control.exe`,
`nv-aftermath-monitor.exe`. **Note:** `nsys`, `NsightSystems`, `dumpgpu` and `nv-gpudmp` are **not**
on `PATH`; `nvidia-smi` is. That is fine — the Aftermath formatter is the right tool and it is
fully qualified.

### 4.3 The two commands (from `docs/topic/build-and-toolchain.md:222-226` and `:312-315`)

```powershell
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"
```

**Two commands, ~two minutes, no engine launch, no config change.** The paths were verified to
exist this session. Until this runs, "stable after the startup crashes" is the honest formulation
for #2 — the same formulation the project's own audit already reached
(`gpu_crash_rt_stability_audit.md:43`: *"Outcome-2-CONDITIONAL"*).

---

## 5. Sustained-RT assessment — the part that changed

The project's position is that RT stability is proven by a 17-hour soak. **That soak's log is gone.**

**What I measured.** For every `.log` on the tree, I parsed all bracketed timestamps and found the
longest window with no gap over 60 s. Results, best first, restricted to logs with RT enabled:

| Log | Total span | Longest continuous (≤60 s gaps) | Real DLSS features |
|---|---|---|---|
| `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 7 882 s | **666 s (11 min)** | 2 |
| `Saved\Logs\runM_levels-backup-2026.10.01-08.40.34.log` | 1 964 s | 585 s | **8** |
| `_staging\homecol_pie1.log` | 577 s | 577 s | 1 |
| `Saved\Logs\runH_pie_park.log` / `_staging\H_runH_allgn.log` | 976 s | 516 s | 1 |

**The trap that produces the 17-hour illusion.** `_staging\ground_swap.log` shows a **2 h 15 m
span** (8 136 s) — the longest wall-clock figure in the tree. Its minute histogram: **2 566 lines
in minute 13, then 28 lines across the whole of hour 14, 50 across hour 15.** It is a *long-idle
editor*, not a long render. Any "hours of stability" computed from first-to-last timestamp counts
that idle time. **This is the same measurement error as `rt_evidence.md` §45.**

**What is defensible today:**
- **A DLSS feature stayed alive for 1 634 s (27 min) with RT on**, in
  `Saved\Logs\runM_levels-backup-2026.10.01-08.40.34.log`, with zero crash signatures. A DLSS
  feature is created once per viewport/size change and lives for the whole session, so a long span
  between its create and destroy lines *is* evidence of sustained rendering.
- **Zero `RHIInterruptThread` in 573 logs**, against a positive control of 214
  `Ray tracing is enabled` hits on the same instrument.
- **Both GPU crashes are from 14.09, on driver 616.92. The installed driver is 617.14** (live log
  `:558`). The crashes predate the current driver by a week.

**What is not:** anything approaching an hour of continuous RT rendering under load on 617.14. The
project's own audit already prescribes the fix — **3 × 8 h sessions, warm DDC, DRED + Aftermath
armed** (`gpu_crash_rt_stability_audit.md:465`). It also already noted the two defects that make the
old baseline unusable: the soak ran on the replaced driver (`:556`), and its world was UE template
placeholder content at the origin — "a near-empty scene is **not** a sustained RT workload"
(`:478`, U9 at `:537`).

---

## 6. HDR calibration screen — implementation status

**Implemented in full. Unrun in every recorded session.** Both halves matter and they are different
facts.

### What the code actually does

| Piece | Location | Status |
|---|---|---|
| Pure maths namespace | `GNNitCalibration.h:109-500`, `.cpp:83-630` | ✅ `PQToNits` / `NitsToPQ` (exact inverses), `LuminanceToEV100`, `LuminanceFromEV100`, `NitsFromEVOffset`, `EVOffsetFromNits`, `SignalToNits`, `AverageLinearLuminance`, `ClampPaperWhiteNits`, `ClampPeakNits`, `ClampCalibration`, `ResolveDisplayPeakNits` |
| Real GPU read-back | `GNNitCalibration.cpp:1009 MeasurePatchNits` | ✅ reads the viewport region, averages linear luminance, decodes via the **actual swapchain format** (`EncodingFromViewportFormat`, `:578`), converts to nits, fires `OnMeasuredValue` |
| Display ceiling | `.cpp:724 QueryDisplayPeakNitsCeiling` → `RHIGetDisplaysInformation` | ✅ **max over all outputs**, deliberately: *"taking a single entry would be a guess … a borderless window on a secondary panel"* (`:737-743`). Falls back to 100 nits |
| SDR path | 4 steps: `SDR 1/4 Black Point` → `2/4 Paper White` → `3/4 Peak` → `4/4 Verify` | ✅ `ApplySDR` (`:1146-1287`) writes real values through `SetHDROutput` / `SetPaperWhiteNits` / `SetPeakNits` and re-reads them back (`:952 bLastWriteVerified`) |
| HDR path | 3 steps: `HDR 1/3 Paper White` → `2/3 Peak` → `3/3 Verify` | ✅ `ApplyHDR` (`:1199-1287`) |
| Manual override | `SubmitManualNits` (`.cpp:1122`) | ✅ and the UI says so — *"nits, typed by hand"* (`.inl:303`). **No silent substitution** |
| Commit | `GNGameUserSettings.cpp:2370 SetHDROutputCalibrationStep` | ✅ writes `r.HDR.PaperWhite`, `r.HDR.UI.Luminance`, `r.HDR.PaperWhite.Mode=1`, and logs `GN settings: HDR calibration committed - peak %d nits…` (`:2437`) |
| Policy bounds | `GNGameUserSettings.h:1596-1604` | ✅ peak **1 000–2 000** nits, paper white **100–400** nits, SDR diffuse white **100** — with the derivation recorded at `:1570-1596` |
| SDR fallback banner | `GNGameUserSettings.cpp:2149-2165` | ✅ and unusually honest: it names the panel/cable/Windows toggle as the fix and says `r.AllowHDR` is `ECVF_ReadOnly` |

### What has never happened

**Zero hits** for `GN settings: HDR calibration committed`, `no HDR-capable display`, or
`GN settings: HDR output was requested` — across all 573 logs. Positive control in §1.

So: **the screen is not a stub and the code is not wrong; it has simply never been driven.** The
blocker is hardware and it is documented, not hypothetical — `r.AllowHDR` is `ECVF_ReadOnly`, the
attached panel does not advertise `DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020`, and
`r.AllowHDR` cannot be set from code or config.

**Which means the SDR 4-step wizard is the only path that can ever be exercised on this machine**,
and it is the one with no recorded run. `gn_calib_screen.png` shows a 4-step wizard with `Apply`
correctly greyed out *"no measurement yet"* — i.e. **a screenshot of the screen before it worked.**

---

## 7. What is genuinely missing, ranked

| # | Missing artefact | Unblocks | Cost |
|---|---|---|---|
| **1** | **Run the two Aftermath decode commands (§4.3).** The only undiagnosed hardware fault left; the decoder is installed and both dumps are on disk | **#2** | **2 commands, ~2 min** |
| **2** | **A ≥8 h RT-on soak on driver 617.14, warm DDC, DRED+Aftermath armed, real park geometry, warm DDC, `-nullrhi` absent** — the project's own protocol at `gpu_crash_rt_stability_audit.md:463-480` | **#2** | 1 long editor session ×3 |
| **3** | **A Reflex before/after measurement** — `stat unit` or `-sl{no}settag` plus a latency figure with Reflex on and off. Currently `bUseSlSetTag` defaults to **0** (live log `:1402`), so nothing is even being tagged | **#3** | 2 short sessions |
| **4** | **A resolution-fraction capture proving SR at a real mode** (not `MaxQuality`/`DLAA`) — 166 features ran `MaxQuality(2)`, 114 `DLAA(5)`; **none is a downscaled SR mode**, so "DLSS SR" is proven as *active* but never as *upscaling* | **#3** | 1 session at 67 % screen percentage |
| **5** | **Drive the calibration screen to an actual measurement** — one run of the SDR 4-step wizard to a committed value, plus the PNG committed | **#8** | 1 short session |
| **6** | **An EDID/display-capability receipt** in a log, so "HDR is off because the panel" stops being an inference | **#8** | 1 line, any RHI-up session |

**Not worth re-collecting:** SM6, Agility presence, RTX 3070 adapter identity, SER/LSS limits, FG
hardware gating, RR preset F(6) + `DenoiseMode=DLSSRR`, DLSS SR engagement, cvar-precedence
refusals, the HDR code path, and the calibration screen's existence. All are proven above with
line numbers from files that exist right now.

**One honest downgrade to carry forward:** `docs/topic/rendering-and-dlss.md` §2.1's
`Preset L(12)` and its `:3643` citation are **not reproducible** — the string is absent from disk and
all 280 real features report `Default(0)`. Before #3 is signed, that line needs to be retracted in
place rather than left as a live claim.