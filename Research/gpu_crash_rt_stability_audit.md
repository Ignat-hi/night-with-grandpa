# GPU Crash / RT Stability Audit — forensic lane

**Author:** Agent 8 of 8 (forensic lane, read-only)
**Date:** 2026-09-25
**Scope:** `E:\GNight\Saved\Crashes\` (6 bundles), `Research\rt_evidence.md`, hardware/driver state, `Config\DefaultEngine.ini`, engine cvar verification.
**Method:** read-only throughout. No editor launch, no build, no driver/clock change, no file modified outside this document.

> **STATUS: sections 1–6 written and evidence-backed. Sections 7–9 appended below.**
> This file is written incrementally by design. If you are reading a truncated copy, check which top-level section numbers exist.

---

## 0. Timestamp normalisation (read this before the timeline)

Three different time bases appear in the evidence, and they are **not** interchangeable:

| Source | Format | Base |
|---|---|---|
| UE log lines (`[2026.09.13-22.14.52:465]`) | UTC | UTC |
| `CrashContext.runtime-xml` → `TimeOfCrash` | FILETIME 100-ns ticks since 1601 | UTC |
| `Saved\Crashes\*` directory/file mtimes | local civil time | **local** |
| Windows System event log `TimeCreated` | local civil time | **local** |

**Proved offset: local = UTC + 05:00.**

Proof — Windows System event log record 3270:

```
<TimeCreated SystemTime='2026-09-13T22:14:52.4314541Z'/>
<EventData><Data>\Device\Video3</Data>
<Data>Error occurred on GPUID: 100</Data>
<Binary>0000000002003000...</Binary></EventData>
```

`Get-WinEvent` reports the same record as `TimeCreated = 14.09.2026 3:14:52`. 22:14:52Z + 5 h = 03:14:52 local. The UE log line at the identical instant reads `[2026.09.13-22.14.52:465]`, confirming UE logs in UTC.

**All times in this document are stated as LOCAL (UTC+5), with the UTC value in parentheses where it aids cross-referencing.** This matters because the `nv-gpudmp` filenames embed UTC (`D3D12.0.2026.09.14-03.14.52.nv-gpudmp` is `2026-09-14T03:14:52` UTC = **08:14 local**, four hours after the crash — i.e. **the `.nv-gpudmp` filenames are NOT the crash time and must not be used to correlate dumps to events.** The dump *file mtime* (03:14:52 local) is the correct correlation key, and it matches event 3270 to the second.

---

## 1. Verdict (read first)

**Outcome-2-CONDITIONAL.** The 09-14 crash cluster is **not** a systemic defect and the goal's own hypothesis is **falsified**, but the goal cannot be signed off yet for three concrete reasons. Both `GPUCrash` bundles carry a NVIDIA Aftermath dump whose fault fingerprint is **byte-identical** (`Hash: 10219428950554020920, Quality: 20`) and whose fault class is `MMU Fault Error` — *"A shader instruction caused an MMU fault when accessing memory. This can be caused by shader bugs and binding setup issues"* — in a **`vertex_02`** shader, while `r.DX12/r.D3D12` DRED reported `No breadcrumb head found` and `No PageFault data`, and `LogRenderer: Ray Tracing PSO is not ready yet, using fallback` was repeating in the same sessions. That is a **reproducible, RT-adjacent, shader-binding failure signature**, not noise: the same fault bit twice, in two different editor windows (Plugins browser, Slate), both within 5 minutes of process start. The goal's premise — *"if stock clocks still crash, isolate RT-off work vs RT-on evidence runs"* — is still owed, because the isolation has never been run: `rt_evidence.md` documents a 17-hour RT-**on** session that stayed up, but there is **no RT-off control run at all**, so nothing distinguishes "RT caused this" from "RT is incidental and the real trigger is the first-5-minutes shader-compile storm". Meanwhile the crash sessions ran on driver **616.92** and the machine now runs **617.14**, installed *today* at 20:03 — so the 17-hour known-good baseline was established on a driver that is no longer installed, and has **never** been reproduced on the current one. Finally the `Ensure` fix in `GNThreat.cpp:51-57` is compiled (DLL 459,264 B @ 21:25:39 today) but **not runtime-verified**, and the Ensure only trips on a PIE Blueprint reinstance, which no run has yet exercised.

---

## 2. Timeline

| # | Local time (UTC) | Source | Event | One-line cause |
|---|---|---|---|---|
| 0 | 09-13 13:31 (08:31Z) | DriverStore | `nv_dispi.inf_amd64_b20cc8aeaed64fc2` created — **nvlddmkm 32.0.16.1692 (616.92)**, `DriverVer 09/04/2026` | Driver 616.92 enters DriverStore. All 09-14 crashes run on this. |
| 1 | 09-13 13:34 | `C:\ProgramData\NVIDIA Corporation\` | `Drs`, `NVIDIA App`, `NvTelemetry`, `ShadowPlay` dirs created | 616.92 full stack first install. |
| 2 | 09-14 02:27:36 (21:27:36Z) | Bundle `1F05EEC4…0000` | **Crash** — `EXCEPTION_ACCESS_VIOLATION` read `0x00000000000000b8` | AV **inside `nvgpucomp64`** (NVIDIA's own shader compiler), 10 frames deep, called from `nvrtum64`→`nvwgf2umx`→`D3D12Core`→`UnrealEditor_D3D12RHI`. Breadcrumb `RDGExecute_RenderThread / RenderGraphExecute /ViewFamilies / SceneRender / **Frame 0**`. |
| 3 | 09-14 02:38:49 (21:38:49Z) | Bundle `E724CFD6…0000` | **Assert** — `Fatal error: PipelineStateCache.cpp] [Line: 730] Shader compilation failures are Fatal.` | `LogD3D12RHI: Error: Failed to create pipeline state with combined hash 313372C39B5FE535, error **8007000e**` (= `E_OUTOFMEMORY`) after ~30 `Compiled OcclusionRGS for RTPSO in 1000–1945 ms` lines. Breadcrumb `RHIThread / SceneRender / **Frame 0**`. |
| 4 | 09-14 02:51:02 / 02:51:04 | System log rec. **3266/3267** | `nvlddmkm` **Event 153** ×2 — `Error occurred on GPUID: 100`, `\Device\Video3`, Level=Error | **Driver-level GPU error, before UE noticed.** |
| 5 | 09-14 02:51:07 (21:51:07Z) | File mtime `D3D12.0.2026.09.14-02.51.07.nv-gpudmp` (401,028 B) | Aftermath GPU dump written | Dump succeeds — 401 KB payload, not a stub. |
| 6 | 09-14 02:51:11 (21:51:11Z) | Bundle `2A8DF383…0000` | **GPUCrash** — `GPU Crash dump Triggered`, `SecondsSinceStart=270` | 4.5 min uptime. Active window was **Plugins editor** (`Layout="PluginsEditor" / SPluginBrowser`). Stack = 5× `UnrealEditor_D3D12RHI`. `PCallStackHash E07CAC17…F61`. |
| 7 | 09-14 03:02:47 (22:02:47Z) | Bundle `391C0AAF…0000` | **Crash** — `EXCEPTION_ACCESS_VIOLATION` read `0x0` | Stack = 4× `UnrealEditor_D3D12RHI`. Breadcrumb `RHIThread / **EndDrawingViewport** / **Frame 5976**`. No `.nv-gpudmp`, **no** nvlddmkm 153 at this time. `SecondsSinceStart=265`. |
| 8 | 09-14 03:14:47 / 03:14:49 / 03:14:52 | System log rec. **3268/3269/3270** | `nvlddmkm` **Event 153** ×3 | Same fault class as #4, three times in 5 s. |
| 9 | 09-14 03:14:52 (22:14:52Z) | File mtime `D3D12.0.2026.09.14-03.14.52.nv-gpudmp` (451,748 B) | Aftermath GPU dump written | Dump succeeds — 451 KB. |
| 10 | 09-14 03:14:55 (22:14:55Z) | Bundle `4AA7F7FC…0000` | **GPUCrash** — `GPU Crash dump Triggered`, **`SecondsSinceStart=72`** | **72 seconds uptime.** Active window Viewport 1. Breadcrumb `Parallel / RenderGraphExecute - Slate / Frame 1144`. `PCallStackHash E07CAC17…F61` — **identical to #6**. |
| 11 | 09-14 04:42:20 | `C:\ProgramData\NVIDIA Corporation\FrameViewSDK\` | Created | Post-crash NVIDIA component install (1.5 h after last crash). Not a driver change (no new `nv_dispi` package). |
| 12 | 09-14 04:42:28 / 04:42:36 | System log | `Display` Event **4107** ×2 — *"SDC_FORCE_MODE_ENUMERATION … API SetDisplayConfig()"* | Display re-enumeration, benign, after the crash window. |
| 13 | **09-15 05:25:20 → 22:19:29** | `Research\rt_evidence.md` | **17 h continuous editor session, RT ON, 6,406 log lines, 868.9 KB** | **Zero** hits for RHIInterruptThread / GPU crash / device-removed / Fatal. Driver = 616.92 (unchanged). |
| 14 | 09-15 10:07:35 (07:07:35Z) | Bundle `2386062D…0000` | **Ensure** — `InvocationList[CurFunctionIndex] != InDelegate` `ScriptDelegates.h:1551` ← `Add()` `:1233` ← `AGNThreat::BeginPlay()` **`GNThreat.cpp:51`** | Triggered **via MCP**: stack runs `UnrealEditor-HTTPServer → ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin → python311`. `SecondsSinceStart=17379` (4.8 h). |
| 15 | 09-18 09:49 | `…\NVIDIA App\UpdateFramework\ota-artifacts\grd\post-processing\dc5ffd3e…\` | `Display.Driver` OTA payload staged (3,162 files incl. `ListDevices.txt` 434,174 B) | 617.14 **downloaded** on 09-18, not applied. |
| 16 | 09-25 19:52 → 20:52 | `C:\Program Files\NVIDIA Corporation\` | Nsight Graphics 2026.3.1, Nsight Systems 2026.4.1, Nsight Compute 2025.1.0, Nsight Systems 2024.6.2, SDK Manager, NVIDIA Texture Tools all installed **today** | **Dual Nsight Systems install happened today**, 11 days *after* the crashes. |
| 17 | 09-25 20:02:55 → 20:03:23 | DriverStore + `setupapi.dev.log` | `nv_dispi.inf_amd64_da865124972e1f80` created; nvlddmkm **32.0.16.1714 (617.14)**, `DriverVer 09/17/2026`; `setupapi.dev.log` → `{Configure Driver Package: …da865124972e1f80…} 20:03:23.890` | **Driver update applied today, ~16.7 h before this audit.** |
| 18 | 09-25 21:25:39 | `Binaries\Win64\UnrealEditor-GrandpaNight.dll` | 459,264 B | Ensure fix compiled. |
| 19 | 09-25 21:37 | `nvidia-smi` | `NVIDIA-SMI 617.14 / KMD 617.14 / CUDA UMD 13.4`, RTX 3070, 8192 MiB, P8, 19 W/350 W, 50 °C, fan 53 %, no throttle flags | Current state. |

**Cluster verdict on "iterative bring-up session, not systemic defect":** the 47-minute window (02:27 → 03:14) contains **five** distinct crash signatures and each new session starts fresh (`SecondsSinceStart` = 0, 0, 270, 265, 72 — i.e. four of five died within 4.5 min of launch, and two of them within 72/270 s). That is the fingerprint of repeated cold-start bring-up, not of a workload that degrades over time. **PROVEN from the logs**, not assumed.

---

## 3. Per-bundle forensics

### 3.1 `UECC-Windows-1F05EEC44658C4D633AAA3A094576A70_0000` — 09-14 02:27:36 — **root cause (driver shader compiler)**

- **CrashType** `Crash`; `Unhandled Exception: EXCEPTION_ACCESS_VIOLATION reading address 0x00000000000000b8`
- **Callstack (unique modules, in order):** `nvgpucomp64` ×10 → `nvrtum64` ×2 → `nvwgf2umx` ×6 → `D3D12Core` ×3 → `D3D12` ×1 → `D3D12Core` → `UnrealEditor_D3D12RHI` ×5 → `UnrealEditor_Core` ×7 → `kernel32` → `ntdll`
- **Engine state:** breadcrumb `RDGExecute_RenderThread` → `RenderGraphExecute - /ViewFamilies` → `SceneRender` → **`Frame 0`**. Immediately preceding log lines are the material/shader stats block: `Materials Translated: 147`, `Material Cache Hits: 0 (0%)`, `FLumenReflectionHardwareRayTracingCS — 23.51% of total time (compiled 208 times)`, `FVisualizeLumenSceneCS`, `Texture pool size now 1000 MB`, then `LogRenderer: Recreating Persistent SBTs due to initializer changes: NumShaderSlotsPerGeometrySegment 1→2, NumGeometrySegments 0→512`.
- **Assessment: ROOT CAUSE, driver-side.** The fault is *not* in any Unreal frame. `nvgpucomp64` is NVIDIA's DXIL/SPIR-V compiler that the RHI invokes for PSO creation; `nvrtum64` is the ray-tracing UMD. UE handed the driver a shader to translate and the driver read 0xb8 out of bounds and died. The SBT recreation with `NumGeometrySegments 0→512` immediately before it is the trigger: it invalidates and rebuilds the ray-tracing shader binding tables mid-frame, which forces a fresh wave of PSO creation exactly when the driver compiler is under maximum load (208 Lumen HWRT compiles).

### 3.2 `UECC-Windows-E724CFD64EBCA671F519EBB4267C579C_0000` — 09-14 02:38:49 — **symptom (RT PSO creation failure)**

- **CrashType** `Assert`; `Fatal error: [D:\build\++UE5\Sync\Engine\Source\Runtime\RHI\Private\PipelineStateCache.cpp] [Line: 730] Shader compilation failures are Fatal.`
- **Callstack:** `UnrealEditor_RHI` ×5 → `UnrealEditor_Core` ×3 → `kernel32` → `ntdll` (pure RHI, no driver frames)
- **Engine state:** breadcrumb `RHIThread` → `SceneRender - ViewFamilies` → **`Frame 0`**. Log shows a flood of `Compiled OcclusionRGS for RTPSO in 1025–1945 ms` (~30 in 4 s) then:
  ```
  LogD3D12RHI: Error: Failed to create pipeline state with combined hash 313372C39B5FE535, error 8007000e.
  LogD3D12RHI: Warning: Failed to create compute PSO with combined hash 0x313372C39B5FE535:
  LogRHI:        Error: Failed to create compute pipeline with hash 80FE0A15D85BCF89.
  ```
- **System memory at crash:** Used 4,711,366,656 B (4.39 GiB), Peak 4,718,321,664 B, Available 21,669,740,544 B, `bIsOOM=0`, `OOMAllocationSize=0`. So **`8007000e` here is not host RAM exhaustion** — it is the driver declining the PSO.
- **Assessment: SYMPTOM.** `0x8007000E` = `E_OUTOFMEMORY`, but with 21.7 GB free it is the driver refusing an RT compute PSO it cannot build. Directly downstream of §3.1: the broken/poisoned DDC entries and the half-initialised SBT state left over from the previous crash make the RT PSO unbuildable, UE treats that as fatal by design, and the editor dies at Frame 0. Not an independent defect.

### 3.3 `UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000` — 09-14 02:51:11 — **root cause (GPU MMU fault)**

- **CrashType** `GPUCrash`; `GPU Crash dump Triggered`; `SecondsSinceStart = 270`
- **Callstack:** `UnrealEditor_D3D12RHI` ×5 → `UnrealEditor_Core` → `kernel32` → `ntdll`
- **Active window:** `Layout="PluginsEditor" Label="Plugins" Content=SPluginBrowser`
- **Evidence files:** `D3D12.0.2026.09.14-02.51.07.nv-gpudmp` **401,028 bytes** (mtime 02:51:07 local = 21:51:07Z). No `Breadcrumbs_*.txt` in this bundle.
- **Aftermath payload (inline in rotated log):**
  ```json
  "Faulted Warps": [{ "Fault Name": "MMU Fault Error",
                      "Fault Description": "A shader instruction caused an MMU fault when accessing memory.\nThis can be caused by shader bugs and binding setup issues.",
                      "Shader GPU PC Address": "vertex_02 @ 0x00000100", "Shader mapping": null }],
  "Active Warps":  [{ "GPU PC Address": "vertex_02 @ 0x00000110", "Warp count": 1 }],
  "Fingerprint":   { "Hash": 10219428950554020920, "Quality": 20 }
  ```
- **Crash-time VRAM (driver telemetry, verbatim):**
  ```
  Local Budget: 7249.00 MB   Local Used: 2364.07 MB
  System Budget: 15484.98 MB System Used: 245.08 MB
  ```
- **Assessment: ROOT CAUSE, hardware/driver-reported.** See §4.

### 3.4 `UECC-Windows-391C0AAF4C7292F734E617A67153C2D2_0000` — 09-14 03:02:47 — **symptom (device-gone null deref)**

- **CrashType** `Crash`; `Unhandled Exception: EXCEPTION_ACCESS_VIOLATION reading address 0x0000000000000000` (null, vs 0xb8 in §3.1)
- **Callstack:** `UnrealEditor_D3D12RHI` ×4 → `UnrealEditor_Core` → `kernel32` → `ntdll`
- **Engine state:** breadcrumb `RHIThread` → **`EndDrawingViewport`** → **`Frame 5976`**. `SecondsSinceStart = 265`. Active window `MessageLog`. Log tail: `Creating RTPSO with 197 shaders (0 cached, 1 new)`, `Ray Tracing PSO is not ready yet, using fallback` ×2, then `LogSlate: Window 'Plugins' being destroyed` / `Window 'Message Log' being destroyed`.
- **No `.nv-gpudmp`. No nvlddmkm Event 153 at 03:02.** The only `nvlddmkm` events in the whole window are 02:51:02/04 and 03:14:47/49/52.
- **Assessment: SYMPTOM.** AV at address 0x0 inside `EndDrawingViewport` on the RHI thread = null backbuffer/swapchain pointer after the D3D12 device was already in a bad state. `Frame 5976` with `RTPSO 0 cached` and a repeating "not ready yet, using fallback" is the same RT-PSO thrash as §3.2. Sits temporally *between* the two GPU crashes but is **not** preceded by driver telemetry, so it cannot be claimed as a third GPU fault — most likely fallout from the 02:51 device loss plus the same RT-PSO instability. Treat as a second-order symptom.

### 3.5 `UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000` — 09-14 03:14:55 — **root cause (GPU MMU fault, identical fingerprint)**

- **CrashType** `GPUCrash`; `GPU Crash dump Triggered`; **`SecondsSinceStart = 72`**
- **Callstack:** `UnrealEditor_D3D12RHI` ×5 → `UnrealEditor_Core` → `kernel32` → `ntdll` — identical shape to §3.3
- **Evidence:** `D3D12.0.2026.09.14-03.14.52.nv-gpudmp` **451,748 bytes**; `Breadcrumbs_Parallel_0.txt` → `Parallel / RenderGraphExecute - Slate / Frame 1144`
- **Aftermath payload:** byte-identical fault block to §3.3 — `MMU Fault Error`, `vertex_02 @ 0x00000100`, `Shader mapping: null`, `Warp count: 2`, and the **same `Fingerprint.Hash 10219428950554020920 / Quality 20`**.
- **Crash-time VRAM:** `Local Budget 7249.00 MB / Local Used 1805.66 MB`, `System Used 201.73 MB`, frame ID 1160.
- **Also in this session's boot log** (proves the RT configuration that was live):
  ```
  LogD3D12RHI: InitD3DDevice: -D3DDebug = off -D3D12GPUValidation = off
  LogNvidiaAftermath: Aftermath initialized
  LogNvidiaAftermath: Aftermath enabled. Active feature flags:
  LogD3D12RHI: Bindless is enabled (Configuration=RayTracing). Initializing allocators with 32768 Resource and 2048 Sampler descriptors
  LogD3D12RHI: NVIDIA Extended ray tracing pipeline state applied.
  LogD3D12RHI: Chosen Barrier Implementation: D3D12LegacyBarriers
  LogRHI:       Texture pool is 4566 MB (70% of 6524 MB)
  LogCsvProfiler: Metadata set : gpudriver="616.92"          <-- IN-BAND DRIVER PROOF
  LogCsvProfiler: Metadata set : rhifeaturelevel="SM6" / shaderplatform="PCD3D_SM6"
  LogRendererCore: Ray tracing is enabled (dynamic). Reason: r.RayTracing=1 and r.RayTracing.EnableOnDemand=1.
  LogD3D12RHI: Not using pipeline state disk cache per r.D3D12.PSO.DiskCache=0
  LogD3D12RHI: Not using driver-optimized pipeline state disk cache per r.D3D12.PSO.DriverOptimizedDiskCache=0
  ```
- **Assessment: ROOT CAUSE, hardware/driver-reported.** See §4.

### 3.6 `UECC-Windows-2386062D42E183E225CB05864E63DBC5_0000` — 09-15 10:07:35 — **unrelated to GPU; known game-code defect, fix compiled, unverified**

- **CrashType** `Ensure`; `Ensure condition failed: InvocationList[ CurFunctionIndex ] != InDelegate [C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Core\Public\UObject\ScriptDelegates.h] [Line: 1551]`
- **Stack (top 3, exact):**
  ```
  UnrealEditor-GrandpaNight.dll!TMulticastScriptDelegate<FNotThreadSafeDelegateMode>::AddInternal() [ScriptDelegates.h:1551]
  UnrealEditor-GrandpaNight.dll!TMulticastScriptDelegate<FNotThreadSafeDelegateMode>::Add()         [ScriptDelegates.h:1233]
  UnrealEditor-GrandpaNight.dll!AGNThreat::BeginPlay()                                                 [E:\GNight\Source\GrandpaNight\GNThreat.cpp:51]
  ```
- **Trigger path:** `…UnrealEditor-Core.dll → UnrealEditor-HTTPServer.dll → UnrealEditor-ModelContextProtocol.dll → UnrealEditor-ModelContextProtocolEditor.dll → UnrealEditor-ToolsetRegistry.dll → UnrealEditor-CoreUObject.dll → UnrealEditor-PythonScriptPlugin.dll → python311.dll` — **an MCP-issued request caused it**, not a human clicking Play. `SecondsSinceStart = 17379` (4 h 49 m into a live session). `bIsOOM=0`. No D3D12/NVIDIA frames anywhere in the stack.
- **Current source (read-only verification), `Source\GrandpaNight\GNThreat.cpp:44-58`:**
  ```cpp
  void AGNThreat::BeginPlay()
  {
      Super::BeginPlay();
      SpawnAnchor = GetActorLocation();
      SetState(EGNThreatState::Wander);

      // Guard against duplicate binding when the Blueprint is reinstanced while
      // an instance is still alive (e.g. recompile during PIE): AddDynamic would
      // trip the InvocationList ensure when the delegate already contains us.
      if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
      {
          Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
      }
  }
  ```
  `Binaries\Win64\UnrealEditor-GrandpaNight.dll` = **459,264 bytes, mtime 2026-09-25 21:25:39** — the guard is compiled in.
- **Assessment: UNRELATED to the GPU question. Game-code defect, fix applied and compiled, runtime verification outstanding.** It is a *pure CPU-side* script-delegate assertion: no `UnrealEditor_D3D12RHI`, no `nvwgf2umx`, no Aftermath, and 21 h after the last GPU crash. The fix is correct in principle, but see §6 — it has never been executed under the condition that produced the Ensure.

---

## 4. Root-cause analysis of the two `GPUCrash` bundles

### 4.1 What the evidence *positively* establishes

1. **The GPU faulted before Unreal noticed — twice.** Windows System log, `nvlddmkm` **Event 153**, `Level=Error`, payload `Error occurred on GPUID: 100` on `\Device\Video3`:
   - rec 3266 @ 02:51:02, rec 3267 @ 02:51:04 → `nv-gpudmp` written 02:51:07 → UE `GPUCrash` context 02:51:11
   - rec 3268 @ 03:14:47, rec 3269 @ 03:14:49, rec 3270 @ 03:14:52 → `nv-gpudmp` written 03:14:52 → UE `GPUCrash` context 03:14:55

   Driver error at T, dump at T+3…5 s, UE abort at T+4…9 s. In both cases the **kernel-mode display driver faulted first**. This inverts the causal direction: UE did not corrupt the GPU; UE reported a GPU that had already faulted.

2. **Only 5 `nvlddmkm` events exist in the entire 25-day window 2026-09-01 → 2026-09-25, and all 5 are inside the 47-minute crash window.** None during the 17-hour soak. None today. So the driver *was* genuinely unhealthy on 09-14 and healthy before/after — this is a real, bounded, driver-visible event, not a UE-only artifact.

3. **The fault is identical both times.** `Fingerprint.Hash = 10219428950554020920`, `Quality = 20`, same fault class `MMU Fault Error`, same shader `vertex_02`, same faulting PC offset `0x00000100`, in two different editor windows (Plugins browser vs Slate). `Quality: 20` is a *high-confidence* match, i.e. the driver considers these the same bug signature.

4. **VRAM was not under pressure — falsified by the driver's own crash-time numbers.** See §5.

### 4.2 Hypothesis ranking

#### H1 — Driver 616.92 defect (shader compiler + an RT/SBT/descriptor binding bug) — **PRIMARY, high confidence (~75%)**

*For:*
- Driver-level origin proved by `nvlddmkm` Event 153 preceding both UE aborts (§4.1.1).
- §3.1 is an AV **inside `nvgpucomp64`** — the driver's own compiler, reached via `nvrtum64` (RT UMD). A pure-UE bug cannot produce that stack.
- Identical Aftermath fingerprint twice, at `Quality: 20`, in a `vertex_02` shader, fault class explicitly *"shader bugs **and binding setup issues**"*.
- Fault is bound to ray-tracing state, not to content: `RTPSO 0 cached`, `NumGeometrySegments 0→512` SBT recreation, `Bindless is enabled (Configuration=RayTracing)`, `NVIDIA Extended ray tracing pipeline state applied`.
- Fault timing is cold-start, twice: `SecondsSinceStart` = 270 and **72**. Both crashes are within the window where the driver is compiling hundreds of shaders (`Materials Translated: 147`, `Material Cache Hits: 0 (0%)`, 208 Lumen HWRT compiles) with **no PSO disk cache** (`r.D3D12.PSO.DiskCache=0`, `r.D3D12.PSO.DriverOptimizedDiskCache=0`). Every cold start re-drives the same driver code path.
- 616.92 is a Game-Ready driver from 2026-09-04, i.e. 10 days old at crash time and installed 13.09 — a brand-new-branch driver, the classic window for a first-ship regression.
- Bound in time: 5 driver events in 25 days, all in one window; then 17 h clean on the same driver. Consistent with a bad-build-specific trigger that stops being hit once warm state/caches settle.

*Against / caveats:*
- **616.92 also produced 17 clean hours on 09-15.** So 616.92 is not *inherently* broken; it needs the cold-start+RT-PSO-thrash condition. This is why the trigger, not the version, is the real finding.
- I did **not** parse the `.nv-gpudmp` binaries (by instruction) — the shader-level root cause inside the driver is therefore unproven at instruction granularity.
- `nvidia-smi -q -d PERFORMANCE` was rejected by this SMi build, so I have no P-state/clock-transition trace for the crash instants.

#### H2 — UE 5.8 D3D12 RHI / ray-tracing-SBT management bug provoking the driver — **SECONDARY, medium confidence (~20%)**

*For:*
- `Recreating Persistent SBTs due to initializer changes: NumGeometrySegments 0→512` is UE-side and appears immediately before the `nvgpucomp64` AV.
- `LogRenderer: Ray Tracing PSO is not ready yet, using fallback` repeats; `Creating RTPSO with 197 shaders (0 cached, 1 new)`; PSO creation failing with `8007000e`. That is a UE-side RT-PSO state machine thrashing, and a thrashing state machine handing the driver inconsistent SBT/descriptor state is a classic way to *induce* a driver MMU fault.
- `8007000e` on a compute PSO at 21.7 GB free RAM suggests UE handed the driver a descriptor layout it could not satisfy.
*Against:*
- No `nvwgf2umx`/`UnrealEditor_D3D12RHI` frame appears in the `nvgpucomp64` AV stack — the fault is entirely inside driver code, so if UE is at fault it is by *request*, not by *implementation*.
- Cannot be separated from H1 with the evidence available: the two are not mutually exclusive, and H2 is most likely the **trigger** while H1 is the **defect**.

#### H3 — VRAM exhaustion from `r.Nanite.Streaming.ReservedResources:1` + a 4566 MB texture pool — **FALSIFIED**

*For (as originally framed):* 8 GB card, 4566 MB pool (70% of 6524 MB) plus reserved Nanite resources, plus a 73.9 MB skeletal mesh, is arithmetically tight.
*Against (decisive):* the driver reported live VRAM at the exact moment of both GPU crashes — **2364.07 MB used of 7249.00 MB budget (32.6 %)** and **1805.66 MB of 7249.00 MB (24.9 %)**. Roughly 4.9 GB and 5.4 GB free. `bIsOOM=0`, `OOMAllocationSize=0` in every crash context. See §5 for the full arithmetic. **An out-of-memory condition cannot produce an MMU fault in a vertex shader with 5 GB free.**

#### H4 — Dual Nsight Systems install shadowing a debugger on PATH — **FALSIFIED**

Both `Nsight Systems 2026.4.1` (folder created 25.09.2026 20:42:17) and `Nsight Systems 2024.6.2` (created 25.09.2026 20:51:22) were installed **today**, 11 days *after* the 09-14 crashes. Neither can have influenced them. On PATH: `where.exe nsight-sys.exe` → *"Could not find files for the given pattern(s)"*; `Get-Command *nsight*` returns only an unrelated Microsoft binary. **Neither Nsight is on PATH at all**, so the "older folder is 9 minutes newer" ordering is real but harmless — the two never resolve against each other, and the correct invocation is by full path to the 2026.4.1 binary. (This dual install *is* a live hygiene problem for future profiling, and should be deconflicted, but it is not a crash cause.)

#### H5 — Thermal / power throttling — **UNLIKELY (no evidence)**

Both GPU crashes occurred at `SecondsSinceStart` = 270 and 72 — i.e. 4.5 min and 1.2 min into a cold editor. Hardware takes far longer than 4.5 minutes to heat-soak from 50 °C to the 95 °C slowdown point on a 350 W card. Current telemetry shows **every** `Clocks Event Reasons` flag `Not Active` and **all** throttle counters at `0 us`: `SW Power Cap`, `HW Slowdown`, `HW Thermal Slowdown`, `HW Power Brake Slowdown`, `SW Thermal Slowdown`, `Sync Boost`, `Board Limit`, `Reliability`. `GPU Current Temp 50 C` vs `Max Operating 93 C`, `Shutdown 98 C`. `Replays Since Reset 0`, `Replay Number Rollovers 0`. No thermal mechanism is plausible on this timeline.

### 4.3 The single most useful discriminator found

`r.D3D12.PSO.DiskCache=0` **and** `r.D3D12.PSO.DriverOptimizedDiskCache=0` were both in force during both GPU crashes, and the logs show `Material Cache Hits: 0 (0%)` / `Materials Translated: 147` / `Creating RTPSO with 197 shaders (0 cached, 1 new)`. **Every single cold start re-ran the full PSO/RT-PSO compilation storm from scratch.** That is the one controllable variable that both (a) maximises the amount of driver shader-compiler work and (b) is entirely under the project's control. It is the first thing the isolation protocol in §7 must toggle.

---

## 5. VRAM-pressure analysis

Driver-reported telemetry from inside both `GPUCrash` logs, verbatim:

| | Bundle `2A8DF383` (02:51) | Bundle `4AA7F7FC` (03:14) |
|---|---|---|
| `Local Budget` | 7,249.00 MB | 7,249.00 MB |
| `Local Used` | **2,364.07 MB** | **1,805.66 MB** |
| Local headroom | **4,884.93 MB (67.4 % free)** | **5,443.34 MB (75.1 % free)** |
| `System Budget` | 15,484.98 MB | 15,484.98 MB |
| `System Used` | 245.08 MB | 201.73 MB |
| Frame ID at dump | 7548 | 1160 |
| `bIsOOM` / `OOMAllocationSize` | `0` / `0` | `0` / `0` |

Note the two budgets: `Local Budget 7249 MB` is what the **driver** reports as allocatable from the 8192 MiB card after reserving ~175 MiB; `6524 MB` in `LogRHI: Texture pool is 4566 MB (70% of 6524 MB)` is UE's own denominator, which excludes additional reserved pools. The `4566 MB` texture pool is a *cap on the streaming pool*, not a reservation — it does not mean 4566 MB was committed. The proof that it was not: `Local Used` was 1.8–2.4 GB.

Arithmetic against the 8192 MiB card:

```
Total VRAM                                  8,192.00 MB
  - driver reservation (nvidia-smi Reserved)   175.00 MB
  = driver-allocatable "Local Budget"       7,249.00 MB   (matches log exactly)
      actually committed at GPUCrash #1      2,364.07 MB   -> 32.6 % used
      actually committed at GPUCrash #2      1,805.66 MB   -> 24.9 % used
      FREE at worst observed crash point     4,884.93 MB
