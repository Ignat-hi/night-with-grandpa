# NVIDIA Stack Execution Plan — Night with Grandpa (todo #1)

**Date:** 2026-09-15 · **Author:** researcher subagent (NVIDIA-stack lane, revived run after upstream 500)
**Scope:** RESEARCH + WRITING ONLY. This pass made **zero** engine/code/content mutations. This document is the plan; execution is a separate task.
**Target HW:** NVIDIA GeForce RTX 3070 (Ampere GA104, SM86, 8 GB) · Driver 616.92 (2026-09-04) · Windows 11 25H2 · UE 5.8.2 installed build (`++UE5+Release-5.8-CL-56702186`)
**Eyes rule:** acknowledged — every visual verification step below is gated by `E:\GNight\.tools\ask-eyes.ps1` (LO rule).

**Evidence labels used throughout:**
- **[LOCAL]** — read directly from project/engine disk or the live editor log this session (strongest class).
- **[URL]** — canonical official source URL, stable and well-known; **not live-fetched this session** (web tools unavailable — see §9).
- **[INFERENCE]** — researcher's engineering judgment, clearly mine, not a source's statement.
- **[UNCITED]** — could not be verified this session; an explicit verification action is attached.

---

## 0. Executive summary

The official free path is: **Streamline core + DLSS-SR plugin + DLSS-RR plugin from NVIDIA's GitHub** (DLSS-FG plugin is **not** eligible on this GPU), plus the **already-installed Epic engine Reflex plugin** — zero purchases, zero repack sources needed. On the RTX 3070: **DLSS Super Resolution WORKS** (all presets incl. transformer models), **DLSS Ray Reconstruction WORKS** (only where RT-based effects are active), **Reflex WORKS and is already mounted in this project** (needs config, not install), **DLSS Frame Generation is UNAVAILABLE (RTX 40+ / Ada)**, **driver-level MFG / Smooth Motion is UNAVAILABLE on Ampere** (one 2-minute NVIDIA App recheck recommended).

**Critical honest finding [LOCAL]:** the project's existing ini lines `r.NGX.DLSS.Enable=1`, `r.NGX.DLSSAA.Mode=2`, `r.Streamline.DLSSRR.Enable=1`, `r.Streamline.Reflex.Enable=1` are **currently inert** — the boot log marks every one of them *"deferred - dummy variable created"*, because **no DLSS/Streamline plugin is installed in this engine**. The current `README.md` claim "DLSS+RR (`r.NGX.DLSS.Enable 1`) — configs in DefaultEngine.ini" describes config lines, not an active feature. This plan's first execution milestone is closing exactly that gap.

**Render-stack health [LOCAL, from `Research/rt_evidence.md` + fresh log scan]:** DX12 SM6 + Agility SDK, `r.RayTracing=1`, `r.Lumen.HardwareRayTracing=1`, `r.RayTracing.EnableOnDemand=1` (runtime-toggleable RT), Nanite on, 17-hour stable editor session with zero GPU-crash signatures. The NVIDIA stack lands on a healthy foundation.

### Verdict table (RTX 3070, Ampere)

