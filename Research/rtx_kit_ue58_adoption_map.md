# RTX Kit 2026.3 → UE 5.8 Adoption Map

**Owner:** Agent 1 (read-only research) · **Project:** Night with Grandpa · **Reference box:** RTX 3070 (Ampere, 8 GB)
**Tiers (LO, verbatim):** `R7 5700X3D + RTX 5070` (High) · `2700X Plus + RTX 5080` (Ultra) · `i5-12400F + RTX 4060` (Medium) · `i3-12100F + GTX 1080` (Low / no RT)

> ## ⚠ REVISION 2026-09-27 — READ THIS BEFORE THE TABLES
>
> **The RTX Kit is NOT installed on this machine.** A separate audit searched `C:\` (depth ≤ 2),
> `C:\Program Files\NVIDIA Corporation`, `C:\ProgramData` and `E:\` and found **no RTX Kit folder**. The NVIDIA
> software that *is* on disk is: **Nsight Compute 2025.1.0, Nsight Graphics 2026.3.1, Nsight Systems 2024.6.2 and
> 2026.4.1, NVIDIA App, NVIDIA Texture Tools, FrameViewSDK** — tooling, not SDKs. Every folder listing confirmed
> this pass: `Get-ChildItem 'C:\Program Files\NVIDIA Corporation' -Directory` returns exactly `FrameViewSDK,
> Installer2, Nsight Compute 2025.1.0, Nsight Graphics 2026.3.1, Nsight Systems 2024.6.2, Nsight Systems 2026.4.1,
> NvContainer, NVIDIA App, NVIDIA Texture Tools, NvTelemetry, SDK Manager`. **Therefore nothing in §2.7, §2.8,
> §2.10 or §2.11 of the previous revision of this file may be cited as project evidence.** Those sections are
> retained below only as *textbook descriptions of the kit* and are marked `NOT A PROJECT ASSET`.
>
> **This pass changed §3–§7 wholesale.** The previous §3 ("The DLSS login-gate reality") and §3.3 ("Four dead cvars
> are sitting in the project's `DefaultEngine.ini` right now") are **RETRACTED as fact**: the DLSS plugin is
> installed at `E:\GNight\Plugins\DLSS` v8.8.0-NGX310.9.1 and is live in the boot log. The retraction and its
> cause are recorded in §3.6 rather than deleted, per the project's rule of marking a superseded claim.
>
> **The method rule is unchanged and was followed:** every verdict below is backed by a `file:line`, a
> **numbered log line in `E:\GNight\Saved\Logs\NightWithGrandpa.log`**, or a directory listing made this pass.
> Anything I could not source is `UNVERIFIED` in §9, with the command that settles it. This pass made **no**
> config, source, content, editor or MCP change.

---

## 0. Methodological note (corrects a common mistake)

`BaseEngine.ini` is **not** a cvar registry. It only holds cvars the engine explicitly sets or documents. Most
renderer cvars are registered purely in C++ (`TAutoConsoleVariable`) and take their default from the **C++ literal**,
appearing in no ini at all.

Proof from this engine: `r.Lumen.HardwareRayTracing` **does not appear anywhere in `BaseEngine.ini`**, yet it is a
real shipped 5.8 cvar — `Engine/Source/Runtime/Renderer/Private/Lumen/LumenHardwareRayTracingCommon.cpp:16-29`.

**Therefore this doc uses a dual sweep: ini files *and* C++ `TEXT("r.…")` registration sites.** "Absent from ini" is
never treated as "does not exist."

A third correction, added 2026-09-27 and **proven, not inferred**: the C++ default is not always what a reader
assumes, and in one case it inverts a project's stated intent. `r.PathTracing` is registered with **default `1`**
(`Renderer/Private/PathTracing.cpp:8`), i.e. the engine *guards material permutations* for the path tracer by
default. The project turns it **off** explicitly, in two places, on purpose (`Config/DefaultEngine.ini:174` and
`:340`; boot log:648 `Set CVar [[r.PathTracing:0]]`). "Path tracing is off" is therefore a **project decision**,
not an engine limitation, and the previous revision's framing of it as a contradictory duplicate is retired (§3.3).

---

## 1. Executive verdict table

Verdicts: **A** = already reachable and live in UE 5.8 (give exact cvar/plugin + current project value) ·
**B** = reachable with an ini/config change · **C** = not reachable in UE 5.8 (needs engine modification or a gated download)

Values in the "current project value" column are the state of `Config/DefaultEngine.ini` as of **2026-09-27**,
cross-checked against the 2026-09-27 09:33 boot log where a `Set CVar` line exists.

| RTX Kit component | Verdict | UE 5.8 mechanism (exact) | Current project value | Required change | Low 1080 | Med 4060 | High 5070 | Ultra 5080 |
|---|---|---|---|---|---|---|---|---|
| **ReSTIR PT** (RTXPathTracing) | **A** | `r.PathTracing` (`PathTracing.cpp:8`, `ECVF_RenderThreadSafe\|ECVF_ReadOnly`, **C++ default 1**) | **`False`** at `DefaultEngine.ini:174` **and** `:340`; log:648 `Set CVar [[r.PathTracing:0]]` | none — deliberately off, and **not menu-toggleable** (read-only, §4.2) | ✗ (no RT) | ✓ | ✓ | ✓ |
| **ReSTIR PI / Lumen ReSTIR Gather** | **A** | `r.Lumen.FinalGatherMethod=2` + `LumenReSTIRGather.cpp:273-277` gate = `SP_PCD3D_SM6 && DoesPlatformSupportLumenGI` | **not requested.** Applied value is `1` (log:989) = Screen Probe Gather | `r.Lumen.FinalGatherMethod=2` in a scalability group. Gate is **platform**, not GPU-arch, so a 3070 qualifies | ✗ | ✓ | ✓ | ✓ |
| **ReSTIR GI** (RTXGlobalIllumination) | **A** | `r.Lumen.HardwareRayTracing` (default **1**, `LumenHardwareRayTracingCommon.cpp:16-29`), `r.Lumen.HardwareRayTracing.HitLighting.Allowed` (`:43-48`) | master **not in any ini** → sits at C++ default 1. HitLighting **on**: log:1024 `Set CVar [[r.Lumen.HardwareRayTracing.HitLighting.Allowed:1]]` | none | ✗ | ✓ | ✓ | ✓ |
| **ReSTIR DI** (RTXDynamicIllumination) | **A** | `r.Lumen.HardwareRayTracing.HitLighting.*` (`:50-113`), Lumen surface cache atlas | atlas **4096** (log:990) = `GlobalIlluminationQuality@3`; `LightingMode=0` (surface-cache hit lighting) | none | ✗ | ✓ | ✓ | ✓ |
| **MegaLights / RTXDI** | **A** | `r.MegaLights.EnableForProject` — **C++ default `0`** (`MegaLights/MegaLights.cpp`), help text: *"MegaLights requires Hardware Ray Tracing, and does not support Directional Lights. Experimental feature."* | **OFF at boot.** The ini line was removed 2026-09-26 (`DefaultEngine.ini:133-137`) and no `Set CVar [[r.MegaLights.EnableForProject…]]` line exists in the log. Only the *runtime* knobs are set (log:974-983). Turned **on** only by `ApplyGraphicsSettings` (cpp:1200) | none to use it; it is menu-owned | ✗ | ✓ | ✓ | ✓ |
| **Mega Geometry / CLAS** (RTXMegaGeometry) | **A** | Nanite — `r.Nanite.ProjectEnabled=True` (`DefaultEngine.ini:177`, log:728), `r.Nanite.Foliage=True` (`:297`, log:845) | enabled at boot | requires a **masked** material to get CLAS; opaque foliage does not exercise it | ✗ (SM6 gate) | ✓ | ✓ | ✓ |
| **NVIDIA Reflex** (latency) | **A** | **StreamlineReflex** plugin, `E:\GNight\Plugins\StreamlineReflex` v8.8.0-SL2.14.1. cvars `t.Streamline.Reflex.Enable` / `.Mode` (note the `t.` prefix) | **ON**, `Enable=1 Mode=1` (`DefaultEngine.ini:510-511`). Proof: log:2842 `lowLatencyAvailable=1`, log:2536 `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)` | none | runtime-gated | ✓ | ✓ | ✓ |
| **NVIDIA Image Scaling (NIS)** | **A** — *reclassified, see §2.7* | **`E:\GNight\Plugins\NIS` v8.8.0 exists and is loaded** (log:2388 plugin list) | plugin present, **no menu row, no cvar in any ini** | a `UPNISLibrary` call from the settings class | ✅ best Low candidate | ✓ | ✓ | ✓ |
| **Texture Streaming** (RTXTS) | **B** | `r.Streaming.PoolSize` (tier-owned, cpp:1333), `r.Streaming.LimitPoolSizeToVRAM` (cpp:1334) | set by tier at 0x03: Low 2048 / Med 3072 / High 4096 / Ultra 8192 / Ref 4096 MB. Boot-time = `[TextureQuality@3]`: pool **1000 MB**, `LimitPoolSizeToVRAM=0` (log:2942) | none | ✓ | ✓ | ✓ | ✓ |
| **NRD** | **B** | `r.PathTracing.Denoiser.Name` defaults to `"NNEDenoiser"` — *plugin-registered* name (`PathTracingSpatialTemporalDenoising.cpp:179-183`) | interface exists; **NRD itself is not compiled in** | author/port a denoiser plugin registering as `NRD` | ✗ | ✓ | ✓ | ✓ |
| **Nsight / Aftermath** | **A** | `r.GPUCrashDebugging` (`RHI.cpp:2065-2070`, **`ECVF_ReadOnly`**) + `r.D3D12.DRED` (`D3D12Adapter.cpp:157`) | `r.GPUCrashDebugging=True` (`DefaultEngine.ini:246`). **DRED absent from the ini entirely.** Both GPU-crash bundles carry `RHI.DRED=false` | add `r.D3D12.DRED=1`, or launch with `-gpucrashdebugging -dred` | n/a (tooling) | n/a | n/a | n/a |
| **DLSS SR** (SDK 310.9.1) | **A** — *reclassified* | **plugin installed**: `E:\GNight\Plugins\DLSS` v8.8.0-NGX310.9.1, `r.NGX.DLSS.Enable` / `.Preset` | `Enable=1` (ini:418), `Preset=12` (ini:428) at **[SystemSettings] 0x05**. log:2813 `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` | none | ✗ (no DLSS on GTX) | ✓ | ✓ | ✓ |
| **DLSS Ray Reconstruction** | **A** | ships *inside* the DLSS plugin; `r.NGX.DLSS.DenoiserMode` (`DLSSUpscaler.cpp:135`, 0=SR / 1=RR), `r.NGX.DLSSRR.Preset=6` (ini:433) | `DenoiserMode=1` (ini:435). log:2799 `DlssRRAvailable = 1`; log:2814 `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser` | none | ✗ | ✓ | ✓ | ✓ |
| **DLSS Frame Generation** | **A** (plugin) / **✗ hardware here** | `UStreamlineLibraryDLSSG::SetDLSSGMode` is the only control (no cvar for the mode) | plugin loaded; `r.Streamline.DLSSG.Enable=1` (ini:469). **Refused by hardware**: log:2527 `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)`; log:1595 `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` — `kFeatureDLSS_G` absent | none | ✗ | ✓ | ✓ | ✓ |
| **DLSS Multi Frame Generation** | **A** (plugin) / **✗ hardware here** | `r.Streamline.DLSSG.DynamicResolutionMode=0` (ini:480) | requested; ignored on hardware without MFG (ini:479) | none | ✗ | ✗ | ✗ | ✓ |
| **Collaborative Texture Filtering** | **C** | no UE 5.8 support; also hard-depends on DLSS | — | engine mod | ✗ | ✗ | ✗ | ✗ |
| **Hardware OMM** | **C** | **absent from UE 5.8** — see §2.8 | — | engine mod | ✗ | ✓ (RT) | ✓ | ✓ |
| **Streamline** | **A** (as a shipped plugin) | `E:\GNight\Plugins\StreamlineCore` v8.8.0-SL2.14.1, `sl` runtime inside the plugin | live: log:2846 `NVIDIA Streamline supported 1` | none | ✓ (CPU paths) | ✓ | ✓ | ✓ |
| **Neural Shading** / **NTC** / **NVIGI** / **RTXCR** | **C** | no UE 5.8 support at any level | — | engine mod | ✗ | ✗ | ✗ | ✗ |

**Tally of the previous revision (21 rows, A=7 · B=2 · C=12) is retired.** The movement is entirely DLSS: SR, RR,
FG and MFG moved **C → A** because the plugin arrived (`E:\GNight\Plugins`, `log:543`, `log:2750`), and NIS moved
**C → A** for the same reason. Nothing else changed class. The RTX-class components that were already **A** stayed
**A**; their *current values* changed and are restated above.

---

## 2. Per-component detail

### 2.1 Path Tracing (`A`, and deliberately off)

`r.PathTracing` — `Engine/Source/Runtime/Renderer/Private/PathTracing.cpp:7-9`:

```cpp
TEXT("r.PathTracing"),
1,
TEXT("Enables the path tracing renderer (to guard the compilation of path tracer specific material permutations)"),
ECVF_RenderThreadSafe | ECVF_ReadOnly
```

Three facts follow, and they are the whole story:

1. **The C++ default is `1`, not `0`.** The engine compiles the path tracer's material permutations by default.
   "Compiled-ready" and "off" are different states and the previous revision of this file conflated them.
2. **The project switches it off on purpose**, twice, and says so: `DefaultEngine.ini:174`
   (`r.PathTracing=False`, with the comment *"Path tracing stays OFF: the game is Lumen-lit, not path-traced"*)
   and `DefaultEngine.ini:340` in `[SystemSettings]`. Boot proof: **log:648** `Set CVar [[r.PathTracing:0]]`.
3. **`ECVF_ReadOnly` means no menu can ever turn it on.** `IConsoleManager`'s user-input path refuses a read-only
   cvar outright, and the settings class therefore does not write it at all
   (`GNGameUserSettings.cpp:1053-1055` and `:1179-1184` both document this; the class reports the boot truth
   through `IsPathTracingAvailable()` instead).

**Consequence for outcome #2:** "user-selectable Path Tracing" is **NOT achievable** on this engine build by a
settings row. The two legal paths are a boot-time source (`-PathTracing` command line, or flipping
`DefaultEngine.ini:174`/`:340` to `True`) or an engine change. That is an engine constraint, not a project gap,
and it should be stated as one.

Also relevant to the RTX Kit framing: UE's ReSTIR PT gather exists and is gated on **platform, not GPU
architecture** — `LumenReSTIRGather.cpp:273-277`:

```cpp
bool DoesPlatformSupportLumenReSTIRGather(EShaderPlatform Platform)
{
	// Prototype feature, don't want to spend time fixing other platforms until it matters
	return Platform == SP_PCD3D_SM6 && DoesPlatformSupportLumenGI(Platform);
}
```

and `UseReSTIRGather` (`LumenReSTIRGather.cpp:283-288`) additionally requires `IsRayTracingEnabled()`,
`Lumen::UseHardwareRayTracing(ViewFamily)` and `r.Lumen.FinalGatherMethod == 2`. **A 3070 satisfies every one of
these.** The project runs `FinalGatherMethod=1` (log:989), so the ReSTIR gather is compiled and reachable but off.
`UNVERIFIED`: its frame cost on this box. Settle with `r.Lumen.FinalGatherMethod 2` in a console + `stat unit`.

### 2.2 Lumen hardware ray tracing (`A`) — and the one live ini-precedence defect

All cvar names and defaults read from `LumenHardwareRayTracingCommon.cpp`:

```
16: TEXT("r.Lumen.HardwareRayTracing"),  default 1,  ECVF_Scalability | ECVF_RenderThreadSafe
19:   help: "Uses Hardware Ray Tracing for Lumen features, when available.\n"
20:         Lumen will fall back to Software Ray Tracing otherwise.\n"
32: TEXT("r.Lumen.HardwareRayTracing.LightingMode"),  default 0,  ECVF_RenderThreadSafe   <-- no Scalability flag
36:   help: "0 - Use Lumen Surface Cache for ray hit lighting..."
43: TEXT("r.Lumen.HardwareRayTracing.HitLighting.Allowed"),  default 1,  ECVF_RenderThreadSafe | ECVF_Scalability
50: HitLighting.DirectLighting  57: HitLighting.ShadowMode  68: HitLighting.Skylight
77: HitLighting.ReflectionCaptures  84: HitLighting.ForceOpaque  93: HitLighting.ShadowTranslucencyMode
104: ShaderExecutionReordering (default true)  111: Inline  118: PullbackBias  125: FarFieldBias
132: MaxIterations  141: AvoidSelfIntersections  152: MeshSectionVisibilityTest
```

**The two cvars behave differently and the difference decides a settings row:**

- `HitLighting.Allowed` carries `ECVF_Scalability`, so it **can** be tiered in `[GlobalIlluminationQuality@N]`.
  The project does: `DefaultScalability.ini:205` (@1 = 0), `:255` (@2 = 0), `:304` (@3 = 1), and @0 omits it.
  Applied at boot: **log:1024** `Set CVar [[r.Lumen.HardwareRayTracing.HitLighting.Allowed:1]]`.
- `LightingMode` carries **no** `ECVF_Scalability` flag, so it **cannot** go in an `sg.*` group —
  `ConfigUtilities.cpp:337-346` drops any scalability entry whose target cvar lacks the flag. It lives in
  `[/Script/Engine.RendererSettings]` at **`DefaultEngine.ini:128`**, which `URendererSettings` applies at
  **`ECVF_SetByProjectSetting` = 0x04**. The settings class writes it at `ECVF_SetByGameSetting` = **0x03**
  (`GNGameUserSettings.cpp:1068`). **0x03 < 0x04, so the menu loses — and this is not theoretical, it is the live
  refusal in the current log:**

  ```
  2526: LogConsoleManager: Warning: Setting the console variable 'r.Lumen.HardwareRayTracing.LightingMode'
        with 'SetByGameSetting' was ignored as it is lower priority than the previous 'SetByProjectSetting'.
        Value remains '0'
  ```

  **Verdict for this toggle: `SILENTLY IGNORED`, and the class's own read-back is the only thing that sees it** —
  `IConsoleManager` logs this refusal at VERBOSE only, so a normal log shows nothing. Note the value does not
  change the picture today (both the ini and the class want `0`), so this is a latent defect, not a visible one.
  It is the *same class* of defect that was just fixed for DLSS (log:2525) and the same fix applies: remove line
  128, or escalate the write.

### 2.3 MegaLights (`A`, OFF at boot)

`MegaLights/MegaLights.cpp` registers `r.MegaLights.EnableForProject` with **default `0`**, and its help string is
worth quoting because it constrains the whole feature: *"MegaLights requires Hardware Ray Tracing, and does not
support Directional Lights. Experimental feature."*

The project **removed** the ini line on 2026-09-26 (`DefaultEngine.ini:133-137`) because it was a 0x04 pin that
outranked the menu. Consequence, stated precisely: **MegaLights is off in a freshly booted editor.** The log
contains no `Set CVar [[r.MegaLights.EnableForProject…]]` line at all — only the *runtime* knobs that the
scalability groups set (`r.MegaLights.NumSamplesPerPixel:4` log:974, `DownsampleMode:2` log:975,
`ScreenTraces.Quality:1` log:976, `Volume.GridPixelSize:8` log:982, `Volume.GridSizeZ:128` log:983). Those are
meaningless while the master is 0.

It comes on when the settings class applies (`GNGameUserSettings.cpp:1200-1202`, writing
`EnableForProject`, `HardwareRayTracing` and `SoftwareRayTracing.Allow` together). **`UNVERIFIED`:** whether that
write actually landed, because a `Set()` from C++ produces no `LogConfig` line. Settle with
`SearchCVars r.MegaLights` in the editor console, or `r.MegaLights.EnableForProject` in the log after raising
`LogConsoleManager` verbosity.

### 2.4 Nanite / Mega Geometry (`A`)

`r.Nanite.ProjectEnabled=True` (`DefaultEngine.ini:177`; log:728), `r.Nanite.Foliage=True` (`:297`; log:845),
`bGenerateNaniteFallbackMeshes=True` (`:20`). Registered `ECVF_ReadOnly | ECVF_RenderThreadSafe`
(`RenderCore/Private/RenderUtils.cpp`, `GNaniteProjectEnabled`), so the ini is the only legal setter and no menu
row can disable it.

**Requirement, Epic's own string** (`Engine/Source/Runtime/Engine/Private/StaticMesh.cpp:8512`):
> "Shader Model 6 (SM6) is required to use Nanite assets. Please enable this in: Project Settings -> Platforms ->
> Windows -> D3D12 Targeted Shader Formats."

The project satisfies it (`DefaultEngine.ini:16-17`, `+D3D12TargetedShaderFormats=PCD3D_SM5` **and**
`PCD3D_SM6`; log:547 `Using Highest Feature Level of D3D12: SM6`).

**Hardware fact that matters for Mega Geometry specifically:** log:1247
`NVIDIA Ray Tracing Cluster Operations supported and enabled`. CLAS is the hardware feature behind Mega Geometry
and it is present on this 3070. Foliage still needs a **masked** material to generate a CLAS — opaque foliage
does not exercise the feature, and no foliage asset has been art-passed yet (`AGENTS.md` §3.1).

### 2.5 Texture Streaming (`B`)

`r.Streaming.PoolSize` is tier-owned in C++ at 0x03 (`GNGameUserSettings.cpp:1333`): Low 2048, Medium 3072,
High 4096, Ultra 8192, Reference 4096 MB. `r.Streaming.LimitPoolSizeToVRAM` is written alongside it (`:1334`).

⚠ **One real interaction, disclosed because it is a discrepancy and not a design:** `DefaultScalability.ini:602`
sets `r.Streaming.LimitPoolSizeToVRAM=0` in `[TextureQuality@3]`, and the class unconditionally writes
`r.Streaming.LimitPoolSizeToVRAM=1` at 0x03 (`cpp:1334`). 0x03 beats 0x02, so **any tier apply flips the VRAM clamp
back on for the High/Ultra tiers too.** Boot-time value is 0 (log:2942 `Texture pool size now 1000 MB` is the
`[TextureQuality@3]` pool). `UNVERIFIED` whether the clamp matters at 8 GB — settle by reading
`r.Streaming.LimitPoolSizeToVRAM` after a tier apply.

### 2.6 NRD (`B` for the interface, `C` for NRD itself)

`r.PathTracing.Denoiser.Name` defaults to `"NNEDomainDenoiser"`-style plugin-name semantics; the help text at
`PathTracingSpatialTemporalDenoising.cpp:180-183` says explicitly *"It is the corresponding name registered by a
denoiser plugin"*. So the engine exposes a **denoiser plugin interface**; NRD is not compiled in. Also note
`r.Lumen.Intersight` and `r.RayTracing.Denoiser`, both named in the original project brief, **do not exist in
UE 5.8** — do not write them into any ini.

### 2.7 NVIDIA Image Scaling — **reclassified `C` → `A`**

**`NOT A PROJECT ASSET — the previous revision's citation is void.** It quoted
`C:\ProgramData\NVIDIA Corporation\SDKs\RTX_Kit_2026.3_Windows\DLSS\NVIDIAImageScaling\README.md`. That path does
not exist: the kit is not installed. Any claim about what that README said cannot be used as project evidence.