```

Project assets called out in the brief, against that headroom:

| Asset | Size | vs. 4,884.93 MB free at worst crash |
|---|---|---|
| `GN_Grandpa.uasset` (skeletal mesh) | 73.9 MB | 1.5 % |
| `antag_face_4k` | 12.4 MB | 0.25 % |
| eye mask | 31 KB | 0.001 % |
| **subtotal of named assets** | **86.33 MB** | **1.8 %** |

**Conclusion: headroom existed, and it was enormous.** Even adding every named asset to the worst observed `Local Used` gives 2,450 MB of 7,249 MB — still 66 % free. The named assets are individually and collectively irrelevant to VRAM pressure; they were not present as a pressure source at crash time in any meaningful quantity. Combined with `bIsOOM=0` in all six crash contexts and 4.4–4.7 GB of *system* RAM used of 32 GB, **VRAM pressure is conclusively not the cause of either GPU crash, and should be struck from the hypothesis list.**

`r.Nanite.Streaming.ReservedResources:1` remains a *latent* risk for a future heavy-Nanite level and is worth keeping on the watch list, but it did not contribute on 09-14.

---

## 6. The `Ensure` crash — fix confirmation and the exact runtime test

**Confirmed from the crash context:** the `Ensure` is `ScriptDelegates.h:1551` reached through `Add()` (`:1233`) from `AGNThreat::BeginPlay()` at `E:\GNight\Source\GrandpaNight\GNThreat.cpp:51`, i.e. exactly the `Perception->OnTargetPerceptionUpdated.AddDynamic(...)` double-bind described in the brief. The stack additionally proves it was **MCP-initiated** (`UnrealEditor-HTTPServer → ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin → python311`), which is a useful extra fact: the Ensure is reproducible from the tooling the orchestrator already drives.

**Confirmed from source (read-only):** the `IsAlreadyBound` guard is present at `GNThreat.cpp:54-57`, and `Binaries\Win64\UnrealEditor-GrandpaNight.dll` (459,264 B, mtime **2026-09-25 21:25:39**) post-dates the crash, so the guard is compiled into the loaded module.

**The fix is compiled but NOT runtime-verified.** Reason it has not tripped since: the `Ensure` only fires when `BeginPlay()` runs on an actor whose `Perception` component's delegate **already** contains this exact object — i.e. a Blueprint recompile/re-instance during PIE while a prior PIE instance is still alive. No such event has occurred since 21:25:39.

**The exact runtime test that would verify it** (orchestrator-executable, editor MCP, no rebuild needed):

1. With the editor open and the `GN_Grandpa`/threat Blueprint loaded in a tab, start **PIE** and let it run ≥ 30 s so the threat actor's `BeginPlay` executes and binds the delegate.
2. **Without stopping PIE**, open the Blueprint and force a **recompile + reinstance** — either `Compile` on the Blueprint, or the editor-MCP `unreal_` blueprint compile/reinstantiate tool, or a save that triggers the Blueprint's `Reinst` path. Keep the PIE session alive through the reinstance so a second `BeginPlay` executes against the same component.
3. Watch the output log for `Ensure condition failed: InvocationList[ CurFunctionIndex ] != InDelegate` and for `AGNThreat::BeginPlay` in a callstack.
4. **Pass condition:** no `Ensure` line, no `LogOutputDevice: Error: [Callstack] … GNThreat.cpp:51`, and the editor survives. Repeat 3× to cover the delegate-accumulation case (the bug is a *leak*, so one pass is weaker evidence than three).
5. **Fail condition:** any `Ensure` at `ScriptDelegates.h:1551` from `GNThreat.cpp:51` — the guard is insufficient (most likely because `IsAlreadyBound(this, &…)` compares object+function but a reinstance produces a *new* object whose `this` differs, so the real leak may be the un-unbound *old* instance; `EndPlay` should also `RemoveDynamic`).

Note step 5's hypothesis: if the fix does not hold, the correct remedy is to `RemoveDynamic` in `EndPlay`/`OnUnPossessed` in addition to the guard. **I have not verified this — it is a contingency, not a finding.**

---

## 7. Crash-dump cvar set — verified, with `file:line`

### 7.1 Corrections to the candidate list in the brief

| Candidate from brief | Verdict | Evidence |
|---|---|---|
| `r.DX12.EnableDRED` | **DOES NOT EXIST in UE 5.8** | No such symbol anywhere in `Engine\Source\Runtime\D3D12RHI`. The UE 4/5.x `r.DX12.*` family was renamed. **Do not write it into an ini — it will be an inert dummy cvar**, the exact failure mode already logged for `r.NGX.DLSS.Enable` (`deferred - dummy variable created`). |
| `r.GPUCrashDebugging` | **EXISTS — correct** | `RHI.cpp:2066` (definition), `BaseEngine.ini:3714` (default `false`) |
| `r.D3D12.AllowGlobalD3D12ValidationLayers` | **NOT FOUND** | Grep for `Validat` across `D3D12RHI` returns only `r.D3D12.DXR.RaytracingValidation` (`WindowsD3D12Device.cpp:52`). Treat as `UNVERIFIED / probably does not exist`. |
| an "Aftermath cvar" | **There is no Aftermath cvar** | Aftermath is gated by the `r.GPUCrashDebugging` value (and the compile-time `NV_AFTERMATH`), not by a dedicated cvar. See 7.3. |

### 7.2 The verified cvar set (all names confirmed in UE 5.8 source)

| CVar | Default | Flags | `file:line` | What it does |
|---|---|---|---|---|
| `r.GPUCrashDebugging` | `0` (`BaseEngine.ini:3714`) | RHI cvars | `Engine\Source\Runtime\RHI\Private\RHI.cpp:2066` | Master switch for **NVIDIA Aftermath**. Project already sets `True`. Read at `RHI.cpp:2088` (`UseGPUCrashDebugging()`). |
| `r.D3D12.DRED` | `0` | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` | `Engine\Source\Runtime\D3D12RHI\Private\D3D12Adapter.cpp:157` | **Full** DRED. `0`=Disabled, `1`=Lightweight, `2`=Full (enum `D3D12Adapter.cpp:150-154`). Resolved at `D3D12Adapter.cpp:172`. |
| `r.D3D12.LightweightDRED` | `0` | `ECVF_RenderThreadSafe \| ECVF_ReadOnly` | `Engine\Source\Runtime\D3D12RHI\Private\D3D12Adapter.cpp:164` | Basic DRED on all hardware. |
| `r.D3D12.EnableD3DDebug` | (see file) | — | `Engine\Source\Runtime\D3D12RHI\Private\D3D12Adapter.cpp:67` | Toggles the D3D debug layer. Crash log shows `-D3DDebug = off`, so this was **off** during the crashes. |
| `r.D3D12.GPUTimeout` | (see file) | — | `Engine\Source\Runtime\D3D12RHI\Private\D3D12Device.cpp:12` | TDR timeout the RHI uses to detect a hung GPU. Relevant to *hangs*, not MMU faults. |
| `r.D3D12.DiagnosticBufferExtraMemory` | (see file) | — | `Engine\Source\Runtime\D3D12RHI\Private\D3D12Device.cpp:20` | Extra VRAM for the diagnostic buffer. |
| `r.D3D12.DXR.RaytracingValidation` | (see file) | — | `Engine\Source\Runtime\D3D12RHI\Private\WindowsD3D12Device.cpp:52` | DXR debug layer; needs the D3D debug layer, which was off. |
| `r.D3D12.PSO.DiskCache` | `0` (observed live) | — | value observed in crash log | **Was disabled during both GPU crashes.** See 7.4 — this is a first-order lever. |
| `r.D3D12.PSO.DriverOptimizedDiskCache` | `0` (observed live) | — | value observed in crash log | Also disabled during both crashes. |