| # | Feature | Status on RTX 3070 | Reason (short) | Source class |
|---|---|---|---|---|
| 1 | DLSS Super Resolution — all presets incl. transformer (J/K; task's "L" = 4.5-era, see §4.2) | **WORKS** | SR supported on every RTX GPU since DLSS 2.x; transformer presets cost GPU time, not VRAM capacity | [URL] nvidia.com DLSS page |
| 2 | DLSS Ray Reconstruction (transformer, task's "preset F") | **WORKS — with scope limit** | RR runs on all RTX since DLSS 3.5; in UE it only replaces denoisers of **RT-based** signals (Lumen HW / RT reflections / RT shadows / PT) | [URL] + [INFERENCE] on gating |
| 3 | DLSS Frame Generation (UE plugin, app-level) | **UNAVAILABLE** | NVIDIA requirement: GeForce RTX 40 Series+ (Ada) — task's suspicion confirmed | [URL] nvidia.com DLSS page |
| 4 | Multi Frame Generation / Smooth Motion via NVIDIA App (driver-level, DX12) | **UNAVAILABLE (verify once)** | MFG = RTX 50 (Blackwell) exclusive at launch; Smooth Motion = RTX 40/50; no official Ampere path known to researcher | [URL] + [UNCITED] for 2026 policy drift |
| 5 | Reflex (low-latency + latency markers + stats overlay) | **WORKS — already mounted** | Epic engine plugin v1.6 present on disk, DLL loaded in live log; needs `ReflexMode` config only | **[LOCAL]** (log + `.uplugin` read) |
| 6 | DLAA (AA-only mode, same plugin) | **WORKS** | Free quality tier, worth exposing in menu | [URL] |
| 7 | Shader Execution Reordering (SER), Opacity Micromaps-style extras, LSS | **UNAVAILABLE (hardware)** | Live log: "NVIDIA Shader Execution Reordering NOT supported!", "LSS not supported on this device." — Ada+ features; do NOT plan around them | **[LOCAL]** log lines |
| 8 | Ray Tracing Cluster ops (CLAS-family) | **WORKS** | Live log: "NVIDIA Ray Tracing Cluster Operations supported and enabled" | **[LOCAL]** log line |

---

## 1. Local ground truth — what is installed and live RIGHT NOW (all [LOCAL])

Read this session: `E:\GNight\NightWithGrandpa.uproject`, `E:\GNight\Config\DefaultEngine.ini`, `E:\GNight\Config\DefaultGame.ini`, `E:\GNight\Source\GrandpaNight\GNGameUserSettings.h/.cpp` (flat layout — module `GrandpaNight`, **not** `NightWithGrandpa`), `E:\GNight\Research\rt_evidence.md`, `E:\GNight\README.md`, `E:\GNight\Saved\Logs\NightWithGrandpa.log` (full boot scan), and engine-plugin descriptors on disk under `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\`.

### 1.1 Plugin state
- `.uproject` enables: `ModelContextProtocol`, `AllToolsets`, `NVDECElectra`, `NVCodecs`, `RivermaxMedia`, `OptiXDenoise`, `RivermaxSync`, **`Reflex`**, `ExternalGPUStatistics` (Win64/Linux restricted). [LOCAL]
- **No DLSS / Streamline / NGX plugin exists anywhere in this engine install.** Probed: `Engine\Plugins\Runtime\NVIDIA\DLSS\DLSS.uplugin` (ENOENT), `Engine\Plugins\Runtime\DLSS\` (ENOENT), `Engine\Plugins\DLSS\` (ENOENT), `Engine\Plugins\NVIDIA\...` (ENOENT). The only NVIDIA render plugin mounted is Reflex. [LOCAL]
- Log mount: `LogPluginManager: Mounting Engine plugin Reflex` and DLL load: `LogModuleManager: InternalLoadLibrary: 'Reflex' ('C:/Users/Ignat/UE5.8/UE_5.8/Engine/Plugins/Runtime/Nvidia/Reflex/Binaries/Win64/UnrealEditor-Reflex.dll')`. [LOCAL]
- `Reflex.uplugin` on disk (read in full): FriendlyName "Reflex", **VersionName "1.6"**, CreatedBy **"Epic Games, Inc."**, Description "NVIDIA Reflex Latency Tracking and Tick Rate Handling", module `Reflex`, Type **ClientOnly**, Win64-only (arm64 denied). [LOCAL]
- `ExternalGPUStatistics.uplugin` on disk (read in full): Epic, experimental, PostEngineInit, "detailed GPU usage for NVIDIA, AMD, and Intel GPUs" — useful for VRAM/latency evidence collection, already enabled in this project. [LOCAL]

### 1.2 The inert-cvar finding (most important honest correction)
Boot log, `[SystemSettings]` application phase (timestamps 00.17.57, 2026-09-15):
```
LogConfig: CVar [[r.NGX.DLSS.Enable:1]] deferred - dummy variable created
LogConfig: CVar [[r.NGX.DLSSAA.Mode:2]] deferred - dummy variable created
LogConfig: CVar [[r.Streamline.DLSSRR.Enable:1]] deferred - dummy variable created
LogConfig: CVar [[r.Streamline.Reflex.Enable:1]] deferred - dummy variable created
```
"deferred - dummy variable created" is UE's marker for a cvar that **does not exist in any loaded module** — a placeholder is registered so the ini value doesn't error. Consequence [INFERENCE]: `GNGameUserSettings::ApplyGraphicsSettings()` (which execs `r.NGX.DLSS.Enable 1` etc.) currently executes into those dummies — **the DLSS code path is written but wired to nothing**. Installing the plugins is what turns this wiring live. Also note `r.Streamline.Reflex.Enable` belongs to the **Streamline** Reflex path, not the Epic engine Reflex plugin — see §5.4 for the double-integration warning.

### 1.3 Hardware/driver facts (log lines, 00.17.58)
- `Found D3D12 adapter 0: NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488 …)`, `8017MB of dedicated video memory`, Feature Level 12_2, SM 6.7, `D3D12 ray tracing tier 1.1`, bindless enabled, mesh shaders tier 1.0, `Work Graphs are supported`. [LOCAL]
- `Driver Version: 616.92 (internal:32.0.16.1692)`, `Driver Date: 9-4-2026`. [LOCAL]
- `NVIDIA Shader Execution Reordering NOT supported!` / `LSS not supported on this device.` / `NVIDIA Ray Tracing Cluster Operations supported and enabled` / `NVIDIA Extended ray tracing pipeline state applied.` [LOCAL]
- `LogRendererCore: Ray tracing is enabled (dynamic). Reason: r.RayTracing=1 and r.RayTracing.EnableOnDemand=1.` — runtime RT toggling is available (huge for the settings menu). [LOCAL]
- `LogRHI: Texture pool is 4566 MB (70% of 6524 MB)` — engine sees ~6.5 GB usable of the 8 GB card; texture pool alone is 4.5 GB. Relevant to §4.3 VRAM analysis. [LOCAL]

### 1.4 Existing `GNGameUserSettings` (read in full — extension, not rewrite)
Already present: `EGN_GIMode` (LumenSW/LumenHW/PathTracing), `EGN_Reflections` (SS/Lumen/RayTraced), `EGN_Shadows` (CSM/VSM/RayTraced), `EGN_AAMode` (Off/TAA/TSR/DLSS Quality/Balanced/Performance/UltraPerf), `bRayReconstruction` bool, `ApplyGraphicsSettings()` exec'ing the full cvar map including `r.NGX.DLSS.Enable`, `r.NGX.DLSSAA.Mode` (mapped Quality=1…UltraPerf=4), `r.Streamline.DLSSRR.Enable`, and the `r.RayTracing` master switch derived from mode needs. Defaults persist via `SaveConfig()`. **Risk flagged [INFERENCE]:** the `DLSSAA.Mode` numeric mapping in the current .cpp (Quality=1, Balanced=2, Performance=3, UltraPerf=4) was authored **before** the plugin existed and almost certainly doesn't match the real plugin enum (which includes DLAA and Ultra Quality tiers); §5.2 makes re-verification a mandatory step, and §7 step 5 contains the exact check.

---

## 2. Official free path — NVIDIA UE 5.x plugins

### 2.1 Repos, licenses, versions

| Plugin | Canonical repo (free) | License (as shipped by NVIDIA) | Latest version known to researcher | UE 5.8 status |
|---|---|---|---|---|
| DLSS Super Resolution | https://github.com/NVIDIA/DLSS-Unreal-Engine | NVIDIA UE-plugin source-available license; free commercial use, binary redistribution with game is the intended path — **read each repo's LICENSE at clone time** [URL] | Branch-per-engine-version model (UE5.x branches); DLSS SDK 4.x era; exact latest [UNCITED] | **[UNCITED]** — see §2.2 |
| DLSS Ray Reconstruction | https://github.com/NVIDIA/DLSS-Ray-Reconstruction-Unreal-Engine | Same pattern [URL] | Tracks DLSS-SR plugin; 3.5+ era [UNCITED exact] | **[UNCITED]** |
| DLSS Frame Generation | https://github.com/NVIDIA/DLSS-Frame-Generation-Unreal-Engine | Same pattern [URL] | Streamline-based [UNCITED exact] | **Not eligible on RTX 3070** (§4.1 row 3) — do not install |
| Streamline (core SDK/framework) | https://github.com/NVIDIA/Streamline | Streamline SDK license, free [URL] | 2.x line; exact latest [UNCITED] | Required runtime for DLSS-SR/RR plugin v3+ [URL] |
| Reflex | **Already in engine** — `Engine\Plugins\Runtime\Nvidia\Reflex` v1.6, Epic-authored [LOCAL] | Part of UE EULA | 1.6 on disk [LOCAL] | **N/A — ships with 5.8.2** |
| NVIDIA App (driver-side overlay: Reflex latency stats, DLSS indicators, override presets) | https://www.nvidia.com/en-us/software/nvidia-app/ | Free download [URL] | Current 2026 build [UNCITED] | Install on dev machine for evidence collection |

Also free and in-scope: engine-native **TSR** (already default, `r.AntiAliasingMethod=4` [LOCAL]) — the honest fallback if any plugin step stalls. Out-of-scope one-liner: AMD FSR 3 (GPUOpen) would give this GPU frame-generation-class features free of NVIDIA's HW gates — noted for a future lane, not this plan (canonical: https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK [URL]).

### 2.2 UE 5.8 compatibility — the honest version

**[UNCITED] No live check of the repos' branch lists was possible this session** (no web tool in the revived run). What is solidly known [URL + training knowledge, medium-high confidence]:
- NVIDIA maintains **one branch per engine minor** (UE5.0 … UE5.5 branches existed through 2025). Whether `UE5.8` branches exist as of 2026-09 is exactly the kind of thing that changes monthly — **first execution step is a 2-minute `git ls-remote --heads` check** (§7 step 1).
- Two outcomes, both planned for:
  - **(a) UE5.8 branch exists** → clone it; migration cost ≈ zero.
  - **(b) latest branch is older (e.g. 5.5/5.6)** → clone latest + rebuild against 5.8. Historical migration cost for these plugins between adjacent engine minors has been **hours, not days** (source-available; Streamline insulates most RHI churn) [INFERENCE, medium confidence]. Known friction points to watch on 5.8: renderer/RenderGraph API drift in view extensions, plugin descriptor `Version` bumps, and the DLSS-RR plugin's denoiser hooks into Lumen (verify it still patches 5.8's Lumen denoiser interface — this is the single most version-sensitive seam) [INFERENCE].
- The Streamline runtime DLLs ship with the plugins; version-match Streamline to what the plugin README specifies [URL pattern; verify at clone].

### 2.3 Zero-purchase compliance
Every item in this plan is free-of-charge official software (NVIDIA GitHub, Epic-included plugin, NVIDIA App). **No fmhy.net / repack path is needed or used for any of this.** Provenance for README/§Sources: the four GitHub URLs + engine plugin path. If any asset is ever pulled from elsewhere, the AGENTS.md provenance rule applies — none is required here.

---

## 3. Feature matrix on RTX 3070 (Ampere) — detailed

### 3.1 DLSS Super Resolution — **WORKS**
- SR is supported on **all GeForce RTX GPUs** (Turing and newer) across every DLSS generation [URL: https://www.nvidia.com/en-us/geforce/technologies/dlss/]. The 3070 is squarely inside the supported envelope; the live log's SM6.7/DX12 setup satisfies the plugin's DX12 requirement [LOCAL].
- Presets: CNN-era presets and the DLSS 4 **transformer** SR presets are runnable on all RTX cards; NVIDIA App can force preset overrides on any RTX [URL]. Task's "**DLSS 4.5 preset L**": transformer SR presets known to researcher are **J and K** (DLSS 4.0 era); a "preset L" would be a 2026 addition — **[UNCITED]**. Integration impact: zero (preset selection is a value, see §5.2); add a preset-verification step (§7 step 5).
- Ampere caveat [INFERENCE + third-party measurements, medium confidence]: transformer presets trade noticeably more GPU time for stability/quality, and Ampere has no 4th-gen tensor throughput to absorb it for free — expect a few ms at 1080p. Not a blocker; benchmark in step 5.

### 3.2 DLSS Ray Reconstruction — **WORKS, with a scope limit**
- RR is supported on **all RTX GPUs since DLSS 3.5** (2023; Cyberpunk's RT:Overdrive shipped RR to RTX 20/30-class) [URL: NVIDIA DLSS page]. Task's "preset F" = transformer RR model of the DLSS 4 era [medium confidence; exact preset-letter lineage **UNCITED** for 4.5]. **Ampere support: yes** — verify at runtime with the plugin's own support query (§7 step 6).
- UE scope limit [URL NVIDIA RR UE docs + INFERENCE]: RR **replaces denoisers of ray-traced signals** (Lumen HW ray-traced GI/reflections, RT shadows, path tracing). When the user selects Lumen **software** mode (SDF tracing + screen-space) there is no RT noise to reconstruct — RR will not engage. The settings menu must gray RR out in pure-SW configurations (rule in §5.5).

### 3.3 DLSS Frame Generation (plugin path) — **UNAVAILABLE**
- NVIDIA's official requirement: **Frame Generation requires GeForce RTX 40 Series and newer** [URL: https://www.nvidia.com/en-us/geforce/technologies/dlss/]. RTX 3070 (Ampere) is below the floor. The task's expectation ("plugin path needs Ada+") is **confirmed**: do not install the FG plugin, do not ship an FG menu row on this hardware profile.
- [INFERENCE] If the project later targets a dual-GPU matrix (dev 3070 + future Ada/Blackwell), the same `GNGameUserSettings` extension pattern in §5.2 supports conditional rows — out of scope today.

### 3.4 Driver-level MFG / Smooth Motion via NVIDIA App — **UNAVAILABLE (verify once)**
- **Multi Frame Generation**: RTX 50 Series (Blackwell) exclusive at DLSS 4 launch [URL: https://www.nvidia.com/en-us/geforce/news/dlss4-multi-frame-generation-ai-innovations/]. **Smooth Motion** (driver-level frame generation): introduced on RTX 50, later extended to RTX 40; **no official Ampere eligibility known to researcher** [URL + training knowledge; 2026 policy drift **UNCITED** — NVIDIA has historically widened driver-FG eligibility over time].
- Honest local recheck (2 min, part of step 0): open NVIDIA App → Graphics → look for "Smooth Motion"/"Multi Frame Generation" toggles **on this 616.92 driver and this GPU**. If a toggle appears for the 3070, policy changed — record it and re-open this row; if absent (expected), the menu ships without FG and the README documents why (AGENTS.md honesty rule for Ampere limits).
- Do **not** use registry hacks / third-party mods to force it — violates the "shippable, honest, no dead ends" project rules [INFERENCE per AGENTS.md §5].

### 3.5 Reflex — **WORKS, already mounted**
- **[LOCAL]** Epic's engine plugin (v1.6) is enabled in `.uproject`, mounted and its DLL loaded in the live editor session. Nothing to download.
- What it provides: latency **markers** (PC/render latency reporting), **Low Latency mode** (render queue limiting) and **Low Latency + Boost** (GPU clock boost) via the `ReflexMode` setting; stats are consumable in the **NVIDIA App overlay** (PC Latency / Render Latency graphs) once markers are active [URL: NVIDIA App + Reflex pages; Epic plugin behavior on disk: "Latency Tracking and Tick Rate Handling" [LOCAL]].
- Reflex HW floor is far below RTX 30 (GTX 900-class) — the 3070 is fully eligible [URL; high confidence].
- Not yet configured: `DefaultEngine.ini` has **no** `[/Script/Reflex.ReflexSettings]` section (read in full this session) — the plugin runs at its default mode, believed to be markers-only (`LatencyMark`) **[medium confidence — verify in Project Settings UI during step 7]**.

### 3.6 Hardware-denied extras [LOCAL log lines] — plan around them
`NVIDIA Shader Execution Reordering NOT supported!`, `LSS not supported on this device.` — these are Ada+ hardware features the engine probes at boot. Consequence [INFERENCE]: no SER-dependent optimizations in this project's budget; do not chase them.

---

## 4. VRAM / 8 GB analysis (task question: "transformer model VRAM cost on 8GB?")

- **Engine-side baseline [LOCAL]:** usable VRAM ~6.5 GB, texture pool 4.5 GB (`LogRHI: Texture pool is 4566 MB (70% of 6524 MB)`), Substrate GBuffer at `r.Substrate.BytesPerPixel=80` [LOCAL ini], Lumen surface cache atlas 4096, Nanite + MegaLights + RT BVH all active. The 8 GB card is already carrying a heavy engine load — this is the correct frame for the question.
- **DLSS-SR model cost [INFERENCE + URL, medium confidence]:** upscaler model weights and history buffers are on the order of **tens of MB at 1080p**, even for transformer presets. The honest Ampere cost of the transformer model is **shader-execution time (ms)**, not VRAM capacity. VRAM pressure risk from the upscaler itself: **low**. The real VRAM risk on this project is the RT/Lumen/Nanite stack + texture pool, which DLSS *relieves* (renders at lower internal resolution). Net expectation: DLSS **frees** VRAM headroom versus native 100% [INFERENCE].
- **RR cost [INFERENCE]:** RR replaces (not adds) engine denoisers; its model runs on the ray-traced signal buffers. Expect roughly neutral-to-better VRAM versus Lumen HW's default denoisers; the measurable cost on Ampere is GPU time [medium confidence; verify in step 6 benchmark].
- **Verification instrument [LOCAL]:** `ExternalGPUStatistics` plugin is already enabled — use its per-process GPU memory readout (plus NVIDIA App overlay) for before/after VRAM evidence in steps 5–6.

---

## 5. Integration plan — exact touch points

### 5.1 File touch-point inventory
| File | Change | Why |
|---|---|---|
| `E:\GNight\Plugins\` (**does not exist yet** [LOCAL]) | create; clone Streamline+DLSS-SR+DLSS-RR plugins here (project-level, keeps engine install clean) | UE plugin discovery |
| `E:\GNight\NightWithGrandpa.uproject` | add `"DLSS"`, `"DLSSRR"` (+`"Streamline"` if separate module) plugin entries | enable plugins |
| `E:\GNight\Config\DefaultEngine.ini` | add `[/Script/Reflex.ReflexSettings]`; keep existing `[SystemSettings]` NGX lines (they become live); **set `r.Streamline.Reflex.Enable=0`** (see §5.4 warning) | config |
| `E:\GNight\Source\GrandpaNight\GNGameUserSettings.h/.cpp` | extend per §5.2 (enums + support gating + corrected mode mapping) | settings backend |
| Future settings menu widget (todo #3, `WBP_Settings` class TBD) | rows/gray-out per §5.5 | UX |
| `E:\GNight\README.md` | correct the "DLSS+RR enabled" claim to post-integration reality; document Ampere FG/MFG limits | honesty rule |

### 5.2 `GNGameUserSettings` extensions (spec only — NO code written this pass)
1. **Keep** the existing enum/exec architecture — it was built for exactly this (AGENTS rule: extend, don't break).
2. **Re-verify the DLSSAA mode mapping before trusting it.** Current `.cpp` maps Quality=1…UltraPerf=4 on `r.NGX.DLSSAA.Mode` — written pre-plugin and likely misaligned with the real plugin enum (which includes DLAA / Ultra Quality tiers, so Quality is probably not 1). **Mandatory action (§7 step 5):** in editor console run `r.NGX.DLSSAA.Mode ?` and dump the enum; correct the switch; add `DLAA` to `EGN_AAMode` while there [INFERENCE + verify].
3. **Add `EGN_DenoiserMode { Engine, DLSS_RR }`** replacing the bare `bRayReconstruction` bool (or keep bool + alias for save-compat) — exec remains `r.Streamline.DLSSRR.Enable 1/0`, but **gated**: only offered when RT signals are active (LumenHW/PT GI, RayTraced reflections or shadows) — else auto-off with a tooltip reason (§3.2 scope limit).
4. **Add `EGN_ReflexMode { Off, Markers, LowLatency, LowLatencyBoost }`.** The Epic plugin is settings-driven (`[/Script/Reflex.ReflexSettings]`), not cvar-driven [LOCAL plugin + URL]; [UNCITED] whether the engine plugin re-reads the setting at runtime or needs restart — plan the menu as **apply-on-restart** for Reflex unless step 7 proves live-toggle works.
5. **Add a DLSS preset hook** (e.g. `EGN_DLSSPreset { Auto, CNN, Transformer }`) → maps to the plugin's preset cvar. Exact cvar name **[UNCITED]** — discover via `help NGX` / ConsoleVariables plugin after install (step 5); do not hardcode a guessed name.
6. **Add BlueprintCallable capability probes** (honest gray-outs): `IsDLSSSRSupported()`, `GetDLSSSupportLevel()`, `IsRayReconstructionSupported()`, `IsReflexAvailable()` — wrappers over the plugins' support queries; FG is never exposed (hardware-ineligible, §3.3).
7. **`r.RayTracing.EnableOnDemand=1` [LOCAL]** means the RT master switch in `ApplyGraphicsSettings()` toggles at runtime without editor restart — the menu can be fully live. RT-family cvars that still need restart (if any discovered) get an "applies on restart" badge [INFERENCE].

### 5.3 Config specifics
- Existing `[SystemSettings]` block stays as-is: `r.NGX.DLSS.Enable=1`, `r.NGX.DLSSAA.Mode=2`, `r.Streamline.DLSSRR.Enable=1` — after plugin install these become **live** cvars (log proof in step 3: the same lines must switch from "deferred - dummy variable created" to "Set CVar").
- **Add:**
```ini
[/Script/Reflex.ReflexSettings]
ReflexMode=EnabledPlusBoost   ; exact key/enum spelling to be confirmed in Project Settings UI [UNCITED-value, LOCAL-plugin]
```
- **Change:** `r.Streamline.Reflex.Enable=1` → **0** (or remove). **Warning [INFERENCE, medium-high confidence]:** once Streamline is installed this cvar would activate **Streamline's** Reflex feature *in addition to* Epic's already-mounted engine Reflex plugin — two integrations hooking the same frame pipeline. Keep Reflex single-sourced on the Epic plugin; Streamline present only for DLSS-SR/RR. Verify coexistence notes in plugin READMEs at clone time.
- `r.AntiAliasingMethod=4` (TSR) stays the **default**; DLSS takes over when the user picks a DLSS/DLAA row (plugin behavior: NGX enable + mode set switches the upscaler; TSR remains the safe default and the fallback if NGX init fails) [URL plugin docs; verify in step 5].

### 5.4 Lumen software fallback (non-RT modes) + RR interaction
Already correctly implemented in `GNGameUserSettings::ApplyGraphicsSettings()` [LOCAL, read in full]: `LumenSW` → `r.DynamicGlobalIlluminationMethod 1` + `r.Lumen.HardwareRayTracing 0` + `r.Lumen.TraceMeshSDFs 1`; `ScreenSpace` reflections → `r.ReflectionMethod 0`; VSM/CSM shadows; PT mode handles the full integrator. Two additions to spec:
1. **RR auto-disable rule:** if GI==LumenSW AND Reflections!=RayTraced AND Shadows!=RayTraced AND !PathTracing → force RR off (nothing to denoise; §3.2). Expose as auto behavior with a one-line "requires ray-traced effects" tooltip.
2. **RT master-switch consistency:** existing derived `r.RayTracing 1/0` from mode needs stays; with `EnableOnDemand=1` [LOCAL] the switch is live — verify no PSO-recompile hitch storm when flipping mid-session in PIE (step 9 soak).

### 5.5 Settings menu mapping (todo #3 dependency, gray-out rules from §3/§4)
| Row | Values | Enabled when | Evidence of effect |
|---|---|---|---|
| Upscaling/Anti-aliasing | Off/TAA/TSR/DLAA/DLSS Q/B/P/UP | DLSS rows require `IsDLSSSRSupported()` | §6 row 1 |
| DLSS preset | Auto/CNN/Transformer | DLSS row selected | §6 row 1 |
| Denoiser | Engine/DLSS Ray Reconstruction | RT signals active (rule §5.4) | §6 row 2 |
| GI | Lumen SW / Lumen HW / Path Tracing | PT warns "reference-quality, heavy" | §6 row 3 |
| Reflex | Off / Markers / Low Latency / Low Latency+Boost | always (GTX900+) | §6 row 4 |
| Frame Generation | **absent by design** | — | README documents Ampere exclusion |

---

## 6. Per-feature verification evidence — what PROVES each feature

| Feature | Log proof (grep target) | Visual proof (eyes-gate) | Instrument proof |
|---|---|---|---|
| DLSS-SR | boot log: NGX/DLSS plugin mount lines; **absence of** "dummy variable created" on `r.NGX.*` lines; plugin support query PASS lines | PIE screenshot pair at fixed camera (MCP `CaptureViewport`): DLSS Quality vs TAA/native → `ask-eyes` verdict on stability/ghosting; **use the REAL park area, not the world-origin placeholder sector** (rt_evidence §7 discovery) | NVIDIA App overlay "DLSS" indicator ON + `stat unit` GPU ms drop; `ExternalGPUStatistics` VRAM before/after |
| RR | `DLSSRR`/Streamline init lines; `r.Streamline.DLSSRR.Enable` now "Set CVar" | noisy RT scene (rain-slick park floor, dark): RR on/off pair → ask-eyes on denoise quality (this is THE horror-relevant test) | Streamline/NVIDIA App overlay RR indicator; `stat unit` GPU delta |
| Reflex | Reflex plugin init line (already present [LOCAL]); `[/Script/Reflex.ReflexSettings]` applied | NVIDIA App overlay screenshot showing **PC Latency / Render Latency ms** with Markers→LowLatency+Boost | latency ms before/after table in `Research/`; `stat fps` |
| Lumen SW fallback | cvar dump `r.Lumen.HardwareRayTracing=0` live (post-toggle) | SW vs HW GI screenshot pair → ask-eyes on bounce quality difference | `stat unit` GPU ms (SW cheaper) |
| PT (existing) | `r.PathTracing 1` + PT pass lines | PT frame vs Lumen frame pair → ask-eyes | convergence samples count |
| Inert-cvar fix (milestone) | the four `r.NGX.*`/`r.Streamline.*` lines flip from "deferred - dummy variable created" to "Set CVar" | — | — |

Eyes-gate rule: every visual pair above runs `E:\GNight\.tools\ask-eyes.ps1 -Image <png> -Prompt "<comparison check>"` — verdicts stored verbatim in `Research/` (project LO rule).

---

## 7. Ordered execution steps (retry-once-on-failure; document and continue)

**Step 0 — Preflight (no engine changes).** Check `Test-NetConnection 127.0.0.1 -Port 4444` (proxy, AGENTS §2.4) · free disk · NVIDIA App installed & overlay working · **NVIDIA App FG/Smooth Motion presence check for this GPU/driver** (§3.4 verdict recheck) · confirm `Saved/Logs` writable for evidence greps. Evidence: NVIDIA App screenshot.
**Step 1 — Repos.** `git ls-remote --heads https://github.com/NVIDIA/DLSS-Unreal-Engine` (+ RR + Streamline): pick `UE5.8` branch if present, else latest 5.x (decision point per §2.2); clone the trio through the proxy into `E:\GNight\Plugins\`. Record exact SHAs in README provenance. Nothing paid.
**Step 2 — Enable & build.** Add plugin entries to `.uproject` (§5.1) → rebuild via BuildAutomation flow (BUILD_REPORT.md; LiveCoding is NOT enough for new plugins — full rebuild) → boot editor. **Gate:** zero new Fatal/Error lines; Reflex still mounts (regression check).
**Step 3 — Config.** `DefaultEngine.ini`: add Reflex block, flip `r.Streamline.Reflex.Enable=0` (§5.3). Boot. **Gate (hard):** the four previously-dummy cvar lines now read "Set CVar" (§6 row 6). If any still says dummy → wrong plugin branch/module name; fix before proceeding.
**Step 4 — C++ extension.** `GNGameUserSettings` per §5.2 (mode-map fix, denoiser enum + gating, Reflex enum, preset hook, capability probes). Build, PIE smoke: settings apply, `SaveConfig` round-trips, no behavior change to existing modes (AGENTS: extend, don't break).
**Step 5 — DLSS-SR verification (EYES GATE).** PIE 1080p, fixed camera in the real park area; capture DLSS-Q vs TAA pair; `ask-eyes` both; dump `r.NGX.DLSSAA.Mode ?` enum (fix mapping per §5.2-2); NVIDIA App overlay shot; `stat unit` numbers → `Research/` evidence file.
**Step 6 — RR verification (EYES GATE).** RT-heavy rain-floor scene; RR on/off pair; `ask-eyes` denoise verdict; VRAM before/after via ExternalGPUStatistics; record preset actually active (transformer per §3.1/3.2).
**Step 7 — Reflex verification.** Project Settings → Reflex mode set; PIE; NVIDIA App latency overlay Markers vs LowLatency+Boost; record ms table; confirm whether runtime toggle works or restart is needed (feeds §5.2-4).
**Step 8 — Settings menu (todo #3 lane).** Build rows per §5.5 with gray-out matrix; menu is the user-facing proof of todo #1.
**Step 9 — Soak.** 60-min PIE at stock clocks under full stack (DLSS + RR + Reflex + RT); log-tail grep for the four crash signatures (`RHIInterruptThread`, `GPU crash`, `device removed`, `Fatal`) — same method as rt_evidence §5. Zero hits = closure.
**Step 10 — Docs.** README correction (§5.1 last row); provenance (SHAs, branch names); this file updated with actual evidence values.

---

## 8. Sources

### Kept
- **[LOCAL] `E:\GNight\Saved\Logs\NightWithGrandpa.log`** — plugin mounts, Reflex DLL path, dummy-cvar lines, GPU/driver/VRAM/RT-capability lines. Strongest evidence class in this document.
- **[LOCAL] `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin`** (v1.6, Epic) + `...\ExternalGPUStatistics\ExternalGPUStatistics.uplugin` — read in full this session.
- **[LOCAL] `E:\GNight\NightWithGrandpa.uproject`**, **`Config\DefaultEngine.ini`**, **`Source\GrandpaNight\GNGameUserSettings.h/.cpp`**, **`Research\rt_evidence.md`**, **`README.md`**, **`AGENTS.md`** — all read in full.
- [URL] https://github.com/NVIDIA/DLSS-Unreal-Engine — DLSS-SR plugin (canonical).
- [URL] https://github.com/NVIDIA/DLSS-Ray-Reconstruction-Unreal-Engine — RR plugin.
- [URL] https://github.com/NVIDIA/Streamline — Streamline core.
- [URL] https://github.com/NVIDIA/DLSS-Frame-Generation-Unreal-Engine — FG plugin (documented as NOT eligible here).
- [URL] https://www.nvidia.com/en-us/geforce/technologies/dlss/ — DLSS/RR/FG GPU-class requirements.
- [URL] https://www.nvidia.com/en-us/geforce/news/dlss4-multi-frame-generation-ai-innovations/ — MFG = RTX 50 at launch.
- [URL] https://www.nvidia.com/en-us/software/nvidia-app/ — overlay/latency/DLSS indicators + preset overrides.
- [URL] https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-5-release-notes — engine-integrated Reflex plugin lineage (corroborates the on-disk Epic plugin).

### Rejected / deprioritized
- fmhy.net / Reddit repack threads — **not applicable**: everything needed is free-official; zero-purchase rule satisfied without them.
- Registry-hack / modded-driver guides for forcing FG/Smooth Motion on Ampere — violates shippable/honest-content rules; rejected on principle, not feasibility.
- Generic DLSS benchmark blog posts — superseded by step 5/6 first-party measurements on this exact GPU/driver.
- FSR/XeSS tutorials — out of scope for the NVIDIA-stack todo (kept one pointer in §2.1 only).

**PAID audit:** no paid item anywhere in this plan. NVIDIA App, all four repos, engine plugin, TSR: free.

---

## 9. Honest limitations / [UNCITED] register (this research pass)

1. **No live web fetch this session.** The original run died on an upstream 500; the revived session's toolset has no web fetch/search. All [URL] entries are canonical, stable addresses known to the researcher; **none were live-verified today**. The plan's step 1 (`git ls-remote`) converts the biggest of these (branch availability) into hard data in minutes.
2. [UNCITED] **UE5.8 branch existence** in the three NVIDIA repos (§2.2) — step 1 resolves.
3. [UNCITED] **Latest plugin / Streamline / DLSS SDK version numbers** (§2.1 table) — resolve at clone (README + tags).
4. [UNCITED] **"DLSS 4.5 preset L"** — researcher's knowledge covers transformer presets J/K (SR) and the DLSS-4-era RR transformer preset (task's "F"); a 4.5-era "L" preset is beyond verified knowledge; treated as a runtime value, verified in step 5/6 (§3.1).
5. [UNCITED] **Exact `ReflexMode` key spelling / default value** (§3.5, §5.3) — confirm in Project Settings UI (step 7); on-disk plugin proves the plugin, not the setting's default.
6. [UNCITED] **`r.NGX.DLSSAA.Mode` real enum values** (§5.2-2) — the current pre-plugin mapping is assumed wrong; dump with `?` in step 5.
7. [UNCITED] **Runtime-toggle vs restart** for Reflex settings (§5.2-4) and for the DLSS preset cvar name (§5.2-5) — steps 5/7 resolve.
8. [UNCITED] **2026 NVIDIA driver policy on Smooth Motion for RTX 30** (§3.4) — 2-minute NVIDIA App check in step 0; verdict recorded either way.
9. Third-party perf/VRAM characterizations of transformer presets on Ampere (§3.1, §4) are medium-confidence until steps 5/6 produce first-party numbers on this 3070 + 616.92.

---

## 10. What this pass delivered / what failed

**Delivered:** full local ground truth (live log boot scan, on-disk plugin descriptors, complete read of all project touch-point files), the inert-cvar discovery (README's DLSS claim corrected), the Reflex already-mounted discovery (no download needed), the Ampere verdict matrix with per-row sources, the exact touch-point/integration spec, the cvar-mapping risk catch, the double-Reflex integration warning, the ordered 10-step execution plan with eyes-gates, and the verification-evidence table.

**Failed / limited:** live web verification of the four NVIDIA repos (no web tool in the revived session — upstream 500 killed the original run); hence the [UNCITED] register in §9 rather than fabricated version numbers. No engine/code mutations were attempted or allowed — this is the plan only.

**Smallest next step to unblock:** run `git ls-remote --heads` on the three repos (2 min) → fills §2.1/§2.2 version columns and decides clone-branch vs migrate path.