**What is true instead, and it is better:** the official **NIS UE plugin is installed** —
`E:\GNight\Plugins\NIS`, `VersionName 8.8.0`, `EngineVersion 5.8.0` (read from `NIS.uplugin` this pass), and it is
in the engine's loaded-plugin list (log:2388: `…, DLSS, Streamline, DLSSMoviePipelineSupport,
StreamlineNGXCommon, StreamlineDLSSG, NIS, StreamlineReflex, StreamlineCore, StreamlineDeepDVC]`).

So the verdict is **`A` in the same sense DLSS is `A`: the plugin is present and its `UPNISLibrary` is callable.**
What is missing is not the technology but a control surface: no NIS cvar appears in any project ini, and
`GNGameUserSettings` has no NIS row. `UNVERIFIED`: the exact `UPNISLibrary` entry point, which is not read in this
pass. Settle by listing the plugin's public headers:
`Get-ChildItem E:\GNight\Plugins\NIS\Source -Recurse -Filter *.h`.

NIS remains the honest answer for the **Low tier**, because it needs neither RT cores nor Tensor Cores.

### 2.8 Hardware Omni Shadow Maps — **VERIFIED ABSENT** ⚠ (unchanged verdict, now un-citable as kit evidence)

The previous revision proved there is no OMM cvar, renderer integration or plugin in UE 5.8, and that verdict
stands on its own engine-source sweep. But its *hardware* and *memory* paragraphs were quoted from the kit's
`Opacity-MicroMap-SDK\docs\integration_guide.md`, which is not on this machine. **Those paragraphs are void.**
What can still be said from project evidence alone: OMM would need RT hardware, and this box has RT hardware
(log:1233 `D3D12 ray tracing tier 1.1`), so the software-emulation argument for pre-Ada is the only part of that
section that survives — and it is now `UNVERIFIED` with no local source. The component is out of scope either way.

### 2.9 MegaLights / NRD / Nsight — see §2.3, §2.6, §6.

### 2.10 RTX Texture Filtering / Collaborative Texture Filtering (`C`, doubly blocked)

`NOT A PROJECT ASSET` — the previous revision quoted `RTXTextureFiltering\README.md`, which is not on disk here.
The two-blocker conclusion (no UE 5.8 support, and a hard DLSS dependency) is retained as a **known property of the
kit's own documentation**, explicitly not as project evidence. `UNVERIFIED` from this box. **Verdict `C` stands**
because the engine-side absence is a fact this project established independently.

### 2.11 Neural Shading / NTC / NVIGI / RTXCR (`C`)

`NOT A PROJECT ASSET` for the kit-side claims. The engine-side conclusion survives: the previous revision scanned
every `.uplugin` in the engine and found no NTC / neural-shading / NVIGI / RTXCR plugin, and this pass's
`E:\GNight\Plugins` listing (DLSS, DLSSMoviePipelineSupport, NIS, Streamline, StreamlineCore, StreamlineDeepDVC,
StreamlineDLSSG, StreamlineNGXCommon, StreamlineReflex — nine, all NVIDIA UE integration) adds nothing.

---

## 3. What the RTX-class technologies are in UE 5.8.3, and which are available on this box

> **The RTX Kit is absent, so nothing below is claimed on its authority.** Each row cites the project's own ini,
> the project's own boot log, or the engine's own C++ registration site. The "RTX Kit equivalent" column is a
> *naming* aid only and carries no evidential weight.

Box facts used throughout (all from the 2026-09-27 09:33 session, `Saved/Logs/NightWithGrandpa.log`):

| Fact | Value | Log line |
|---|---|---|
| GPU | NVIDIA GeForce RTX 3070, `VendorId: 10de, DeviceId: 2488` | 552 |
| Feature level / SM | `12_2, shader model 6.7, binding tier 3, wave ops, atomic64` | 553 |
| RHI / feature level used | `Using Highest Feature Level of D3D12: SM6` | 547 |
| Dedicated VRAM | **8017 MB** (+ 16252 MB shared) | 554 |
| Driver | **617.14** (internal 32.0.16.1714), dated 9-17-2026 | 555-556 |
| Streamline GPU arch | `m_gpuArch = 0x170` (Ampere) | 1557, 1574 |
| DXR | `D3D12 ray tracing tier 1.1 and bindless resources are supported` | 1233 |
| RT clusters (CLAS) | `NVIDIA Ray Tracing Cluster Operations supported and enabled` | 1247 |
| Extended RT PSO | `NVIDIA Extended ray tracing pipeline state applied.` | 1249 |
| SER | `NVIDIA Shader Execution Reordering NOT supported!` | 1246 |
| LSS | `LSS not supported on this device.` | 1248 |
| Texture pool at boot | `4566 MB (70% of 6524 MB)` | 1250 |
| Texture pool after scalability | `Texture pool size now 1000 MB` | 2942 |

### 3.1 Per-technology truth table

| Technology | What it is in UE 5.8.3 | Project state (ini + log) | Hardware | Verdict |
|---|---|---|---|---|
| **Hardware Ray Tracing master** | `r.RayTracing`, `ECVF_ReadOnly`, **C++ default 0** (`DeferredShadingRenderer.cpp`); turned on dynamically when `r.RayTracing.EnableOnDemand=1` | **ON.** `DefaultEngine.ini:166` `r.RayTracing=True`; log:723 `Set CVar [[r.RayTracing:1]]`; device profile also pins `+CVars=r.RayTracing=1` (`DefaultDeviceProfiles.ini:184`). log:1314-1315 `Ray tracing is enabled (dynamic). Reason: r.RayTracing=1 and r.RayTracing.EnableOnDemand=1.` / `Ray tracing shaders are enabled.` | ✓ tier 1.1 | **LIVE** |
| **Lumen HW-RT** | `r.Lumen.HardwareRayTracing`, **C++ default 1** (`LumenHardwareRayTracingCommon.cpp:16-29`) | master in **no** ini (removed 2026-09-26, `DefaultEngine.ini:116-125`) → at default 1. `HitLighting.Allowed=1` (log:1024). `LightingMode=0` (ini:128, log:717) | ✓ | **LIVE**, but `LightingMode` is ini-pinned (§2.2) |
| **Lumen hit-lighting mode** | `LightingMode` 0 = surface cache, 1 = full material at hit, 2 = reflections only | `0` everywhere (ini:128, cpp:1068/1075). C++ default is also 0 | ✓ | **WORKS BY ACCIDENT** — the menu write is refused (log:2526) but both sides want 0 |
| **Nanite** | `r.Nanite.ProjectEnabled`, `ECVF_ReadOnly` | **ON**, `DefaultEngine.ini:177`, log:728. Foliage `DefaultEngine.ini:297`, log:845 | ✓ SM6.7 | **LIVE** |
| **Virtual Shadow Maps** | `r.Shadow.Virtual.Enable`, **C++ default 0** (`VirtualShadowMapArray.cpp`) | master in **no** ini (removed, `DefaultEngine.ini:139-150`) → at default **0**, i.e. **VSM is OFF at boot**. The *page budget* is set: log:964 `r.Shadow.Virtual.MaxPhysicalPages:4096`, SMRT 8/4 rays (log:969-972) | ✓ | **INERT UNTIL THE CLASS TURNS IT ON** — the 4096-page budget costs nothing while VSM is off, and 4096 is the `@3` budget, not the Reference tier's 2048 (§3.2) |
| **RT shadows** | `r.RayTracing.Shadows`, **C++ default 0** (`LightRendering.cpp`) | master in **no** ini (removed) → default **0**. `rt_evidence.md:80` recorded it as live `1` on 2026-09-15 — **that was before the 2026-09-26 removal and no longer holds** | ✓ | **OFF at boot**, menu-owned |
| **MegaLights** | `r.MegaLights.EnableForProject`, **C++ default 0** (`MegaLights.cpp`); *"requires Hardware Ray Tracing, and does not support Directional Lights"* | **OFF at boot** (ini line removed 26.09; no `Set CVar` line in the log) | ✓ HW, but **no directional lights** — a rain-sky is a directional light | **OFF**, and the directional-light exclusion is a real constraint on this project's key light |
| **Path Tracing** | `r.PathTracing`, `ECVF_ReadOnly`, **C++ default 1** | **OFF, deliberately** — `DefaultEngine.ini:174` and `:340`; log:648 | ✓ | **OFF by decision, not by limitation** |
| **Lumen ReSTIR gather** | `r.Lumen.FinalGatherMethod=2`, platform-gated (`LumenReSTIRGather.cpp:273-277`) | value is **1** = Screen Probe Gather (log:989) | ✓ | **REACHABLE, NOT REQUESTED** |
| **DLSS SR** | plugin, `r.NGX.DLSS.Enable` / `.Preset` | **ON**, ini:418/428; log:2813 `DLSS-SR=1 DLSS-RR=1`; log:2798 `DlssAvailable = 1`; min driver 470.0 (log:2796) | ✓ | **LIVE** |
| **DLSS RR** | plugin, `r.NGX.DLSS.DenoiserMode=1`, `r.NGX.DLSSRR.Preset=6` | **ON**, ini:435/433; log:2799 `DlssRRAvailable = 1`; **log:2814 `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser`** — the denoiser is actually swapped, not just enabled | ✓ | **LIVE** |
| **DLSS FG** | no cvar; `UStreamlineLibraryDLSSG::SetDLSSGMode` | requested (`ini:469`) | ✗ **refused**: log:2527 `eErrorNoSupportedAdapterFound`; log:1531 `snippet is using newer GPU arch 190 > 170`; log:1589 swapchain provider skipped | **UNAVAILABLE HERE** |
| **DLSS MFG** | `r.Streamline.DLSSG.DynamicResolutionMode` | requested 0 (ini:480) | ✗ (no MFG on Ampere; log:2527) | **UNAVAILABLE HERE** |
| **Reflex** | `StreamlineReflex`, `t.Streamline.Reflex.*` | **ON**, `Enable=1 Mode=1` (ini:510-511) | ✓ | **LIVE** |
| **DeepDVC** | `StreamlineDeepDVC` plugin, loaded | no cvar written by the project | ✓ (log:2545) | **LOADED, UNCONFIGURED** |
| **Frame Generation (engine-side)** | none — this is DLSS FG | — | ✗ | **UNAVAILABLE HERE** |

### 3.2 ⚠ The boot configuration is sg level 3, not the Reference tier's level 2

This is the single largest discrepancy found in this pass and it invalidates part of the tier narrative.

`DefaultDeviceProfiles.ini:424-434` states, for the REFERENCE tier (this dev box): *"sg.* level 2 across the board"*,
*"texture pool 800 MB"*, *"Lumen surface cache atlas 3584"*, *"VSM page pool 2048"* and *"Lumen HW RT hit
lighting OFF (r.Lumen.HardwareRayTracing.HitLighting.Allowed=0)"*.

**The log says every one of those is the `@3` value:**

```
934:  LogConfig: Applying CVar settings from Section [ViewDistanceQuality@3]
937:  LogConfig: Applying CVar settings from Section [AntiAliasingQuality@3]
947:  LogConfig: Applying CVar settings from Section [ShadowQuality@3]
984:  LogConfig: Applying CVar settings from Section [GlobalIlluminationQuality@3]
1029: LogConfig: Applying CVar settings from Section [ReflectionQuality@3]
1040: LogConfig: Applying CVar settings from Section [PostProcessQuality@3]
1075: LogConfig: Applying CVar settings from Section [TextureQuality@3]
1085: LogConfig: Applying CVar settings from Section [EffectsQuality@3]
1119: LogConfig: Applying CVar settings from Section [FoliageQuality@3]
1123: LogConfig: Applying CVar settings from Section [ShadingQuality@3]
1128: LogConfig: Applying CVar settings from Section [LandscapeQuality@3]
```

and the individual values match `@3` (`DefaultScalability.ini:261-308`), not `@2` (`:211-259`):

| CVar | Boot value | `@3` (`:261-308`) | `@2` (`:211-259`) |
|---|---|---|---|
| `r.Lumen.HardwareRayTracing.HitLighting.Allowed` | **1** (log:1024) | 1 (`:304`) | **0** (`:255`) |
| `r.LumenScene.SurfaceCache.AtlasSize` | **4096** (log:990) | 4096 (`:271`) | 3584 |
| `r.RayTracing.Scene.BuildMode` | **1** (log:1025) | 1 (`:305`) | **0** (`:256`) |
| `r.Lumen.TranslucencyVolume.TraceFromVolume` | **1** (log:1017) | 1 (`:298`) | 0 (`:249`) |
| `r.Lumen.ScreenProbeGather.RadianceCache.ProbeResolution` | **32** (log:1000) | 32 (`:281`) | 16 |
| `r.Shadow.Virtual.MaxPhysicalPages` | **4096** (log:964) | 4096 | 2048 |
| `r.Streaming.PoolSize` | **1000** (log:2942) | 1000 (`:603`) | 800 (`:588`) |

**What this means, stated exactly:** the 3070 dev box is currently running the **High/Ultra preset**, which is the
tier documented for a **5070 and a 5080**. Two consequences:

1. **"Lumen HW RT hit lighting is OFF on the Reference tier" is false for the running configuration.** It is ON
   (log:1024), and the doc's parenthetical *"the first thing to re-enable if the 3070 proves it has headroom"* has
   already been re-enabled by the boot, without that measurement.
2. **No frame-time measurement taken on this box can be attributed to the Reference tier**, because the tier was
   never in force. The 17-hour soak in `rt_evidence.md:73` is a soak of *level 3*, not of level 2.

`UNVERIFIED` — what selects level 3. `[WindowsEditor_D3D12 DeviceProfile]` (`DefaultDeviceProfiles.ini:363-366`)
adds no scalability level; the level is chosen by GPU auto-detect against
`PerfIndexThresholds_GlobalIlluminationQuality="GPU 18 42 115"` (`:112`) or by a saved level in
`GameUserSettings.ini`. Settle with `Get-Content "E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini" |
Select-String -Pattern 'sg\.|Scalability'`, and cross-read with
`GetAppliedScalabilityLevel()` in the settings class (`GNGameUserSettings.h:524-525`).

### 3.3 What the previous revision of §3 claimed, and why it is retracted

| Previous claim | Status | The disproof |
|---|---|---|
| "§3.4 Definitive: DLSS (SR, RR, FG, MFG) is NOT obtainable in this project today by any free route" | **RETRACTED** | `E:\GNight\Plugins\DLSS` v8.8.0-NGX310.9.1 on disk; log:543 `Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1`; log:2813 `DLSS-SR=1 DLSS-RR=1` |
| "§3.3 Four dead cvars are sitting in the project's `DefaultEngine.ini` right now" | **RETRACTED** | All four lines were replaced. Present ini: `r.NGX.DLSS.Enable=1` (`:418`), `r.NGX.DLSS.Preset=12` (`:428`), `r.NGX.DLSSRR.Preset=6` (`:433`), `r.NGX.DLSS.DenoiserMode=1` (`:435`). Live log:2813 + log:2814 |
| "`deferred - dummy variable created` ⇒ the cvar does not exist in the engine" | **RETRACTED as a rule** | It means *not yet registered when the ini was parsed*; the value transfers on registration. Positive counter-example in the same log: `t.Streamline.Reflex.Enable` is written at `ini:510` and logs `deferred` (log:659-660), yet Reflex is demonstrably live (log:2842). The correct method is `SearchCVars` in the editor console |
| "`r.PathTracing=True` at line 102 and `False` at line 243 — contradictory duplicate, last one wins" | **SUPERSEDED** | The file was rewritten. Both current lines say `False` (`:174`, `:340`), with an explicit comment at `:169-173` explaining that the two sections are reconciled and path tracing is off on purpose. The C++ default is `1` (`PathTracing.cpp:8`), which is the fact that actually matters |
| "`r.MegaLights.EnableForProject=True` (L95) ✅ already done" | **SUPERSEDED** | The line was **removed** 2026-09-26 as a 0x04 pin (`DefaultEngine.ini:133-137`). MegaLights is now off at boot (§2.3) |
| "NIK: no `r.NIS*` cvar, no UE 5.8 support, verdict C" | **SUPERSEDED** | `E:\GNight\Plugins\NIS` v8.8.0 is installed and loaded (log:2388) (§2.7) |

**What did *not* change:** the Reflex-plugin source analysis (`Engine/Plugins/Runtime/Nvidia/Reflex` exposes latency
+ tick-rate handling only, no frame generation, no NIS, no CTF) is a fact about the *engine's* plugin and remains
true. What changed is which Reflex ships: the Epic plugin is no longer referenced by the `.uproject` (see
`DefaultEngine.ini:481-489`), and Reflex is single-sourced through `StreamlineReflex` instead — log:2842 proves that
one is live.

### 3.4 DLSS specifics that must not be misread

- **`DLSS-SR=1` in the log does not mean upscaling is engaged.** In DLSS 4.5 there is no cvar that selects a
  quality *mode*; the plugin derives it from the render-resolution fraction
  (`DLSSUpscalerModularFeature.cpp:265-278`, `DLSSUpscaler.cpp:1284-1343`, `GetAutoQualityModeFromPixels` at
  `:1356-1372`). The log's own mode table shows the plugin's supported fractions (log:2801-2812:
  mode −2 = 0.3330, −1 = 0.5000, 0 = 0.5800, 1 = 0.6670, 2 unsupported, 3 = 1.0000) — at `r.ScreenPercentage.Default=100`
  (`DefaultEngine.ini:208`) the honest reading is **DLAA at native resolution, not Super Resolution.**
- **`r.NGX.DLSS.Preset` selects the neural model, not the mode** (`DLSSUpscaler.cpp:409-413`): a non-zero value
  overrides the per-mode default. The project ships `Preset=12` (L = Ultra Performance model, ini:423-428).
- **RR is live, and it is live against a real denoiser:** log:2814
  `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser`. That is the strongest single line in the log for
  "DLSS RR is actually running", and it is stronger than the capability line.

### 3.5 Reflex specifics

- The project does **not** use the Epic `Reflex` plugin. `DefaultEngine.ini:481-489` records that it was removed
  from the `.uproject` because it warned it was *"incompatible with the Reflex implementation provided by this
  Streamline UE plugin"*, and that `r.Streamline.UnregisterReflexPlugin=0` (ini:489) is therefore inert.
- The cvars are **`t.`**-prefixed, not `r.`: `t.Streamline.Reflex.Enable` / `.Mode` (ini:501-511). Every project
  document that says `r.Streamline.Reflex.Enable` names a cvar that does not exist in this install.
- **Reflex is on and working:** log:2536 `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)`,
  log:2842 `lowLatencyAvailable=1`, log:2843 `flashIndicatorDriverControlled=1`, log:2832/2844 hooks registered
  and left, log:1596 `LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)`.
- **Frame generation is a different feature and is refused by this hardware**, which is why `LoadedFeatures`
  contains no `kFeatureDLSS_G` (log:1595-1596) even though `r.Streamline.DLSSG.Enable=1` is requested
  (ini:469). This is the documented graceful path, not a fault.

### 3.6 Correction provenance for the retraction

The previous revision reached "DLSS is unobtainable" from three inputs, all of which were **log reads**:

1. `deferred - dummy variable created` on the `r.NGX.*` lines — which does not mean the cvar is dead (§3.3).
2. A `grep` of `Engine\Plugins` finding no DLSS — which missed `E:\GNight\Plugins`, a **project-level** plugin
   directory outside the engine install.
3. A login-gate check on `developer.nvidia.com/dlss-plugin` — which is true of a *download page* and says nothing
   about a plugin that is already installed.

The lesson generalises and belongs in this file: **`Set CVar` is written only when a value changes**
(`ConfigUtilities.cpp:388`), so the absence of a `Set CVar` line proves nothing in either direction. The only
instrument that establishes a cvar's live value and `SetBy` priority is `SearchCVars` in the editor console.

---

## 4. User-selectable settings, mapped to reality

> The class is `UGNGameUserSettings` (`Source/GrandpaNight/GNGameUserSettings.h` / `.cpp`). One writer,
> `SetGNCVarInt` (`.cpp:482-484`), defaulting to `ECVF_SetByGameSetting` = **0x03**, with a read-back after every
> write and a `GNNoteUnapplied` record when the read-back disagrees. That read-back is the only reason the DLSS
> precedence bug was ever found (log:2525).

### 4.1 The precedence ladder, from the log and the source

| Priority | Value | Source | Who in this project uses it |
|---|---|---|---|
| Device profile | `0x07` | `DefaultDeviceProfiles.ini` `+CVars=` | `r.RayTracing=1` (`:184`), `r.Nanite.ProjectEnabled=1` (`:265`), `r.AntiAliasingMethod=4` (`:296`) |
| `[SystemSettings]` | `0x05` | `SystemSettings.cpp:80` | the whole DLSS/PathTracing/Reflex block (ini:323-511) |
| `URendererSettings` property | `0x04` | `URendererSettings` apply | **the one remaining pin: `r.Lumen.HardwareRayTracing.LightingMode` (ini:128)** |
| `ECVF_SetByCode` | `0x0E` | `IConsoleManager.h:766` | the DLSS escalation the class performs once the player owns the surface |
| Game setting (the menu) | `0x03` | `GameUserSettings.cpp:439/529/810` | everything `SetGNCVarInt` writes by default |
| Scalability `sg.*` | `0x02` | `ConfigUtilities.cpp:337-346` | all of `DefaultScalability.ini`; **dropped entirely if the target cvar lacks `ECVF_Scalability`** |

**Order is by *strength*, and 0x0E is stronger than 0x05.** That is why the DLSS fix is an escalation rather than a
deletion, and it is stated in the ini at `DefaultEngine.ini:361-410` with the full argument.

### 4.2 Per-toggle verdict table

"Off" column = the value that genuinely disables the feature. **Off value is the one thing most likely to be got
wrong, so it is sourced individually.**

| Toggle (class API) | Real cvar(s) written | Source of the write | "Off" value | Player can change it? | ini outranks it? | **VERDICT** |
|---|---|---|---|---|---|---|
| `SetGIMode(LumenSW)` | `r.DynamicGlobalIlluminationMethod=1`, `r.Lumen.HardwareRayTracing=0`, `r.Lumen.TraceMeshSDFs.Allow=1` | `.cpp:1060-1062` | `r.Lumen.HardwareRayTracing=0` | **yes** | **no** — all three are out of every ini and the scalability rung is 0x02 | **WORKS** |
| `SetGIMode(LumenHW)` | as above + `r.Lumen.HardwareRayTracing=1` | `.cpp:1066-1069` | — | **yes** | `no` for the master (`ini:116-125` removed) | **WORKS** |
| (that same call, `LightingMode`) | `r.Lumen.HardwareRayTracing.LightingMode=0` | `.cpp:1068` | `0` is the *lowest-cost* mode, not "off" | attempted | **YES — `ini:128` at 0x04** | **SILENTLY IGNORED** — proven, log:2526 |
| `SetGIMode(PathTracing)` | three Lumen cvars only; `r.PathTracing` is **not written** | `.cpp:1073-1084` | — | **no** | n/a | **NOT IMPLEMENTED** — `r.PathTracing` is `ECVF_ReadOnly` (`PathTracing.cpp:8`); the class reports the boot truth via `IsPathTracingAvailable()` (`.h:379-400`). Boot value is 0 (log:648) |
| `SetReflectionsMode(ScreenSpace)` | `r.ReflectionMethod=2`, `r.Lumen.Reflections.Allow=0`, `r.Lumen.Reflections.HardwareRayTracing=0` | `.cpp:1096-1098` | `ReflectionMethod` **2 = SSGI**, not 0 — `0` is None (`.cpp:1089`, `IndirectLightRendering.cpp:100-103`) | **yes** | **no** (`ini:86-99` removed these) | **WORKS** |
| `SetReflectionsMode(Lumen)` | `r.ReflectionMethod=1`, `Allow=1`, `HWRT=0` | `.cpp:1102-1104` | — | **yes** | `no` (`Allow` sits in `sg.*` at 0x02, log:1032) | **WORKS** |
| `SetReflectionsMode(RayTraced)` | `r.ReflectionMethod=1`, `Allow=1`, `r.Lumen.Reflections.HardwareRayTracing=1` | `.cpp:1108-1110` | — | **yes** | **no** — this cvar is in **no** ini and in **no** `sg.*` group; C++ default is already **1** (`LumenReflectionHardwareRayTracing.cpp:24-29`) | **WORKS** (default value coincides with the "on" value) |
| `SetShadowsMode(CSM)` | `r.Shadow.Virtual.Enable=0`, `r.RayTracing.Shadows=0` | `.cpp:1129-1130` | `0` for both (both C++ defaults are `0`) | **yes** | **no** | **WORKS** |
| `SetShadowsMode(VSM)` | `r.Shadow.Virtual.Enable=1`, `r.RayTracing.Shadows=0` | `.cpp:1134-1135` | — | **yes** | **no** | **WORKS** |
| `SetShadowsMode(RayTraced)` | `r.Shadow.Virtual.Enable=0`, `r.RayTracing.Shadows=1` | `.cpp:1139-1140` | — | **yes** | **no** | **WORKS** |
| — | *(the two shadows cvars' ini state)* | `DefaultEngine.ini:139-150`; **`DefaultScalability.ini` contains neither** | — | — | — | ⚠ **Doc defect:** `DefaultDeviceProfiles.ini:278-280` claims *"r.Shadow.Virtual.Enable is in the [ShadowQuality@N] groups (0x02)"*. A full grep of `DefaultScalability.ini` for `Shadow\.Virtual\.Enable\|RayTracing\.Shadows` returns **zero** matches. The comment is false; the *conclusion* it supports (0x03 has no competitor) happens to be right for a stronger reason |
| `SetAAMode(TSR)` | `r.AntiAliasingMethod=4`; DLSS off is `r.NGX.DLSS.Enable=0` | `.cpp:861`, `:1033` | `r.NGX.DLSS.Enable=0` — **this, not `r.AntiAliasingMethod`, is the DLSS switch** | **yes, with escalation** | `r.AntiAliasingMethod` is at `ini:204` (0x04) **and** `ini:324` (0x05) | **WORKS** once the class escalates to `0x0E` (`bGNDLSSSurfaceOwned`, `.cpp:1280-1281` and `SetAAMode`) |
| `SetAAMode(DLSS*)` (6 rows) | `r.NGX.DLSS.Enable=1`, `r.NGX.DLSS.Preset=0` | `.cpp:865`, `:884`, cvar names `.cpp:367-369` | `Preset=0` = model chosen per mode, not "off" | **yes, with escalation** | **YES at boot** — `ini:418/428` at 0x05; **proven refused at 0x03, log:2525** | **WORKS after the 2026-09-27 fix**; at boot the ini still owns it, by design (`ini:361-410`) |
| `SetRayReconstruction(bool)` | `r.NGX.DLSS.DenoiserMode` 0 = SR / 1 = RR | `.cpp:1173`; registration `DLSSUpscaler.cpp:135-141` | **`0`** — not `r.Streamline.DLSSRR.Enable`, which does not exist | **yes, gated** — only writes when `bGNDLSSSurfaceOwned` and `IsRayReconstructionAvailable()` (`.cpp:1164-1168`) | 0x05 at boot | **WORKS after the fix** |
| `SetQualityTier(...)` | `SetOverallScalabilityLevel()` + `r.MegaLights.EnableForProject`, `r.MegaLights.SoftwareRayTracing.Allow`, `r.Streaming.PoolSize`, `r.Streaming.LimitPoolSizeToVRAM` | `.cpp:1230-1334` | — | **yes** | 0x02 only, so 0x03 wins | **WORKS** — with two disclosed side effects: it flips `LimitPoolSizeToVRAM` back to 1 (§2.5) and the `sg.*` read-back is verified (`.cpp:1245-1252`) |
| `SetFrameGenMode(...)` | no cvar; `UStreamlineLibraryDLSSG::SetDLSSGMode` writes `r.Streamline.DLSSG.*` itself | `.cpp:1654` | `EStreamlineDLSSGMode::Off` | **yes** | **not affected** — the plugin uses `SetWithCurrentPriority`, so the write inherits the ini's 0x05 and wins (`ini:459-468`) | **WORKS**, and on this box the only legal result is **Off** (log:2527) |
| HDR wrappers | parent `UGameUserSettings` fields, no cvars | `.h:547-620` | `bUseHDRDisplayOutput=0` | **yes** | n/a | **WORKS mechanically; USELESS here** — both panels report no HDR (`AGENTS.md` §2.6), and `bUseHDRDisplayOutput=False` at boot |
| `SetMasterLoudnessDb(float)` | no cvar — `FAudioDevice::SetTransientPrimaryVolume` | `.h:721-722` | −60 dB = mute | **yes** | n/a | **WORKS** (log:2554) |
| RT master (`r.RayTracing`) | **not written** by the class | `.cpp:1177-1193` | — | **no** | n/a | **NOT IMPLEMENTED**, by design: `ECVF_ReadOnly`. The menu greys the row |
| Nanite master | **not written** | `.cpp:1257-1265` | — | **no** | n/a | **NOT IMPLEMENTED**, by design: `ECVF_ReadOnly` |
| FSR rows (3) | `r.FidelityFX.FSR3Quality` / `.FSRQuality` / `r.FSROptixQuality` | `.cpp:401` (all three absent on this box) | — | **no** | n/a | **NOT IMPLEMENTED** — `IsFSRAvailable()` returns false; there is no FSR plugin in the engine or the project |

**Scoreboard: 14 rows WORK, 1 SILENTLY IGNORED (`LightingMode`), 4 NOT IMPLEMENTED (three of them deliberately so —
read-only cvars).** The single live defect is `r.Lumen.HardwareRayTracing.LightingMode` at `DefaultEngine.ini:128`,
and it is the same shape as the DLSS one that was fixed yesterday.

### 4.3 Why "SILENTLY IGNORED" is the right word, and not "BROKEN"

`IConsoleManager` logs a refusal whose incumbent is a hand-edited ini **at VERBOSE only**
(`ConsoleManager.cpp:293-297`). The 2026-09-27 log proves both halves of this in adjacent lines: the
`r.NGX.DLSS.Preset` refusal is *visible* only because the settings class's own read-back printed its own message
(log:2525), while the `LightingMode` refusal is a `LogConsoleManager: Warning` (log:2526) that appears solely
because the console manager happened to log it. Neither is a fatal error, neither is a crash, and neither stops a
build. **A player toggling this row would see the menu state change and the frame not change.**

### 4.4 Two "off" values that are commonly got wrong, restated

| Feature | Wrong "off" | Correct "off" | Source |
|---|---|---|---|
| DLSS | `r.AntiAliasingMethod=0` | `r.NGX.DLSS.Enable=0` — `r.AntiAliasingMethod` must stay **4 (TSR)**, because the plugin puts TSR on the view and takes the upscaling slot (`DLSSUpscalerModularFeature.cpp:300-302`, *"The TSR is required for the DLSS"*) | `ini:344-347`; log:2813 |
| DLSS RR | `r.Streamline.DLSSRR.Enable=0` | `r.NGX.DLSS.DenoiserMode=0` | `DLSSUpscaler.cpp:135-141`; `.cpp:1147-1152` |
| Screen-space reflections | `r.ReflectionMethod=0` | **`2`** — `0` is None | `IndirectLightRendering.cpp:100-103`; `.cpp:1089-1091` |

---

## 5. The Lumen software fallback, and the Low-tier floor

### 5.1 What "software fallback" can actually mean in 5.8.3 — and which one is true

Three readings were possible. Only one is supported by the source.

| Reading | Verdict | Source |
|---|---|---|
| **(a) A reduced Lumen configuration** (lower atlas, fewer probes) | **True, and it is the tiering already in place** | `DefaultScalability.ini:162-308` — four Lumen configurations from "Lumen fully off" (`@0`, `:169` `r.Lumen.DiffuseIndirect.Allow=0`) to SPG-16 with a 4096 atlas and HW-RT hit lighting (`@3`, `:269-304`) |
| **(b) Genuine Lumen via the software ray tracer** | **True, and this is the engine's own definition of the fallback** | `LumenHardwareRayTracingCommon.cpp:19-20`, verbatim: *"Lumen will fall back to Software Ray Tracing otherwise."* |
| **(c) Ray Tracing off with only Lumen's screen-space trace** | **NOT what the engine does.** Turning RT off does not remove Lumen; it moves Lumen onto the software path | same source. `IndirectLightRendering.cpp:95` states the precondition explicitly: *"1 - Lumen. Use Lumen Global Illumination for all lights… **Requires 'Generate Mesh Distance Fields' enabled for Software Ray Tracing** and 'Support Hardware Ray Tracing' enabled for Hardware Ray Tracing."* |

**Therefore: "Lumen software fallback" in UE 5.8.3 = (b), i.e. Lumen stays the GI method and only its *tracing
backend* changes.** The project satisfies the stated precondition: `r.GenerateMeshDistanceFields=True`
(`DefaultEngine.ini:175`) and `r.DistanceFields.DefaultVoxelDensity=0.2` (`:176`).

The software path has its own quality knob, and the class uses it correctly:
`r.Lumen.TraceMeshSDFs.Allow` (`LumenDiffuseIndirect.cpp:107-111`, `ECVF_Scalability`), help text *"Whether Lumen
should trace against Mesh Signed Distance fields. When enabled, Lumen's Software Tracing will be more accurate, but
scenes with high instance density (overlapping meshes) will have high tracing costs."* The class writes it to 1 for
both `LumenSW` and `LumenHW` (`.cpp:1062`, `:1069`) and 0 only for the PathTracing row (`:1078`) — defensible for
software tracing, and note the instance-density warning for a park full of overlapping foliage.

**The final-gather method is the other half of the fallback and it is engine-owned, not menu-owned:**
`r.Lumen.FinalGatherMethod` (`Lumen.cpp:55-60`, default **1**), where *"0 - Irradiance Field Gather… Faster but
lower quality GI. Targeted at mid range PC and Switch 2"* and *"1 - Screen Probe Gather… Higher quality GI"*. The
project maps Medium → 0 and High/Ultra/Reference → 1 (`DefaultScalability.ini:181` @1, `:221` @2, `:270` @3). The
boot value is **1** (log:989).

### 5.2 ⚠ What the project can honestly claim today, on this 3070

| Claim | Honest? | Evidence |
|---|---|---|
| "Lumen has a software fallback in UE 5.8.3" | **YES** | `LumenHardwareRayTracingCommon.cpp:19-20`, quoted above |
| "Our software fallback is reachable and its precondition is met" | **YES** | `r.GenerateMeshDistanceFields=True` (`ini:175`); the class writes `r.Lumen.HardwareRayTracing=0` for `LumenSW` (`.cpp:1061`) with no ini pin (§4.2) |
| "The fallback has been *measured* on this box" | **NO — `UNVERIFIED`** | No log line and no capture in this repo records a `LumenSW` frame. The 2026-09-15 `SearchCVars` table (`rt_evidence.md:82`) records `r.Lumen.HardwareRayTracing=1`, i.e. the HW path. Settle with `r.Lumen.HardwareRayTracing 0` + `stat unit` in PIE, and a `CaptureViewport` pair |
| "RT off ⇒ no GI" | **NO — false** | Setting `r.RayTracing=0` or `r.Lumen.HardwareRayTracing=0` leaves Lumen running on software tracing. Only `r.DynamicGlobalIlluminationMethod=0` removes dynamic GI — which is exactly what the **Low** tier does (`.cpp:1272`) |
| "Lumen HW-RT hit lighting is off on this box" | **NO — false at boot** | log:1024 `HitLighting.Allowed:1`, because the box runs `@3` (§3.2) |

### 5.3 The hardware floor for the Low tier (GTX 1080) — retained, verdict unchanged

The engine's own statement, `Engine/Config/BaseHardware.ini:40-62` (the only hardware file in the install):

```ini
[GPU_NVIDIA Windows]
; Turing and newer - Suggest 591.86 … Require 552.44 (May 2024) for D3D12 …
+DriverDenyList=(DriverVersion="<552.44", AdapterGeneration=">=352" Reason="...", RHI="D3D12")
; Maxwell/Pascal/Volta (Out of support) - Latest available driver version is 582.28 …
+SuggestedDriverList=(DriverVersion="582.28", AdapterGeneration="272")
```

1. **`AdapterGeneration=">=352"` is the D3D12 guarantee line, and 352 is Turing (RTX 20-series).** Pascal sits below
   it, so the GTX 1080 is **outside UE 5.8's D3D12 support floor.** D3D12 may still work; it is not supported.
2. **Pascal is explicitly "Out of support"** and needs driver **582.28+**; below that UE deny-lists it.

| Feature | Low tier | Evidence |
|---|---|---|
| Hardware RT / DXR | ✗ | No RT cores; UE gates DXR from Turing up (`BaseHardware.ini:44`) |
| Nanite / Mega Geometry | ✗ | `StaticMesh.cpp:8512`: *"Shader Model 6 (SM6) is required to use Nanite assets."* |
| Lumen (any mode) | ✗ at `@0` | `DefaultScalability.ini:169-170` sets `r.Lumen.DiffuseIndirect.Allow=0` and `r.RayTracing.Scene.BuildMode=0` — `@0` turns Lumen **off entirely**, which is the *reduced* fallback (a), not the software tracer (b) |
| Virtual Shadow Maps | ✗ | VSM master is not in any `sg.*` group; `@0` only sets `r.Shadow.Virtual.MaxPhysicalPages=256`, which is inert with the master at 0 |
| Substrate | ✗ | `DataDrivenPlatformInfo.ini:36-49` (SM5 path); project has `r.Substrate=True` globally (`ini:262`) with no per-tier switch |
| DLSS (SR/RR/FG/MFG) | ✗ | NVIDIA's matrix lists no GTX column; on this box DLSS already needs an RTX-class device for RT cores |
| FSR | ✗ | No FSR plugin and no `r.FidelityFX.*` cvar anywhere in this engine build |
| OMM / CTF | ✗ | need DXR, and need the RTX Kit, which is absent |

**Substitutions:** TSR (`r.AntiAliasingMethod=4`, `ini:204`/`:324`, documented at `SceneView.cpp:236-246`), CSM
(`@0`: 512, one cascade), no GI/reflection reconstruction, and **NIS as the optional scale-quality pass** — now
reachable because the plugin exists (§2.7). The class already coerces VSM → CSM on Low
(`.cpp:1120-1125`) and switches GI off entirely (`.cpp:1272`).

**The honest Low-tier answer:** SM5 deferred, one shadow cascade at 512, no dynamic GI, TSR. **The Low tier needs
its own renderer path; it is not "the same game at lower quality."** Because `GNGameUserSettings` cannot switch
Nanite or the RT master (`ECVF_ReadOnly`, §4.2), the floor has to be driven by `HardwareTargeting` +
`DeviceProfiles`, and the project's own note flags the residual risk: the device profile's unconditional
`+CVars=r.RayTracing=1` / `+CVars=r.Nanite.ProjectEnabled=1` at 0x07 **cannot** be overridden by the `sg.*` ladder
(0x02) (`DefaultDeviceProfiles.ini:393-397`).

---

## 6. The two unresolved GPU crashes

### 6.1 The open facts, read from disk this pass

There are **7** crash bundles in `E:\GNight\Saved\Crashes\`, not 6. Full inventory from
`CrashContext.runtime-xml` plus bundle timestamps:

| Bundle | Timestamp | `CrashType` | `D3DDeviceRemovedReason` | `RHI.DRED` | `RHI.Aftermath` |
|---|---|---|---|---|---|
| `…1F05EEC4…` | 2026-09-14 02:27 | `Crash` | — | false | true |
| `…E724CFD6…` | 2026-09-14 02:38 | `Assert` | — | false | true |
| **`…2A8DF383…`** | **2026-09-14 02:51** | **`GPUCrash`** | **`-2005270522`** | **false** | true |
| `…391C0AAF…` | 2026-09-14 03:02 | `Crash` | — | false | true |
| **`…4AA7F7FC…`** | **2026-09-14 03:14** | **`GPUCrash`** | **`-2005270522`** | **false** | true |
| `…2386062D…` | 2026-09-15 10:07 | `Ensure` | — | **true** | true |
| `…7896A43D…` | 2026-09-26 05:03 | `Assert` | — | **true** | true |

The two GPU dumps, verbatim from disk:

```
UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000
    D3D12.0.2026.09.14-02.51.07.nv-gpudmp    401 028 B
UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000
    D3D12.0.2026.09.14-03.14.52.nv-gpudmp    451 748 B
```

**Facts, and nothing beyond them:**

1. **Both GPU crashes carry `D3DDeviceRemovedReason = -2005270522`.** Read as unsigned 32-bit that is
   `2289696774` = **`0x887A0006`**, the DXGI `DEVICE_HUNG` code. *This decode is arithmetic plus the standard DXGI
   constant — no tool has read the dump.* A hang, not a page fault.
2. **Both were captured with Aftermath but without DRED:** `RHI.Aftermath=true`,
   `RHI.DREDHasBreadcrumbData=false` in both. So the GPU-side fault is recorded and the **command-list breadcrumbs
   and page-fault allocation history are absent.** That is precisely why the cause has never been diagnosed.
3. **⚠ CORRECTION to the previous revision of this file.** It said DRED "never engaged". That is true of the two GPU
   bundles but false of the project: `RHI.DRED=true` in the `Ensure` (15.09) and `Assert` (26.09) bundles. **DRED has
   been switched on in later sessions and the two GPU crashes predate it** (14.09, both before 05:03 on 14.09 —
   i.e. DRED was enabled *after* both crashes, and the 26.09 session is the most recent crash of any kind). The
   correct statement is: *the two dumps that would settle the question were taken before DRED was enabled; a later
   session did enable it and did not crash again.*
4. **No root cause is claimed here, and none is available.** The `.nv-gpudmp` files have never been decoded.
5. Both crashes are **editor-only** — every bundle's context names `NightWithGrandpa - Unreal Editor`.

### 6.2 What would actually settle them, in order

**The decoder is installed.** It was not findable before; this pass located it, which turns the previous
"no standalone dump-decoder executable exists" claim into a single command:

```
C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe
```

Its own `--help` (run this pass) documents `-j/--json` (JSON output), `-i/--indent`, and
`-d/--nvdbg-search-path` / `-D/--recursive-nvdbg-search-path` / `-b/--shader-binary-search-path` "necessary in order
to get source mapping information". Its own description: *"Display information about the content of nv-gpudmp format
files."* Also present in the same folder: `nv-aftermath-monitor.exe`, `nv-shaderdebugger-configurator.exe`,
`gfx-ui.exe`, `slangc.exe`.

**Step 1 — decode the existing dumps. No engine launch, no config change, no risk.**

```powershell
$af = 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe'
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000\D3D12.0.2026.09.14-03.14.52.nv-gpudmp"
& $af -j "E:\GNight\Saved\Crashes\UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000\D3D12.0.2026.09.14-02.51.07.nv-gpudmp"
```

The shader-debugger data for source mapping needs `.nvdbg` files, which the engine writes only when
`r.GPUCrashDebugging.Aftermath.DumpShaderDebugInfo=1` (`RHICore/Private/RHICoreNvidiaAftermath.cpp:106`, default 0)
— so the first decode will name the **shader** and the failing pass, but not the source line. That is still
decisive for a `DEVICE_HUNG` (which shader, which pass) and costs zero risk.

**Step 2 — enable the missing half for any future crash, and the shader mapping for free.** The master
`r.GPUCrashDebugging` is `ECVF_ReadOnly` (`RHI/Private/RHI.cpp:2065-2070`) and is already set in the project
(`ini:246`), but `r.D3D12.DRED` is **not in the ini at all** — the grep for `D3D12.DRED` in
`DefaultEngine.ini` returns nothing, and the crash XML confirms it. `ShouldEnableGPUCrashFeature`
(`RHI.cpp:2092-2131`) resolves in this order: `-nogpucrashdebugging` → `-gpucrashdebugging` →
`r.GPUCrashDebugging>0` → the individual cvar → `-<feature>=1`. **So the command line is the reliable route and no
ini edit is needed:**

```
UnrealEditor.exe "E:\GNight\NightWithGrandpa.uproject" -gpucrashdebugging -dred -gpucrashdebugging.Aftermath.DumpShaderDebugInfo
```

`-dred` maps to `r.D3D12.DRED` (`D3D12RHI/Private/D3D12Adapter.cpp:157`, default 0, "Enable DRED GPU Crash
debugging mode to track the current GPU state and logs information what operations the GPU executed last");
`-lightdred` is the cheaper markers-only alternative (`:164`). DRED needs Win10 1903+; this box is on 10.0.26200
(log:2533), so it qualifies. **DRED allocates GPU memory — do not leave it on for perf runs.**

**Step 3 — reproduce outside the editor.** Every GPU dump on this machine came from the editor. A packaged build
(`BuildConfiguration=PPBC_Development`, `ini:7`) is the only way to know whether this is an editor-only artefact,
and it is also the configuration the shipped game will run. Nsight Systems is installed at two versions
(`2024.6.2` and `2026.4.1`, each shipping `target\windows-x64\nsys.exe`) and can wrap the run to capture a
timeline without any engine change:

```powershell
& 'C:\Program Files\NVIDIA Corporation\Nsight Systems 2026.4.1\target\windows-x64\nsys.exe' profile `
  --trace=cuda,nvtx,gpu --output=E:\GNight\Saved\Logs\gn_soak --force-overwrite true `
  'E:\GNight\Binaries\Win64\NightWithGrandpa.exe'