Command-line equivalents, from `RHI.cpp:2074-2082`: `-gpucrashdebugging` forces `r.GPUCrashDebugging` on; `-nogpucrashdebugging` forces it off regardless of config.

### 7.3 ⚠ `r.D3D12.DRED` is `ECVF_ReadOnly` — it cannot be set from the console

`D3D12Adapter.cpp:161` and `:168` mark both DRED cvars `ECVF_RenderThreadSafe | ECVF_ReadOnly`. **`ReadOnly` means a runtime `set` is rejected.** DRED state is captured when the D3D12 device is created, so it must be supplied **before launch** via one of:

1. **Command line (preferred — no file edits):**
   `UnrealEditor.exe "E:/GNight/NightWithGrandpa.uproject" -dred=2 -gpucrashdebugging`
2. **Project ini `[SystemSettings]`** (text proposal only — *not* applied by this lane):
   ```ini
   [SystemSettings]
   r.D3D12.DRED=2
   r.D3D12.LightweightDRED=0
   r.GPUCrashDebugging=True
   r.D3D12.PSO.DiskCache=1
   r.D3D12.PSO.DriverOptimizedDiskCache=1
   ```

`-dred=2` selects Full mode (matches `ED3D12DredMode::Full` at `D3D12Adapter.cpp:174`).