```

Nsight Compute 2025.1.0 is installed but is the wrong instrument here: it profiles *kernels*, and a `DEVICE_HUNG`
is a hang, not a slow kernel. It is listed for completeness only.

**Step 4 — check the one thing the existing dumps already hint at.** The previous revision read the RHI
breadcrumbs out of the crash context and reported both crashes sitting under the `L_ParkNight` lighting path,
under `TemporalSuperResolution(sg.AntiAliasingQuality=3)` with `PrePass DDM_AllOpaqueNoVelocity (Forced by Nanite)`
in flight. **This is worth re-reading against §3.2:** the crash-time configuration was `sg.*@3`, and `@3` is still
what this box boots into. A `DEVICE_HUNG` under a 4096-page VSM budget and 4096-surface-cache Lumen is at least
consistent with a memory-bound shadow/denoise path. **That is a hypothesis for the decoder to test, not a finding.**

### 6.3 What is explicitly still unknown

- Which shader hung, in which pass — **requires Step 1**.
- Whether the two crashes share a cause — **requires Step 1**.
- Whether it reproduces outside the editor — **requires Step 3**.
- Whether the 17-hour soak is evidence of stability or merely of luck. `rt_evidence.md:65-73` records zero hits
  for `RHIInterruptThread` / `GPU crash` / `device removed` / `Fatal` across 6406 lines — **but that scan was of a
  log whose session ended normally, and two `DEVICE_HUNG`s had already occurred 12 days earlier in a different
  session.** A soak that does not reproduce the fault is not a negative result.

---

## 7. Adoption decision table

**The only hardware is the reference box** (RTX 3070, Ampere, 8017 MB dedicated VRAM, DXR tier 1.1, driver 617.14).
Columns are therefore *evidence about this box*, and every cell cites a log line or a `file:line`.

VRAM reference points, all measured: **8017 MB dedicated** (log:554) · **6524 MB** the engine considers budgetable
(`Texture pool is 4566 MB (70% of 6524 MB)`, log:1250) · **4566 MB** heuristic pool (log:1250) · **1000 MB** pool
actually applied by `[TextureQuality@3]` (log:2942) · tier pools written by the class: 2048 / 3072 / 4096 / 8192 /
4096 MB (`.cpp:1282, 1290, 1297, 1307, 1316`).

| Technology | HW on this box? | In this engine build? | Enabled in project config? | User-selectable today? | VRAM cost / evidence | Measured perf evidence | **DECISION** |
|---|---|---|---|---|---|---|---|
| **Hardware RT master** | ✓ tier 1.1 (log:1233) | ✓ `r.RayTracing`, read-only | ✓ `ini:166` + device profile `:184`; log:723, 1314-1315 | ❌ read-only (`ECVF_ReadOnly`) | RT BVH + geometry cache; **unmeasured** | none specific | **ADOPT — boot-time only, never a menu row** |
| **Lumen HW-RT master** | ✓ | ✓ default **1** (`LumenHardwareRayTracingCommon.cpp:16-29`) | in no ini → default 1; `HitLighting.Allowed=1` (log:1024) | ✅ **WORKS** (§4.2) | surface cache atlas **4096** (log:990) | none specific | **ADOPT — menu-owned, verified** |
| **Lumen HW-RT hit lighting** | ✓ | ✓ `HitLighting.Allowed`, `ECVF_Scalability` | ✓ via `sg.*` (`DefaultScalability.ini:304`); log:1024 | ⚠ tier-only (0x02 < 0x03, so the class never writes it) | most expensive switch in Lumen, per the project's own note | **`UNVERIFIED`** — never measured, and it is ON at boot (§3.2) | **PROFILE BEFORE SHIPPING.** This is the one switch the docs assumed was off and which is in fact on |
| **`LightingMode`** | ✓ | ✓ but **not `ECVF_Scalability`** | ✓ `ini:128` (0x04 pin) | ❌ **SILENTLY IGNORED** (log:2526) | `0` = surface cache = cheapest; correct choice | none | **FIX: remove `ini:128`** (same fix as the DLSS line) |
| **Nanite** | ✓ SM6.7 (log:553) | ✓ read-only master | ✓ `ini:177`; log:728. Foliage `ini:297`; log:845 | ❌ read-only | `r.Nanite.Streaming.ReservedResources:1` (log:641); fallback meshes on (`ini:20`) | none — **no art passes Nanite yet** (13 `.uasset` total) | **ADOPT — on, and currently free, because nothing is Nanite-asset yet** |
| **Virtual Shadow Maps** | ✓ | ✓ master default **0** | ❌ **no ini line, no `sg.*` entry** → off at boot; page budget set to 4096 (log:964) | ✅ **WORKS** (`r.Shadow.Virtual.Enable`) | 4096 physical pages is the `@3` budget, not the Reference tier's 2048 | none | **ADOPT via the menu, but decide the page budget per tier** — 4096 on an 8 GB card is unmeasured |
| **RT shadows** | ✓ | ✓ master default **0** | ❌ off at boot; the 2026-09-15 `=1` reading is obsolete | ✅ **WORKS** (`r.RayTracing.Shadows`) | replaces raster shadow maps; RT shadow rays | none | **ADOPT via the menu** — `rt_evidence.md:80` must be corrected |
| **MegaLights** | ⚠ requires HW RT ✓, but **no directional lights** (`MegaLights.cpp` help text) | ✓ | ❌ **off at boot** (line removed 26.09) | ✅ **WORKS** when the class applies (`.cpp:1200`) | **known VRAM consumer; `UNVERIFIED` on this box.** sg knobs: 4 samples/px, 8px grid, GridSizeZ 128 (log:974, 982-983) | none | **ADOPT WITH A CAVEAT** — a rain-sky *is* a directional light, so this feature's headline case does not apply to the project |
| **Path Tracing** | ✓ | ✓ compiled by default (C++ default 1, `PathTracing.cpp:8`) | ❌ **off on purpose** (`ini:174`, `:340`); log:648 | ❌ **NOT IMPLEMENTED** — read-only | full integrator; heaviest path | none | **OFF BY DECISION.** Not a menu row in 5.8.3 — state it as an engine constraint |
| **Lumen ReSTIR gather** | ✓ (platform-gated, `LumenReSTIRGather.cpp:273-277`) | ✓ (`FinalGatherMethod=2`) | ❌ not requested; value 1 (log:989) | ❌ not menu-owned | unmeasured | none | **DEFER — compiled, reachable, unprofiled** |
| **DLSS SR** | ✓ (min driver 470.0, log:2796) | ✓ plugin `E:\GNight\Plugins\DLSS` | ✅ `ini:418/428`; log:2813, 2798 | ✅ **WORKS** after escalation (log:2525) | model weights + history, tens of MB; **relief, not pressure** — it renders below native | none — the log shows **DLAA at native**, not SR | **ADOPT — and re-verify at a real screen percentage** |
| **DLSS RR** | ✓ (min driver 537.2, log:2797) | ✓ inside the DLSS plugin | ✅ `ini:435/433`; log:2799, **2814 (wrapper active)** | ✅ **WORKS** after escalation | replaces a denoiser, so ≈ neutral VRAM | none | **ADOPT — the single strongest NVIDIA line in the log** |
| **DLSS FG** | ✗ `eErrorNoSupportedAdapterFound` (log:2527); `arch 190 > 170` (log:1531) | ✓ plugin loaded | requested `ini:469` | ✅ row exists, resolves to **Off** | n/a | n/a | **UNAVAILABLE HERE — request is harmless and expresses intent for 4060/5070/5080** |
| **DLSS MFG** | ✗ (same) | ✓ | requested `ini:480` | ✅ resolves per the plugin's complement rule | n/a | n/a | **UNAVAILABLE HERE** |
| **Reflex** | ✓ `lowLatencyAvailable=1` (log:2842) | ✓ `StreamlineReflex` | ✅ `ini:510-511` | ❌ **no menu row** | no VRAM; latency for a little CPU throughput | none — **never measured in this project** | **ADOPT as shipped. A `EGN_ReflexMode` row does not exist; adding one is a settings-class change, not an engine one** |
| **DeepDVC** | ✓ (log:2545) | ✓ plugin loaded | ❌ unconfigured | ❌ | unmeasured | none | **LEAVE OFF** — no project content to drive it |
| **NIS** | ✓ cross-vendor, no RT/Tensor needed | ✓ `E:\GNight\Plugins\NIS` v8.8.0 | ❌ no cvar, no row | ❌ | small | none | **ADOPT — the honest Low-tier upscaler. Needs one `UPNISLibrary` call** |
| **TSR** | ✓ | ✓ default 4 (`SceneView.cpp:236-246`) | ✅ `ini:204`, `:324` | ✅ **WORKS** | none | none | **ADOPT — the only upscaler guaranteed on every tier, and the base the DLSS plugin requires** |
| **FSR** | n/a | ✗ **absent from the engine entirely** | — | ❌ `IsFSRAvailable()` false | n/a | n/a | **NOT AVAILABLE.** The three FSR rows (`.h:130-132`) are dead by design |
| **Aftermath** | ✓ | ✓ bundled DLL, no RTX Kit needed | ✅ `ini:246` (`ECVF_ReadOnly` caveat) | ❌ | GPU memory for tracking | — | **ADOPT + extend**: add `-dred` and `DumpShaderDebugInfo` (§6.2) |
| **DRED** | ✓ | ✓ `r.D3D12.DRED` (`D3D12Adapter.cpp:157`) | ❌ **absent from the ini** | ❌ | GPU memory | — | **ADOPT for crash triage sessions only** — this is the missing half (§6.1) |
| **Everything else in the kit** | — | ✗ | — | — | — | — | **OUT OF SCOPE** (§8) |

---

## 8. What is genuinely NOT reachable

Retained, with the two DLSS rows corrected by §3.3.

1. ~~**DLSS SR / RR / FG / MFG** — no plugin in UE 5.8; official plugin is a login wall.~~ **RETRACTED: the plugin
   is installed and live** (log:543, 2750, 2813, 2814). FG/MFG are unavailable **on this hardware** (log:2527), not
   unobtainable in the engine.
2. ~~**DLSS via the RTX Kit's SDK by hand**~~ **MOOT — the kit is not installed, and the plugin makes it moot.**
3. **FSR / FidelityFX** — absent from this engine build entirely. **TSR is the only temporal upscaler on all tiers.**
4. **Streamline as a standalone integration** — moot: `StreamlineCore` v8.8.0-SL2.14.1 is installed *with* DLSS
   (log:2846). What remains unreachable is a *custom* `sl.*` integration, which nothing in this project needs.
5. **Hardware OMM** — proven absent from UE 5.8 (§2.8). Its kit-side cost analysis is now void (kit not installed).
6. **Collaborative Texture Filtering / RTXTF** — no engine path; kit-side argument void but the engine-side absence
   stands. Also disables alpha-tested shadows, which fights the foliage setup Mega Geometry needs.
7. ~~**NIS in UE** — no engine support.~~ **RETRACTED: the plugin is installed** (§2.7). What is missing is a menu
   row, not the technology.
8. **Neural Shading, NTC, NVIGI, RTXCR** — no UE support, no plugin, disproportionate for a 1979 horror game (§2.11).
9. **DLSS on the GTX 1080** — NVIDIA's own matrix has no GTX column. Unchanged.
10. **HW RT on the GTX 1080** — no RT cores; also below UE's D3D12 support floor (§5.3).
11. **The RTX Kit as a "drop-in"** — and now the sharper point: **it is not even present.** The framing was wrong
    when the kit was on disk; it is moot now. The components with a real UE story are the ones Epic/NVIDIA shipped
    *into the engine or into the official plugin* — Lumen HW-RT, Path Tracer, MegaLights, Nanite, Aftermath, DRED,
    and the DLSS/Streamline/NIS plugin set in `E:\GNight\Plugins`.
12. **NEW — a menu row for Ray Tracing or Nanite.** Both masters are `ECVF_ReadOnly` (`DeferredShadingRenderer.cpp`,
    `RenderUtils.cpp:36`); the ini path bypasses the flag (`ConfigUtilities.cpp:365`) and the menu path does not
    (`ConsoleManager.cpp:3221-3224`). **Not a project defect — an engine constraint.** The menu must grey the rows,
    which the class already models via `IsRayReconstructionAvailable()` and the read-only notes at `.cpp:1177-1193`.

---

## 9. UNVERIFIED register

Everything this pass could not confirm from a source, with what would settle it.

| # | Item | Why unresolved | Command that settles it |
|---|---|---|---|
| 1 | **The effective frame cost of `r.Lumen.HardwareRayTracing.HitLighting.Allowed=1` on this 3070** | It is **ON at boot** (log:1024) and has never been measured. The project's own device-profile note assumes it is off and calls it *"the single most expensive switch in Lumen"* | `r.Lumen.HardwareRayTracing.HitLighting.Allowed 0` + `stat unit`, `stat GPU` in PIE, on real park geometry |
| 2 | **Why the editor boots at `sg.*@3` rather than the Reference tier's `@2`** | Every group applied is `@3` (log:934-1128); neither the editor device profile nor `[ScalabilitySettings]` states a level. Auto-detect or a saved value, untraced | `Get-Content "E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini" \| Select-String 'sg\.'`, plus `GetAppliedScalabilityLevel()` (`.h:524`) |
| 3 | **The two `nv-gpudmp` files have never been decoded** | Previously believed to be undecodable; **this pass found `nv-aftermath-format.exe` in Nsight Graphics 2026.3.1** with a `--json` flag | The two-command invocation in §6.2, Step 1 |
| 4 | **Whether the GPU crashes are editor-only** | All 7 bundles are editor sessions; no packaged build has been run under RT | Package (`ini:7` `PPBC_Development`) and run under `nsys` — §6.2, Step 3 |
| 5 | **The Lumen *software* fallback's actual visual and performance cost on this box** | Never captured. The 2026-09-15 `SearchCVars` table recorded the HW path (`rt_evidence.md:82`) | `r.Lumen.HardwareRayTracing 0` + `stat unit` + a `CaptureViewport` pair |
| 6 | **Whether `ApplyGraphicsSettings` actually turns MegaLights on** | A C++ `Set()` produces no `LogConfig` line, and no `Set CVar [[r.MegaLights.EnableForProject…]]` exists in the log | `SearchCVars r.MegaLights` in the editor console after an apply |
| 7 | **Whether DLSS is actually *upscaling*** | At `r.ScreenPercentage.Default=100` (`ini:208`) the log's own mode table implies DLAA at native, not SR | Set `r.ScreenPercentage 66.7`, then re-read the `Creating NGX DLSS Feature` line for `NGXPerfQuality` and `ScaleX/ScaleY` |
| 8 | **Whether Reflex changes measured latency** | It is on (log:2842) and there is no `EGN_ReflexMode` row and no measurement | NVIDIA App overlay, `Mode 0` vs `Mode 1`, on a fixed camera |
| 9 | **Whether `r.Streaming.LimitPoolSizeToVRAM=1` (written by the class at 0x03) hurts at 8 GB** | `[TextureQuality@3]` sets it to 0 (`:602`); the class overwrites it (`.cpp:1334`). No measurement either way | `SearchCVars r.Streaming.LimitPoolSizeToVRAM` before and after a tier apply, with `stat RHI` memory |
| 10 | **The cost of the `@3` VSM budget (4096 pages) on 8 GB** | 4096 is the High/Ultra budget and is live (log:964) while VSM itself is off; the first time VSM is actually enabled at that budget, the cost is unknown | Enable VSM in PIE, watch `stat virtualshadowmaps` and the RHI memory column |
| 11 | **Whether the 17-hour soak is a stability result** | `rt_evidence.md:65-73` scanned a session that did not fault; two `DEVICE_HUNG`s occurred in a different session 12 days earlier. A non-reproducing soak is not a negative result | The §6.2 Step 3 soak, on the packaged build, with the fault-inducing pass identified by Step 1 |
| 12 | **The `UPNISLibrary` entry point and its configuration surface** | The plugin is installed but its headers were not read in this pass | `Get-ChildItem E:\GNight\Plugins\NIS\Source -Recurse -Filter *.h` |
| 13 | **Whether the RTX Kit could be obtained free and what it would then add** | The audit says it is not installed; nothing this pass establishes where it would come from, and `AGENTS.md` §5 forbids purchases | Out of scope for this document. Nothing in §3/§4/§7 depends on it |
| 14 | **Whether the `L_ParkNight` greybox screenshot in `_staging\shots\park_native.png` is current** | Carried forward unresolved from `AGENTS.md` §3.1 | Open the file with `read`; or `list_actors` via MCP `:8000` after a fresh save |

---

## 10. Single highest-value next action

**Run the two `nv-aftermath-format` commands in §6.2, Step 1.**

They are the only items in this document that are (a) unblocked, (b) riskless, (c) two minutes long, and
(d) answer a question the project has been carrying since 14.09. Everything else here is a config value that can be
applied in ten minutes or a measurement that needs the editor. The decoder was assumed missing for eleven days; this
pass found it on disk, and the two dumps it will read are the only primary evidence that exists about the
`0x887A0006` hangs.

Do it in this order:

1. `nv-aftermath-format -j` on **both** `.nv-gpudmp` files. Name the shader and the pass.
2. Change nothing else yet. The `.nvdbg` source mapping is absent from those dumps, so a re-run is needed for line
   numbers — and that re-run should carry `-gpucrashdebugging -dred
   -gpucrashdebugging.Aftermath.DumpShaderDebugInfo` (the ini cannot do this reliably: `r.GPUCrashDebugging` is
   `ECVF_ReadOnly` and `r.D3D12.DRED` is not in the ini at all).
3. Re-check the two "silently ignored / not implemented" verdicts in §4.2 that this pass could not settle from a
   log: `LightingMode` (needs a `SearchCVars` read-back, not a fix) and the MegaLights write.

Everything else in this document is a fact with a citation. This one is the fact that is missing.

---

## 11. Provenance of this revision

- **Written** 2026-09-27, read-only pass. No config, source, content, binary, editor or MCP change. No download.
- **Read in full:** `Research/rtx_kit_ue58_adoption_map.md` (its own prior revision), `Config/DefaultEngine.ini`
  (643 lines), `Config/DefaultScalability.ini`, `Config/DefaultDeviceProfiles.ini` (443 lines),
  `Source/GrandpaNight/GNGameUserSettings.h` (786 lines) and `.cpp` (the cvar-map and apply passes, 1040-1343),
  `Research/nvidia_stack_execution_plan.md`, `Research/rt_evidence.md`, `BUILD_REPORT.md` §0.11/§0.12.
- **Grepped, with line numbers:** `Saved/Logs/NightWithGrandpa.log` (3750 lines) for Lumen, Nanite, VSM,
  ray tracing, MegaLights, path tracing, DLSS, Reflex, Streamline, scalability, VRAM and the console-manager
  refusals. `Saved/Crashes\*\CrashContext.runtime-xml` (7 bundles) for `CrashType`, `D3DDeviceRemovedReason`,
  `RHI.DRED`, `RHI.Aftermath` and the `.nv-gpudmp` sizes.
- **Engine C++ read directly:** `LumenHardwareRayTracingCommon.cpp:16-113`, `IndirectLightRendering.cpp:93-103`,
  `Lumen.cpp:55-60`, `LumenDiffuseIndirect.cpp:107-111`, `LumenReflectionHardwareRayTracing.cpp:24-29`,
  `LumenReSTIRGather.cpp:273-288`, `MegaLights/MegaLights.cpp`, `VirtualShadowMapArray.cpp`,
  `LightRendering.cpp`, `PathTracing.cpp:7-9`, `DeferredShadingRenderer.cpp`, `RenderCore/Private/RenderUtils.cpp`.
- **On disk verified:** `E:\GNight\Plugins` (9 NVIDIA plugins, versions read from each `.uplugin`);
  `C:\Program Files\NVIDIA Corporation` (no RTX Kit; four Nsight tools; `nv-aftermath-format.exe` confirmed
  present and its `--help` read).
- **Superseded sections retained, not deleted:** §3.3 (the DLSS retraction, with the disproof per claim), §8 rows
  1-2 and 7, and §11 of the previous revision (the Streamline clone note), which remains accurate as an
  observation but is now moot given the shipped `StreamlineCore` plugin.