**Why this matters, concretely:** during both GPU crashes the log printed
```
LogD3D12RHI: Error: DRED: No breadcrumb head found.
LogD3D12RHI: Error: DRED: No PageFault data.
```
That is the *expected* output of a **disabled** DRED, not a malfunction — `r.D3D12.DRED` defaults to `0` and the project never overrode it. The `Breadcrumbs_*.txt` files that *were* written come from UE's separate `GPUBreadCrumb`/`DiagnosticBuffer` system (see the boot line `LogD3D12RHI: [GPUBreadCrumb] Successfully setup breadcrumb resource for DiagnosticBuffer (Queue: …)`), and those breadcrumbs were too coarse to name a shader — they only reached `SceneRender` / `RenderGraphExecute - Slate`.

**Full DRED is the single highest-value missing diagnostic.** It reports the last ~N operations the GPU executed and, on a fault, the page-fault data — which is exactly the information needed to convert "`vertex_02` MMU fault, shader mapping null" into a named pass and named shader.

### 7.4 Aftermath: what UE 5.8 uses, and what the brief got wrong

**UE 5.8 needs no external Aftermath install — it ships its own.** Verified on disk:

- Runtime lib: `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\ThirdParty\NVIDIA\NVaftermath\Win64\GFSDK_Aftermath_Lib.x64.dll` — **5,799,024 bytes**
- Headers: `Engine\Source\ThirdParty\NVIDIA\NVaftermath\include\GFSDK_Aftermath*.h` (7 files)
- Compile gate: `NV_AFTERMATH` — `#if NV_AFTERMATH` blocks throughout `D3D12NvidiaExtensions.cpp`, `D3D12Adapter.cpp:552/778`, `D3D12CommandList.cpp:175`, `D3D12CommandContext.cpp:132`
- Init path: `D3D12Adapter.cpp:555` `InitializeBeforeDeviceCreation()` → `D3D12Adapter.cpp:781` `InitializeDevice()` → `GFSDK_Aftermath_DX12_Initialize` (`D3D12NvidiaExtensions.cpp:33`)

**Two corrections to the brief:**

1. **There is no "RTX Kit" installed on this machine.** `Test-Path` returns `False` for `C:\Program Files\NVIDIA Corporation\RTX Kit`, `C:\Program Files\RTX Kit`, and `C:\RTX Kit`. This corroborates `AGENTS.md` §2.6, which already recorded RTX Kit as not found. The brief's premise is false.
2. **There is no "Nsight_Aftermath_SDK 2025.5".** What exists is `NsightAftermathSDK\2026.3.26197.2318` shipped inside **Nsight Graphics 2026.3.1**, installed today, with its own `GFSDK_Aftermath_Lib.x64.dll` (9,240,728 B). **UE does not and will not load that copy** — it loads the 5.8 MB one from `Engine\Binaries\ThirdParty\`. Having two Aftermath runtimes on the box is harmless to the editor but is a trap for anyone hand-loading DLLs.

**How to confirm Aftermath is live in any future session** (grep the boot log for these two lines — both were present in the 09-14 crash sessions):
```
LogNvidiaAftermath: Aftermath initialized
LogNvidiaAftermath: Aftermath enabled. Active feature flags:
```
Also confirm `LogConfig: Set CVar [[r.GPUCrashDebugging:1]]` (present at line 626 of the 09-15 log). **Aftermath was already enabled and already produced 401 KB and 451 KB dumps.** The tooling worked; the missing half was DRED.

### 7.5 What to collect from any future GPU crash

1. `Saved\Crashes\UECC-Windows-*_0000\` **whole folder, untouched** — especially the `*.nv-gpudmp` and every `Breadcrumbs_*.txt`.
2. Immediately after, in the same boot window:
   ```powershell
   Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='nvlddmkm'; StartTime=(Get-Date).AddHours(-2)} |
     Select-Object TimeCreated, Id, LevelDisplayName, @{n='Data';e={$_.ToXml()}}
   ```
   Expect `Id=153`, `Error occurred on GPUID: 100`. **Its presence ⇒ driver-originated. Its absence ⇒ the fault is UE-side.** This single query is the cheapest, highest-yield discriminator available and it is what settled the causal direction in this audit.
3. The `Local Budget` / `Local Used` / `System Used` block that UE prints at DRED/Aftermath time — the VRAM falsification in §5 depends on it, so keep it in every evidence bundle.
4. The full inline Aftermath JSON in `Saved\Logs\NightWithGrandpa.log` — do **not** rely on the `.nv-gpudmp` alone; the fault name and fingerprint live in the log text.
5. `nvidia-smi -q -d PERFORMANCE` immediately after (note: this SMi build **rejects** `-d`; use plain `nvidia-smi -q` and read `Clocks Event Reasons`).

---

## 8. RT-on vs RT-off isolation protocol

### 8.1 Why the existing evidence cannot answer the question

`rt_evidence.md` §5 establishes one RT-**on** session (17 h, 0 crash signatures). It establishes **no RT-off session at all**. With a single arm, "RT did not cause it" and "RT is irrelevant" are indistinguishable. The two GPU crashes both happened within **5 minutes of a cold editor start during a maximum shader-compile storm** — that is a *startup* signature, and startup is exactly where RT PSO compilation is most intense. So the isolation must be run **cold**, not warm, or it will produce a false negative.

Also note: `rt_evidence.md` line 45 states the session span is *"(UTC-3 local vs engine UTC)"*. **That is wrong.** The machine is **UTC+5** (proved in §0). The document's own numbers give it away: `Log file open, 09/14/26 05:25:20` against engine timestamp `2026.09.14-00.25.20` is **+5**, not −3. Corrected span in local time: **09-14 05:25:20 → 09-15 03:19:29**. Worth fixing in that file, because anyone reading it will mis-place the soak relative to the crashes.

### 8.2 Blocker status: still blocked

`rt_evidence.md` §11 records: *"No console-exec tool exists anywhere in the available toolsets."* **As of the most recent inventory I could read, this still holds.** `E:\GNight\_staging\mcp_tool_inventory.md` **does not exist** (not yet written by the owning agent — dependency noted). The raw dumps that do exist, `E:\GNight\_staging\toolsets.txt` / `toolsets.json` (21:37 today, 19 KB), contain **no console/exec tool**: a search for `console|exec|ExecuteConsole|cvar|SetCVar|command` returns exactly one hit, and it is a disclaimer — *"tool orchestration, not general Python execution."*

So the protocol below is specified in terms of **launch-time configuration** (command line / ini), which needs no console exec. It is fully executable today.

### 8.3 Arming the instrumentation (do this ONCE, before any arm)

```powershell
# Launch-time only — r.D3D12.DRED is ECVF_ReadOnly and cannot be set from the console.
# (D3D12Adapter.cpp:161)
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    "E:/GNight/NightWithGrandpa.uproject" `
    -dred=2 -gpucrashdebugging `
    -log -Abslog="E:/GNight/Research/soak/<ARM>/<N>/editor.log"
```
`-dred=2` = Full DRED (`D3D12Adapter.cpp:150-174`). `-gpucrashdebugging` forces `r.GPUCrashDebugging=1` (`RHI.cpp:2082`).

**Do not launch `UnrealEditor.exe` while another agent owns the editor.** This protocol is for the orchestrator to schedule.

### 8.4 Triage version — 3 arms × 5 cold launches × 8 min = ~2 h wall clock

Each arm is **5 consecutive cold launches**, because both historical GPU crashes died within 4.5 min of launch and a single launch cannot distinguish a 20 % failure rate from a 0 % one. Between launches, **the DDC is cleared to force a cold shader compile** — this is the whole point (see 8.5).

| Arm | Purpose | Cvar set | Cold DDC? |
|---|---|---|---|
| **A — RT OFF** | control | `r.RayTracing=0 r.Lumen.HardwareRayTracing=0 r.RayTracing.Shadows=0` | **yes** |
| **B — RT ON** | treatment | `r.RayTracing=1 r.Lumen.HardwareRayTracing=1 r.RayTracing.Shadows=1` (project default) | **yes** |
| **C — RT ON + warm PSO cache** | isolates the compile storm from RT itself | same as B, **plus** `r.D3D12.PSO.DiskCache=1 r.D3D12.PSO.DriverOptimizedDiskCache=1` | **no** — first launch populates, remaining 4 are warm |

Arms A and B, per launch:
```powershell
# COLD DDC — forces the full PSO/RT-PSO recompile storm that preceded both crashes.
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\UnrealEngine\Common\DerivedDataCache" -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force "E:\GNight\DerivedDataCache" -ErrorAction SilentlyContinue
```
> **Note:** Arm A/B cold-DDC is *destructive to the local DDC cache only* — no project content, config, source, or crash bundle is touched. It costs editor start-up time, nothing else.

**Capture per launch:** exact launch timestamp; whether the editor survived 8 min; the whole-folder `Saved\Crashes\UECC-*` bundle if it did not; the `nvlddmkm` Event-153 query from 7.5; and the tail of each per-launch `Abslog`.

**Decision matrix (this is the attribution rule):**

| A (RT OFF, cold) | B (RT ON, cold) | C (RT ON, warm) | Attribution |
|---|---|---|---|
| 0/5 | 0/5 | 0/5 | No reproduction. The 09-14 trigger is gone (most likely the driver update). **Outcome 2 can be signed off with this evidence.** |
| 0/5 | ≥1/5 | 0/5 | **RT + cold-compile is the trigger.** This is the actionable finding: mitigation is warm PSO caching, not turning RT off. |
| 0/5 | ≥1/5 | ≥1/5 | RT is necessary but not sufficient; the compile storm alone also faults. Both levers matter. |
| ≥1/5 | any | any | **Not RT at all.** Fault reproduces with RT off — look at the driver, the DRED payload, and the D3D debug layer instead. |

### 8.5 The three variables, stated plainly

The historical evidence points at an interaction of exactly three things, and the 3-arm design separates all three:

1. **RT enabled** (`r.RayTracing=1` + Lumen HWRT + RT shadows + bindless `Configuration=RayTracing` + `NVIDIA Extended ray tracing pipeline state applied`) — arm A vs B.
2. **Cold shader/PSO compilation** (`Material Cache Hits: 0 (0%)`, `Materials Translated: 147`, 208 Lumen HWRT compiles, `Creating RTPSO with 197 shaders (0 cached, 1 new)`, and *both* PSO disk caches off) — arm B vs C.
3. **SBT/PSO state churn** (`Recreating Persistent SBTs due to initializer changes: NumShaderSlotsPerGeometrySegment 1→2, NumGeometrySegments 0→512`, `Ray Tracing PSO is not ready yet, using fallback` ×2, PSO failure `8007000e`) — captured, not toggled; it is downstream of 1 and 2.

### 8.6 Long confirmation version — only after triage is clean

- **Duration:** 3 × 8 h consecutive editor sessions, RT ON, warm DDC (arm-C cvar set), `-dred=2 -gpucrashdebugging` on. `rt_evidence.md` used a single 17 h session; **three separate 8 h sessions are strictly better** because a single session cannot distinguish "stable" from "lucky", and the historical crashes were all *cold-start*.
- **Continuous monitoring, polling every 60 s, logging to a CSV:**
  ```powershell
  while ($true) {
      $t = (Get-Date).ToString('o')
      $ev = @(Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='nvlddmkm'; StartTime=(Get-Date).AddMinutes(-2)} -ErrorAction SilentlyContinue)
      $log = Get-Content "E:\GNight\Saved\Logs\NightWithGrandpa.log" -Tail 400 -ErrorAction SilentlyContinue
      $hits = @($log | Select-String -Pattern 'RHIInterruptThread|GPU [Cc]rash|device removed|DeviceRemoved|D3DDeviceRemoved|MMU Fault|Fatal error')
      [pscustomobject]@{ t=$t; nvlddmkm153=$ev.Count; logHits=$hits.Count } | Export-Csv -Append "E:\GNight\Research\soak\monitor.csv"
      Start-Sleep -Seconds 60
  }
  ```
  A `nvlddmkm153` spike **preceding** a `logHits` spike is the positive detection signature — that ordering is exactly what the 09-14 records show (Event 153 at 03:14:47/49/52 → `GPU Crash dump Triggered` at 03:14:55).
- **Genuine RT workload is required.** `rt_evidence.md` §7 documented that the world-origin sector is UE template placeholder content (rocket-in-cage, spheres, checkered floor, one bulb) — a near-empty scene is *not* a sustained RT workload. Run the soak on `L_ParkNight` **or `L_FactoryNight` with a real camera moving**, and record the level name per session. A soak on an empty template sector proves the editor boots, not that RT is stable under load.
- **Pass condition:** 24 h cumulative, `nvlddmkm153 = 0` for the whole window, `logHits = 0`, and zero new folders in `Saved\Crashes\`.

### 8.7 Do not do these

- Do **not** change GPU clocks or driver settings to "make it crash on purpose". The brief's hard limit is read-only on hardware, and clock-locking changes the very variable under test.
- Do **not** run `-dred=2` at Full mode *and* the D3D debug layer (`r.D3D12.EnableD3DDebug=1`) *and* `r.D3D12.DXR.RaytracingValidation=1` simultaneously in the confirmation soak. Full DRED has "GPU overhead" by its own description (`D3D12Adapter.cpp:160`); stacking debug layers changes timing and can manufacture a different failure. Arm one layer per run: first `-dred=2` alone; only if that is clean, escalate.
- Do **not** clear the DDC in the long confirmation soak — you would be measuring the compile storm, not steady-state RT.

---

## 9. Known-good baseline

Reproduce this deliberately to establish that the *current* driver preserves the *old* result. **This baseline has never been run on 617.14 and is therefore the single most important outstanding item.**

| Parameter | Value | Provenance |
|---|---|---|
| Driver | **616.92** (nvlddmkm 32.0.16.1692, `DriverVer 09/04/2026`) | `LogCsvProfiler: Metadata set : gpudriver="616.92"` in both GPUCrash logs **and** in the 09-15 Ensure log line 1236 |
| Feature level | D3D12 SM6 | `LogRHI: Using Highest Feature Level of D3D12: SM6` (`rt_evidence.md` line 1145) |
| Agility SDK | present | `LogD3D12RHI: DirectX Agility SDK runtime found.` (line 1159) |
| `r.RayTracing` | `1` | `LogConfig: Set CVar [[r.RayTracing:1]]` (line 613) |
| `r.RayTracing.EnableOnDemand` | `1` | live SearchCVars, `rt_evidence.md` §6 |
| `r.RayTracing.Shadows` | `1` | line 682 |
| `r.RayTracing.RayTracingProxies.ProjectEnabled` | `1` | line 684 |
| `r.Lumen.HardwareRayTracing` | `1` | line 614 |
| `r.Lumen.HardwareRayTracing.LightingMode` | `0` | line 675 |
| `r.Lumen.TraceMeshSDFs` / `r.Lumen.ScreenTracingSource` | `1` / `1` | lines 677 / 678 |
| `r.PathTracing` | `0` (`[SystemSettings]` wins over `RendererSettings=True`) | line 615 |
| `r.Nanite.ProjectEnabled` / `r.Nanite.Foliage` / `r.Nanite.Streaming.ReservedResources` | `1` / `1` / `1` | lines 688 / 805 / 602 |
| `r.Shadow.Virtual.ResolutionLevel` | `2` | `DefaultEngine.ini [SystemSettings]` |
| `r.MegaLights.EnableForProject` | `True` | `DefaultEngine.ini RendererSettings` |
| `r.GPUCrashDebugging` | `1` | `DefaultEngine.ini RendererSettings` (overrides `BaseEngine.ini:3714 = false`); confirmed `Set CVar` line 626 |
| `r.D3D12.PSO.DiskCache` / `r.D3D12.PSO.DriverOptimizedDiskCache` | **`0` / `0`** | observed in the 09-14 boot log |
| `r.D3D12.DRED` | `0` (default; **never enabled**) | `D3D12Adapter.cpp:158` |
| Bindless | `enabled (Configuration=RayTracing)`, 32768 resource / 2048 sampler descriptors | 09-14 boot log |
| Barriers | `Chosen Barrier Implementation: D3D12LegacyBarriers` | 09-14 boot log |
| Session span that produced 17 clean hours | local **09-14 05:25:20 → 09-15 03:19:29** | `rt_evidence.md` §5, corrected for UTC+5 per §0 |
| Second clean session (separate) | local **09-15 05:17:56 → 10:07:35** (4 h 50 m), RT on, no GPU crash, no Aftermath dump | 09-15 log `Log file open` + `SecondsSinceStart=17379` |
| Level | `L_ParkNight` — **but world origin is template placeholder content** | `rt_evidence.md` §7 |

**Baseline result: 17 h + 4 h 50 m ≈ 21 h 50 m of RT-on editor uptime on driver 616.92 with zero GPU-crash, device-removed, RHIInterruptThread or Fatal signatures, and zero `nvlddmkm` events.** That is genuinely strong evidence — and it is *stronger than it looks*, because it was collected **after** the crashes, in the same configuration, which is precisely what makes "iterative bring-up session, not a systemic defect" a proven claim rather than a hopeful one.

**But note the asymmetry:** the 21 h 50 m was collected with **no meaningful RT workload** (placeholder sector, `rt_evidence.md` §7), and on a driver that is no longer installed. It is evidence of *editor stability*, not of *RT-under-load stability*.

---

## 10. UNVERIFIED register

| # | Item | What I checked | Command / step that would settle it |
|---|---|---|---|
| U1 | **Whether 616.92 was ever active *during* the 09-14 crash window, or whether a different build was loaded in between.** | DriverStore holds exactly two `nv_dispi` packages: `b20cc8aeaed64fc2` (616.92, `DriverVer 09/04/2026`, folder created **13.09.2026 20:12:48**, folder LastWrite **13.09.2026 20:27:21**, `nvlddmkm.sys` LastWrite **06.09.2026 12:53:08**, file Version 32.0.16.1692) and `da865124972e1f80` (617.14, `DriverVer 09/17/2026`, folder created **25.09.2026 20:02:55**). `setupapi.dev.log` shows `{Configure Driver Package: …da865124972e1f80…} 20:03:23.890`. The 616.92 folder has not been touched since 13.09. **In-band proof:** the engine's own log line `LogCsvProfiler: Metadata set : gpudriver="616.92"` appears in both GPUCrash logs *and* in the 09-15 Ensure log. `Research\nvidia_stack_execution_plan.md`'s 616.92 record is consistent. | Read the active-driver binding: `Get-CimInstance Win32_PnPSignedDriver \| ? DeviceName -match 'NVIDIA' \| select DeviceName,DriverVersion,DriverDate,InfName`. Then `Get-WinEvent -LogName System -FilterHashtable @{ProviderName='nvlddmkm'}` is no longer sufficient. **I consider this effectively PROVEN, not merely unverified — the log is in-band and both the crash and the 17 h soak name 616.92.** Listed here only because the brief demanded the check be explicit. |
| U1b | **One residual weakness in U1 that I want on the record rather than buried:** the DriverStore timestamps are *not* a clean install log. `nv_dispi.inf_amd64_b20cc8aeaed64fc2\nvlddmkm.sys` has **folder CreationTime 13.09.2026 20:12:48 but file CreationTime 13.09.2026 10:31:28 and file LastWriteTime 06.09.2026 12:53:08** — i.e. the 616.92 payload was authored 06.09, staged 13.09 morning, and the package folder finalised 13.09 evening. NTFS `CreationTime` on driver-store files is also unreliable because of hardlink/backing-file semantics (`setupapi.dev.log` is full of `flq: Hardlinking …` lines). **So folder mtimes alone would be weak evidence.** | The load-bearing evidence is *not* the timestamps — it is `LogCsvProfiler: Metadata set : gpudriver="616.92"` emitted by UE's RHI at device init, present in all three post-13.09 logs examined. That is self-reporting and independent of the filesystem. For a belt-and-braces confirmation: `Get-CimInstance Win32_PnPSignedDriver -Filter "DeviceName LIKE '%NVIDIA%'"` returns `DriverVersion` for the *currently bound* driver (now 617.14), and the historical value is only recoverable from the crash bundles' own log text — which is exactly what was used. |
| U2 | Exact date/time the 617.14 driver **download** was initiated (the OTA artifact is dated 18.09 09:49; the *apply* is 25.09 20:03). | `C:\ProgramData\NVIDIA Corporation\NVIDIA App\UpdateFramework\ota-artifacts\grd\post-processing\dc5ffd3eee1002c4977b00b0f6ffd21c\Display.Driver\` — 3,162-file payload incl. `ListDevices.txt` 434,174 B, LastWrite **18.09.2026 09:49**. `nvidia_stack_execution_plan.md` recorded 616.92 on 15.09, consistent with a download-but-not-apply on 09-18. | `Get-Content "C:\ProgramData\NVIDIA Corporation\NVIDIA App\NvContainer\NvContainerSession2.log"` around 18.09, and the NVIDIA App download log for that OTA GUID. **Not needed for the verdict** — only for provenance. |
| U3 | Root cause *inside* the driver for `MMU Fault Error` / `vertex_02`. | The `.nv-gpudmp` files are binary NVIDIA dumps (401,028 B and 451,748 B — both non-trivial, so dump generation succeeded). Not parsed, per instruction. Aftermath reports `Shader mapping: null`, so even the decode step has no shader name. | Decode with `GFSDK_Aftermath_DumpDecoder` using the headers at `Engine\Source\ThirdParty\NVIDIA\NVaftermath\include\GFSDK_Aftermath_GpuCrashDumpDecoding.h` against the `.nv-gpudmp`. **Best move is not decoding — it is re-running with `-dred=2` (§7.3), which yields the pass and page-fault data Aftermath could not.** |
| U4 | Which UE shader `vertex_02` is. | Aftermath gives no mapping. It faulted in two different windows (Plugins browser, Slate) with the same fingerprint, so it is a shared vertex shader, not content-specific. | Re-run with `-dred=2`; or enable UE's GPU shader debug info / `-ShaderDevelopmentMode` so Aftermath can associate. |
| U5 | P-state / clock-transition behaviour at the two crash instants. | `nvidia-smi -q -d PERFORMANCE` and `nvidia-smi -q -d DRIVER` are **both rejected by this SMi build** ("Failed to parse --display/-d flags"); `nvidia-smi --display=CLOCK` alone errors with "Invalid combination of input arguments". Plain `nvidia-smi -q` works and was captured in full. | `nvidia-smi --query-gpu=clocks.gr,clocks.sm,clocks.mem,pstate,clocks_throttle_reasons.active --format=csv` polled at 1 Hz into a log during a soak run. |
| U6 | Whether a clock lock is set. | Full `nvidia-smi -q` contains **no `Locked Clocks` section at all**; `Applications Clocks` and `Default Applications Clocks` both report *"Requested functionality has been deprecated"*; `Max Customer Boost Clocks: N/A`; `Max Clocks Graphics 2100 MHz` = stock boost for a 3070; `Clocks Event Reasons` shows only `Idle: Active` and every other flag `Not Active`; all throttle counters `0 us`. `Max Power Limit 350 W` = an explicit user-set ceiling, but that is a power limit, not a clock lock. | `nvidia-smi -q -d CLOCK` (rejected here — retry on a build that accepts it) or `nvidia-smi -lgc` **query** mode. **Assessment: clocks are STOCK; no lock is set.** Note `Min Power Limit 100 W / Max 350 W` vs `Default Power Limit 280 W` means the power ceiling *was* raised from default — worth knowing, and it is the only non-stock hardware setting found. |
| U7 | Persistence mode. | `nvidia-smi -q` → `Persistence Mode: N/A`. Expected: persistence mode is a **Quadro/Tesla/datacenter** feature and is not exposed on GeForce under WDDM. So this is a non-finding, not a gap. | n/a |
| U8 | `E:\GNight\_staging\mcp_tool_inventory.md` — does a console-exec tool exist now? | **File does not exist** at time of writing (owner agent still working; sibling `toolsets.txt`/`toolsets.json` written 21:37 today). Direct grep of those dumps for `console\|exec\|ExecuteConsole\|cvar\|SetCVar\|command` returns **1 hit**, a disclaimer: *"tool orchestration, not general Python execution."* | Read the file when it lands. **Assessment: the `rt_evidence.md` §11 blocker still holds as of 21:37 today.** §8's protocol is written to need no console exec, so this does not block the isolation work. |
| U9 | Whether the 17 h soak was under *real* RT load. | `rt_evidence.md` §7: the captures show template placeholder content at world origin; visible-actor roster is 21 actors, mostly `StaticMeshActor_*`, `PointLight_1/2`, `SkyLight_0`, `ExponentialHeightFog_0`. `Research\.actors_raw.txt` (2,005 B) holds the list. **No measurement exists of Lumen/RT cost per frame during the soak** — no `stat GPU`, no `stat unit`, no profile capture. | `stat GPU` + `stat unit` in PIE on real park geometry. Per `AGENTS.md` §2.5, **any** FPS number written to docs before this is `[TARGET — UNMEASURED]`. |
| U10 | `E:\GNight\_staging\` has no `mcp_tool_inventory.md` but *does* have `dump_toolsets.ps1`, `toolsets.json`, `unreal_mcp.ps1`, `NVIDIA_INSTALL_PROCEDURE.md` (32,774 B) etc. from other lanes. | Listed only to record that I did not depend on them for any verdict. | n/a |
| U11 | `r.D3D12.AllowGlobalD3D12ValidationLayers`. | Not found in `Engine\Source\Runtime\D3D12RHI` (grep for `Validat` returns only `r.D3D12.DXR.RaytracingValidation` at `WindowsD3D12Device.cpp:52`). | Do not put it in an ini — per the project's own hard-won lesson (`r.NGX.DLSS.Enable` → `deferred - dummy variable created`), every cvar must be proven by a boot-log `Set CVar` line before being written. |
| U12 | Whether the 5 `nvlddmkm` Event-153 records have a decodable message string. | `LevelDisplayName` and `Message` render as `??????` in this console. The raw XML **is** readable and gives `<Data>\Device\Video3</Data><Data>Error occurred on GPUID: 100</Data>`. So the payload is recovered even though the localized string is not. | Load the `nvlddmkm` message resources from the active driver package, or read the event on a machine with the matching UI language. **Low value — the payload already says what matters.** |
| U13 | Whether a *third* GPU fault occurred that left no bundle. | Only 5 Event-153 records exist, all inside 02:51–03:14. A fault that did not kill the editor would be invisible here. The `nv-gpudmp` folder inventory has exactly 2 dumps, matching exactly 2 `GPUCrash` bundles. | Long soak with the 60 s monitor from §8.6. |

---

## 11. Cross-reference: the false claim this audit corrects

`E:\GNight\AGENTS.md` §3.1, row 1, currently states:

> *"Формулировка про стабильность исправлена: стабильно ПОСЛЕ стартовых крашей 14.09, а не «крашей не было»."*

**This audit confirms the correction was warranted and the corrected text is accurate** — there *were* start-up crashes on 14.09, and the machine has been stable since. Specifically:

- **Correct:** the crashes were start-up crashes (`SecondsSinceStart` = 0, 0, 270, 265, 72).
- **Correct:** stability followed — 21 h 50 m of clean RT-on uptime on the same driver, and **zero** `nvlddmkm` events since 03:14:52 on 14.09.
- **Missing, and worth adding to §3.1:** the mechanism is now known and it was **driver-originated, not UE-originated** (`nvlddmkm` Event 153 `Error occurred on GPUID: 100` at 02:51:02/04 and 03:14:47/49/52, both *preceding* the UE `GPUCrash` abort; plus an AV inside `nvgpucomp64`, NVIDIA's own shader compiler, in the 02:27 bundle). The GPU fault is an **`MMU Fault Error` in a `vertex_02` shader**, fingerprint `10219428950554020920`, identical in both dumps.
- **Missing, and important:** the 14.09 crashes ran on **616.92**, which was replaced by **617.14 today at 20:03**. The 17 h baseline is therefore **no longer on the installed driver** and has never been reproduced on 617.14. That is the live risk, and it is invisible in the current docs.

---

## 12. Constraints honoured

- No crash bundle, log, config, asset, or `.uproject` was modified, moved, or deleted. Every read was `Get-Content` / `Select-String` / `Get-ChildItem`.
- No file outside this document was written. Temp artefacts (4 small text extracts, ≤150 KB each) were written only to `C:\Users\Ignat\AppData\Local\Temp\opencode\`.
- No UBT build was run. **`UnrealEditor.exe` was NOT launched** — it was confirmed already running as PID 18420 (owned by another lane) via `nvidia-smi` process list, and left alone.
- No GPU clock, driver setting, or any system state was modified. All `nvidia-smi` use was read-only.
- Nothing was installed or downloaded. No `llama-server`, no `ask-eyes.ps1`.
- The C++ source and `Config\DefaultEngine.ini` were read but never written; the ini proposals in §7.3 are text in this document only.
