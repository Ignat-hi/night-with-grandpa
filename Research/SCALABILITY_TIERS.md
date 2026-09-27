# SCALABILITY_TIERS.md — Night with Grandpa

**Owner:** Agent 2 (config / device profiles)
**Date:** 2026-09-25
**Engine:** UE 5.8 at `C:\Users\Ignat\UE5.8\UE_5.8`, CL 58210709
**Files written:** `Config/DefaultScalability.ini`, `Config/DefaultDeviceProfiles.ini` (both new — neither existed, no backups needed)
**Companion:** `E:\GNight\AGENTS.md` §2.5, §2.6

Everything in this document was read off disk in this engine install. Where a
claim could not be verified from disk it is in the UNVERIFIED register (§9) and
labelled there — not in the body.

---

## 1. HEADLINE — the Low tier cannot run this build, and no config can change that

This is the single most important thing in the brief, and the answer is worse
than "the engine falls back gracefully."

LO specified `i5-12100F + GTX 1080` as the Low tier. The GTX 1080 is Pascal
(SM 5.1). This project **ships SM6-only shaders**. Evidence, three independent
sources:

**Source 1 — the project's own cook settings.**
`E:\GNight\Config\DefaultEngine.ini` lines 12-20:

```ini
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
r.GraphicsAdapter=0
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
-D3D11TargetedShaderFormats=PCD3D_SM5
+VulkanTargetedShaderFormats=SF_VULKAN_SM6
bGenerateNaniteFallbackMeshes=True
RayTracingMode=Full
```

Line 15 **explicitly removes** `PCD3D_SM5`. Line 17 **explicitly removes** the
D3D11 SM5 path. The only targeted D3D12 shader format is `PCD3D_SM6`.

**Source 2 — what SM6 gating actually does.** The file LO's brief assumed
exists, `Engine/Config/BaseHardwareTargeting.ini`, **does not exist in this
install** (AGENTS.md §2.6 already flagged this as UNVERIFIED; it is confirmed
absent here — a recursive search of `Engine/` returns only the compiled
`UnrealEditor-HardwareTargeting.dll` and the editor module source, no `.ini`).
The real gating lives in
`Engine/Config/Windows/DataDrivenPlatformInfo.ini`:

```ini
[ShaderPlatform PCD3D_SM5]
MaxFeatureLevel=SM5
bSupportsRayTracing=false
bSupportsNanite=false
bSupportsGPUScene=true
bSupportsLumenGI=true
bSupportsDistanceFields=true
...
[ShaderPlatform PCD3D_SM6]
MaxFeatureLevel=SM6
bSupportsRayTracing=true
bSupportsRayTracingShaders=true
bSupportsInlineRayTracing=true
bSupportsNanite=true
bSupportsPathTracing=true
bSupportsShaderExecutionReordering=true
```

**Source 3 — Substrate degenerates too.** Same file, lines 50-52 and 57-59:

```ini
[ShaderPlatformConfig PCD3D_SM5]
BindlessConfiguration=Disabled
SubstrateMaxClosuresPerPixel=1

[ShaderPlatformConfig PCD3D_SM6]
BindlessConfiguration=RayTracing
```

`SubstrateMaxClosuresPerPixel=1` on SM5 means a Substrate material compiles
down to a single closure — the feature set the project's materials are authored
against (`r.Substrate.ProjectClosuresPerPixel=4`, DefaultEngine.ini:192) is
not expressible.

**What this means.** On SM5 the engine would drop Nanite, hardware ray tracing
(VSM included) and path tracing, and Substrate would lose 3 of its 4 closures.
That much is graceful fallback. But the project does not cook SM5 at all, so
the fallback never gets a chance to happen — a Pascal card has no SM6 hardware,
the package contains no SM6-capable path for it, and the game does not start.
**This is not "low settings on the same renderer." It is a different renderer
that this project has chosen not to ship.**

The fix is one line in `DefaultEngine.ini` — re-adding
`+D3D12TargetedShaderFormats=PCD3D_SM5` alongside SM6 — **but that file is owned
by another agent this hour and I was instructed not to touch it.** It is the
highest-value next action (§10).

**What I did instead.** The `sg.*` level 0 block in `DefaultScalability.ini` is
built as a genuine **no-RT floor**: TSR, one 512px CSM cascade, no Lumen, no
hardware RT, no heterogeneous volumes, 400 MB texture pool, 256 VSM pages,
foliage at 0.2 density. That floor is the right thing to have ready for the
weakest hardware that *can* start the build (SM6-capable but no RT cores — GTX
1660 / RTX 2050 class), and it costs nothing to keep it correct for the 1080
if the SM5 cook is ever re-enabled.

---

## 2. The real scalability schema, verified

`Engine/Config/BaseScalability.ini` defines **eleven** groups, listed in
`[ScalabilitySettings]` at lines 24-34. Each ships levels `@0 @1 @2 @3 @Cine`
= **55 sections**, 1035 lines total.

| Group | Keys at `@0` | Keys at `@3` | Drives |
|---|---:|---:|---|
| `ResolutionQuality` | 5 presets (not a 0-3 ladder) | — | `r.ScreenPercentage` |
| `ViewDistanceQuality` | 2 | 2 | `r.SkeletalMeshLODBias`, `r.ViewDistanceScale` |
| `AntiAliasingQuality` | 8 | 8 | `r.TSR.*`, `r.FXAA.Quality`, `r.TemporalAA.Quality` |
| `ShadowQuality` | 33 | 33 | CSM, VSM pages, SMRT rays, MegaLights, volumetric fog |
| `GlobalIlluminationQuality` | 5 | 40 | Lumen, DFAO, RT scene build mode |
| `ReflectionQuality` | 3 | 11 | `r.SSR.Quality`, Lumen reflections |
| `PostProcessQuality` | 20 | 33 | DOF, bloom, LUT, tonemapper, RT pool min |
| `TextureQuality` | 9 | 9 | `r.Streaming.PoolSize`, mip bias, aniso |
| `EffectsQuality` | 26 | 33 | TLV dim, material quality, SkyAtmosphere, HVO |
| `FoliageQuality` | 3 | 3 | `foliage.DensityScale`, `grass.DensityScale`, `pcg.Quality` |
| `ShadingQuality` | 4 | 4 | hair strands, `r.AnisotropicMaterials` |

### Surprises — groups that no longer exist

The brief listed these as expected. **None of them exist in UE 5.8.** They were
folded upstream into the groups above, and writing any of them produces a
silent no-op:

| Assumed group | Status | Now lives in |
|---|---|---|
| `sg.ShadowResolution` | gone | `sg.ShadowQuality` (`r.Shadow.MaxResolution`, `r.Shadow.MaxCSMResolution`) |
| `sg.ShadowDistance` | gone | `sg.ShadowQuality` (`r.Shadow.DistanceScale`) |
| `sg.ShadowFadeResolution` | gone | `sg.ShadowQuality` (`r.Shadow.CSM.TransitionScale`, `r.Shadow.RadiusThreshold`) |
| `sg.ShadowTemporal` | gone | `sg.ShadowQuality` (SMRT ray counts) |
| `sg.PostProcessAAQuality` | gone | `sg.AntiAliasingQuality` |
| `sg.FoliageLODDistance` | gone | `sg.FoliageQuality` / `sg.ViewDistanceQuality` |
| `sg.TerrainQuality` | never existed in UE5 | — |
| `sg.InstancedFoliageLODDistance` | never existed in UE5 | — |
| `sg.SkeletalMeshLODBias` | never a group | `r.SkeletalMeshLODBias` inside `sg.ViewDistanceQuality` |

One more trap: **`sg.LandscapeQuality` is referenced but undefined.** It appears
in `BaseDeviceProfiles.ini` lines 1047, 1062, 1077, 1094, 1128 — all inside
Android device-profile stanzas — but there is no `[LandscapeQuality@N]` section
anywhere in `BaseScalability.ini`. It is a no-op on Windows. Not used in
anything I shipped.

---

## 3. Per-tier table

`Feature level` is the shader platform, fixed by the cook (§1), not by a
setting. Upscaler is TSR on every tier because **there is no DLSS in this
engine install** (§7).

| Tier | CPU | GPU | VRAM | Feature level | RT | Lumen | Nanite | VSM | Upscaler | sg.AAQuality | 1080p FPS | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Low** | i5-12100F | GTX 1080 | 8 GB | **cannot run** | n/a | n/a | n/a | n/a | TSR | 0 | `[TARGET — UNMEASURED]` | **BLOCKED** — SM6-only cook. sg.@0 is built as the no-RT floor for the weakest card that *can* start it. |
| **Medium** | i5-12400F | RTX 4060 | 8 GB | SM6 (PCD3D_SM6) | HW on, budgeted | Lumen IV gather, `FinalGatherMethod=0`, HW RT hit lighting **off** | on | 512 pages | TSR (DLSS needs plugin) | 1 | `[TARGET — UNMEASURED]` | Ada — FG technically exists but 8 GB + weak CPU makes it a stretch. Not recommended. |
| **Reference** | i7-12700 | RTX 3070 | 8 GB | SM6 | HW on | Lumen SPG 32x, HW RT hit lighting **off** | on | 2048 pages, SMRT 8/4 | TSR | 2 | `[TARGET — UNMEASURED]` | **This box. The default.** 8 GB is the binding constraint. Ampere → **no FG**. This is the tier every screenshot is judged at. |
| **High** | R7 5700X3D | RTX 5070 | see §9 | SM6 | HW on, HW hit lighting **on** | Lumen SPG 16x, TraceMeshSDFs **on**, translucency volume tracing **on** | on | 4096 pages, SMRT 8/8 | TSR (DLSS needs plugin) | 3 | `[TARGET — UNMEASURED]` | 96 MB L3 — this is the CPU that actually rewards `ViewDistanceScale=1.0`. |
| **Ultra** | 2700X Plus | RTX 5080 | see §9 | SM6 | HW on, HW hit lighting **on** | same as High | on | 4096 pages | TSR (DLSS needs plugin) | 3 | `[TARGET — UNMEASURED]` | **Weaker CPU than High.** Buys native resolution, not simulation distance. Does not scale linearly. |

### No FPS number in this table is a measurement

Every figure is `[TARGET — UNMEASURED]` and there is no benchmark anywhere in
this project. The project has 13 `.uasset` + 3 `.umap` in `Content/`, and
`Content/GrandpaNight/Maps/L_ParkNight.umap` is documented in
`Research/rt_evidence.md` §7 as containing **UE template leftovers at the world
origin** (a rocket in a cage, spheres, a checkerboard floor, one lightbulb). A
frame rate measured on that is a number about the template, not about the game.

**What measuring would actually take** — procedure in §6.

---

## 4. CPU asymmetry between High and Ultra

This is worth stating because it inverts the obvious assumption.

- **R7 5700X3D** — Zen 3, 8c/16t, 96 MB L3, huge unified cache. Rewards long
  draw distances and large working sets.
- **2700X Plus** — Zen 3, 8c/16t, 32 MB L3, no 3D V-Cache. **The weaker CPU**,
  despite the far stronger GPU in the same tier.

Same core count, a third of the cache. A scene that scales `ViewDistanceScale`
and `r.SkeletalMeshLODBias` off CPU cache residency will cost the Ultra box
more than the High box for the same visual result.

Therefore: `ViewDistanceQuality@3` uses `r.ViewDistanceScale=1.0` for **both**
tiers (no differentiation), and the comment in the ini says why. The Ultra
tier's real purchase over High is `ResolutionQuality` at 100% instead of the 87
that `PerfIndexValues_ResolutionQuality` gives level 3, plus headroom for
frame generation once a plugin exists. **Do not let a future edit raise Ultra's
view distance scale** — it will look correct in a screenshot and regress on the
2700X.

---

## 5. VRAM / `r.Streaming.PoolSize` math

The governing mechanism, verified:

- `Engine/Config/Windows/BaseWindowsEngine.ini` line 13:
  `PoolSizeVRAMPercentage=70`
- `r.Streaming.LimitPoolSizeToVRAM` default **0**
  (`Engine/Source/Runtime/Engine/Private/Streaming/TextureStreamingHelpers.cpp:226`)
- `r.Streaming.PoolSize` default **-1** = automatic
  (`TextureStreamingHelpers.cpp:120`)
- `r.Streaming.PoolSizeForMeshes` default **-1** = shares the same pool
  (same file, immediately after)
- The consumer is `AsyncTextureStreaming.cpp:662-664`, which computes
  `UsableVRAM = max(TotalVRAM * 70 / 100, TotalVRAM - VRAMPercentageClamp_MB)`

So at `LimitPoolSizeToVRAM=1` the effective pool is
`min(hardValue, 70% of dedicated VRAM)`. At `LimitPoolSizeToVRAM=0` (which the
shipped `[TextureQuality@3]` sets) the hard value is used **flat with no VRAM
cap behind it** — that is the setting that makes level 3 unsafe on 8 GB.

| Tier | VRAM assumed | 70% ceiling | Hard value in ini | `LimitPoolSizeToVRAM` | **Effective pool** | Reasoning |
|---|---:|---:|---:|---:|---:|---|
| Low | 8192 MB | 5734 MB | 400 | 1 | **400 MB** | MipBias 16. Mip bias alone collapses every texture to a 1×1 mip, so 400 MB is far more than it sounds. |
| Medium | 8192 MB | 5734 MB | 700 | 1 | **700 MB** | Raised from the shipped 600 so the 8 GB 4060 is not the worst-textured tier. Leaves 5034 MB for Lumen atlas + VSM + Nanite + RT pool. |
| **Reference** | 8192 MB | 5734 MB | 800 | 1 | **800 MB** | Leaves **4934 MB** for everything else on the 8 GB dev box. This is the number that makes the 3070 a stable target rather than a thrashing one. |
| High | 12288 MB (assumed) | 8601 MB | 1000 | **0** | **1000 MB** | Shipped `@3` verbatim, uncapped. Safe at 12 GB, reckless at 8 GB. See §9 on the 5070's real VRAM. |
| Ultra | 16384 MB (assumed) | 11468 MB | 1000 | **0** | **1000 MB** (`@Cine` = 3000 available) | Shipped `@3` verbatim. `TextureQuality@Cine` at 3000 MB with `LimitPoolSizeToVRAM=0` is available for an "Ultra+" but is not the shipped default. |

**Why the two 8 GB tiers are not on level 3.** `sg.TextureQuality@3` sets
`LimitPoolSizeToVRAM=0`, so on an 8 GB card the pool is a flat 1000 MB with
nothing preventing it from growing into the Lumen atlas and VSM allocations. The
3070 and 4060 sit at `@1`/`@2` where the 70% ceiling is still live. This is a
deliberate structural decision, not an oversight.

**`PoolSizeForMeshes`** exists and splits mesh data out of the shared pool. It
is **not** used in the shipped ini — it is a candidate for the Reference tier if
the 8 GB budget proves tight, and §6 says how to tell.

---

## 6. Verification procedure

### 6a. Confirm a device profile is active

The selector logs its choice. In `Saved/Logs/NightWithGrandpa.log`, look for:

```
Using ConfigRules Profile: [...]
```

only if a ConfigRules override is in play. The primary check is the startup
`Scalability:` line the engine prints, and the effective-profile line from
`LogDeviceProfiles`. Reliable checks, in order of usefulness:

1. **Console, editor or PIE:**
   ```
   DeviceProfile
   ```
   prints the active device profile chain. Expect `WindowsEditor_D3D12` in the
   editor and `Windows_D3D12` in a cooked game.

2. **Console, the decisive one for this work:**
   ```
   r.RayTracing
   r.Lumen.HardwareRayTracing
   r.Nanite.ProjectEnabled
   r.Shadow.Virtual.Enable
   r.AntiAliasingMethod
   r.Streaming.PoolSize
   ```
   Each must print the value from `DefaultDeviceProfiles.ini`, not a stale value.

3. **The dead-cvar test — run this on every cvar another agent adds.**
   A cvar that does not exist prints this in the log and is a silent no-op:
   ```
   LogConfig: CVar [[r.Whatever.Enable:1]] deferred - dummy variable created
   ```
   That exact line is why the project's four `r.NGX.*` entries never did
   anything. Anything matching `deferred - dummy variable created` is dead.
   A live cvar logs `Set CVar ...` instead.

4. **Scalability group names in the log** — `LogScalability` emits
   `Applying ScalabilityGroup ...` when a quality level is applied, naming the
   group. Any group that never appears is a group whose section name is
   misspelled here.

5. **Cross-check the file itself** (no editor needed) — the validator used to
   produce this doc:
   ```powershell
   # every key in DefaultScalability.ini must exist in BaseScalability.ini
   # at the SAME @level, or at a different level with a note
   ```

### 6b. Confirm a scalability level applied

```
sg.ResolutionQuality
sg.ViewDistanceQuality
sg.AntiAliasingQuality
sg.ShadowQuality
sg.GlobalIlluminationQuality
sg.ReflectionQuality
sg.PostProcessQuality
sg.TextureQuality
sg.EffectsQuality
sg.FoliageQuality
sg.ShadingQuality
```
Each prints its current level 0-3. Then
```
scalability auto
```
prints the machine's CPU and GPU perf indices — **this is the number needed to
retune `PerfIndexThresholds_*`** in `DefaultScalability.ini`, which I left at
the shipped `18 42 115` values precisely because I cannot measure it (§9).

### 6c. Measure real FPS per tier

Per AGENTS.md, any FPS figure must be measured on real park geometry, not the
template sector. Minimum viable procedure, per machine, per tier:

1. Load `L_ParkNight` **away from the world origin**, into the built-out sector.
   Confirm with the editor's actor count / `stat actors` that the template
   leftovers are off-screen. A frame rate measured over the rocket-in-a-cage
   block is a number about UE's default level.
2. `stat unit` and `stat GPU` together, in PIE at 1080p, and read
   **Game thread / Render thread / GPU / Total**. `stat unit` alone will lie
   about a GPU-bound frame.
3. 120 s continuous, discard the first 20 s (shader compilation, PSO precache).
4. Record per tier: mean frame ms, 1% low, and the `stat unit` breakdown.
5. Cross-check against `r.Streaming.PoolSize` vs. `stat streaming` — if the
   pool is over budget on an 8 GB box, that is a texture-budget failure being
   reported as a GPU frame time.
6. Repeat with `r.Shadow.Virtual.ShowStats 1` to record VSM page pressure on the
   Reference tier. That is the measurement that decides whether
   `r.Lumen.HardwareRayTracing.HitLighting.Allowed` can go to 1 on the 3070.

---

## 7. Dependencies — what must exist before a tier works

| Dependency | Needed for | Status in this install | Evidence |
|---|---|---|---|
| **DLSS plugin** (NVIDIA, from developer.nvidia.com, login-gated) | DLSS SR / RR / FG on Medium, High, Ultra | **ABSENT.** No `.uplugin` matches DLSS\|Streamline\|FSR\|XeSS\|NIS anywhere under `Engine/Plugins/`. | dir sweep of `Engine/Plugins` |
| **Streamline plugin** | DLSS RR, Reflex via Streamline | **ABSENT** (same sweep) | dir sweep |
| **Reflex plugin** | input-latency reduction | **PRESENT and enabled** in the `.uproject`. But it registers only `t.*` cvars (`t.EnableReflexInEditor`, `t.DisableLatencyMarkers`, `t.DisableCustomTickRateHandler`) plus a `ReflexMode` console command — there is no `r.Reflex.Enable`, and the project's `r.Streamline.Reflex.Enable=0` names a cvar that does not exist. | `Engine/Plugins/Runtime/Nvidia/Reflex/Source/Private/*.cpp` |
| **FSR plugin** | an FSR alternative to TSR on Low | **ABSENT.** Only a fallback if TSR is rejected. Not required. | dir sweep |
| **PCG plugin** | `pcg.Quality` in `sg.FoliageQuality` | not enabled in the `.uproject` → the 3 `pcg.Quality` keys are inert. Left in place to mirror the shipped file exactly. | `.uproject` plugin list |
| **SM5 shader cook** | the GTX 1080 Low tier | **NOT CONFIGURED.** `DefaultEngine.ini:15` removes `PCD3D_SM5`. Blocked for me — see §10. | `DefaultEngine.ini` |
| **GeForce driver ≥ 582.28** | the GTX 1080 at all | `BaseHardware.ini` `[GPU_NVIDIA Windows]` puts Maxwell (AdapterGeneration 272/288) on a deny list below 582.28. | `Engine/Config/BaseHardware.ini` |

**The DLSS situation is worse than "plugin missing."** `EAntiAliasingMethod`
(`Engine/Source/Runtime/Engine/Public/SceneUtils.h:44`) is:

```cpp
AAM_None, AAM_FXAA, AAM_TemporalAA, AAM_MSAA, AAM_TSR, AAM_SMAA, AAM_MAX
```

There is **no DLSS member**. So `r.AntiAliasingMethod=4` — set at
`DefaultEngine.ini:132` and `:236` — is **TSR**, not DLSS. The
`r.NGX.DLSSAA.Mode=2` line at `DefaultEngine.ini:238` sits next to it and does
nothing. The project is currently upscaling with TSR and the config comment
`; --- RENDER STACK (SM6 + DX12 required for RT/VSM/PT) ---` reads as though
DLSS is live. It is not. `r.AntiAliasingMethod=4` is now set in
`DefaultDeviceProfiles.ini` as well, so the value has one authority.

---

## 8. Can a device profile force a feature-level downgrade on the 1080?

**No. Not in this project, and not as a device-profile feature at all.**

Two independent reasons, in order of how hard they bind:

**(a) The mechanism does not exist.** The Windows selector
(`WindowsDeviceProfileSelectorModule.cpp`, read in full) has exactly one
selection step:

```cpp
// line 84
FString TmpProfileName = ProfileName + TCHAR('_') + GetSelectedDynamicRHIModuleName(false);
```

`GetSelectedDynamicRHIModuleName` returns the **RHI module name** — `"D3D12"` or
`"Vulkan"`. The profile is chosen on RHI, on VRAM/RAM heuristics, or overridden
by a Windows ConfigRules `Profile` variable (line 104). There is no
`+CVarsForGPU` key, no `DeviceMake`/`HardwareVersion` key, no
`[+Script/WindowsDeviceProfileSelector.WindowsDeviceProfileMatchingRules]`
section — the only `MatchingRules` section in the entire engine config tree is
the Android one at `BaseDeviceProfiles.ini:893`. So no device profile can even
*ask* for a feature level by GPU.

**(b) Even if it could ask, the shaders are not in the package.** The feature
level is decided at load time by which shader formats were cooked
(`D3D12TargetedShaderFormats`), not by a cvar. `FeatureLevel` appears in exactly
one place in this engine — `WindowsDynamicRHI.cpp:59`, reading
`[ImportedRHI] FeatureLevel` out of `GEngineIni`, which selects the RHI to
import, not a per-machine override. Setting any cvar in a device profile cannot
manufacture SM5 shaders that the cook did not produce.

**Consequence for the device profiles I wrote.** All four of LO's target GPUs
that can launch this build (4060, 5070, 5080, 3070) have RT cores, so a single
RHI-keyed `[Windows_D3D12 DeviceProfile]` enabling RT / Nanite / VSM is
**correct for every one of them**. The tier difference is entirely the `sg.*`
ladder. Nothing is lost by the absence of GPU-named stanzas — and writing
`Windows.RTX30xx`-style stanzas would have produced sections that the selector
enumerates at line 36-42 and then never selects: dead config that looks alive,
which is the exact defect class this document exists to prevent.

---

## 9. UNVERIFIED register

| # | Claim | Why unverified | How to close it |
|---|---|---|---|
| 1 | **Every FPS target in §3** | No benchmark exists in this project and the map's playable geometry is not built out. | §6c, on real park geometry, per machine |
| 2 | **RTX 5070 = 12 GB** | Cannot be read from this machine. LO's brief said "8GB-class like the 3070", which I could not confirm either way. | LO confirms, or `TotalAdapterMemory` on the actual 5070 box. If it really is 8 GB, move High off `TextureQuality@3` — `LimitPoolSizeToVRAM=0` is the danger. |
| 3 | **RTX 5080 = 16 GB** | Same. | Same |
| 4 | **All `PerfIndexThresholds_*` values** | `PerfIndexValues_` and the GPU perf index are only obtainable by running `scalability auto` on each physical machine. I left the shipped `18 42 115` in place rather than guess. | `scalability auto` on all 4 machines, then record and retune |
| 5 | **Whether the 3070 can afford `r.Lumen.HardwareRayTracing.HitLighting.Allowed=1`** | Not measurable without running it. Left **off** at the Reference tier as the conservative choice for 8 GB. | `stat unit` + `r.Shadow.Virtual.ShowStats 1`, A/B it (§6c step 6) |
| 6 | **Whether `TextureQuality@2` (800 MB) is the right pool for the 3070** | Same. | `stat streaming` vs. `r.Streaming.PoolSize` on the 3070. If it overflows, try `r.Streaming.PoolSizeForMeshes` to split the pool. |
| 7 | **Whether High/Ultra should use `TextureQuality@Cine` (3000 MB)** | Judgment call, untested. | Only after item 2 and 3 are confirmed |
| 8 | **Whether 5700X3D really is the stronger CPU for draw distance** | Inferred from cache size and core count, not measured. | Benchmark §4's two boxes with `r.ViewDistanceScale` swept 0.8→1.0 |
| 9 | **Whether the FSR plugin is wanted at all** | LO has not decided. TSR is the shipped default and needs no dependency. | LO's call |
| 10 | **That re-adding `PCD3D_SM5` would actually make the 1080 work** | Believed strongly (SM5 has `bSupportsLumenGI=true`), but the SM5 path in UE 5.8 is not something this project has ever cooked, and SM5 + Substrate + MegaLights + VSM together is exactly the combination with the most chance of a shader-compile failure. **Treat as likely-but-unproven.** | A cook with both formats, on a 1080 machine. This is the risky half of the recommendation in §10. |
| 11 | **The 8 GB 4060 running Lumen reflections at `sg.ReflectionQuality@1`** | I added 7 keys to the shipped `@1` block to switch them on; they are shipped `@2` keys, verified as real cvars, but their cost on a 4060 is unmeasured. | FPS check on the 4060 box |
| 12 | **Driver requirements for the 5070 / 5080** | `BaseHardware.ini` sets `SuggestedDriverVersion="591.86"` for "Turing and newer" but I could not verify what each Blackwell card is actually running. | Read it off the target machine |

---

## 10. Highest-value next action

**Re-enable the SM5 shader format in `Config/DefaultEngine.ini` and re-cook.**

```ini
[/Script/WindowsTargetPlatform.WindowsTargetSettings]
+D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
```

This is the only change that turns LO's stated Low tier from *"does not launch"*
into *"runs, without Nanite, without RT, without VSM, and with Substrate
degraded to one closure."* Every other item in this brief is tuning inside a
renderer that four of LO's five machines already have.

**Why this is first:** it is the only blocker in the entire spec that config
work cannot route around, it is a two-line change, and it is currently owned by
another agent. Every other tier I have already defined and verified.

**Caveat, stated honestly:** item 10 in the UNVERIFIED register applies. UE 5.8
ships SM5 as a supported shader platform with `bSupportsLumenGI=true`, but this
project has never cooked it, and SM5 combined with the project's Substrate
(4 closures), MegaLights and virtual texture setup is the combination most
likely to hit a shader-compile failure on a first cook. The RT/Nanite/VSM
fallback in §1 is certain; the *shippability* of a dual-format cook is not.
Budget time for a failed cook.

**Second, if the SM5 cook is refused:** the honest fallback is to change LO's
Low tier to an SM6 card without RT cores (GTX 1660, RTX 2050, RTX 2060 class)
and delete the 1080 from the spec. The `sg.*` level 0 block in
`DefaultScalability.ini` is already built for exactly that machine.

---

## 11. Files, and what is in them

| Path | Size | New? | Backup |
|---|---|---|---|
| `E:\GNight\Config\DefaultScalability.ini` | ~40 KB, 946 lines, 41 sections | **new** — did not exist | none needed |
| `E:\GNight\Config\DefaultDeviceProfiles.ini` | ~15 KB | **new** — did not exist | none needed |
| `E:\GNight\Research\SCALABILITY_TIERS.md` | this file | **new** | none needed |

Nothing pre-existing was modified. `DefaultEngine.ini` was **read only** and is
untouched — it carries another agent's `21:25:40` timestamp and its own
`.bak-20260925-212521` from earlier today, both left alone.

### Validation performed on the shipped ini

```
Keys checked against BaseScalability.ini at the same @level : 650
Hard invalid keys (exist at no level)                      : 0
Cross-level additions (real cvar, shipped at another level):  7
  -> all 7 are [ReflectionQuality@1] and are the shipped @2 reflection keys,
     promoted down to switch Lumen reflections on for the Medium tier.
     Disclosed inline in the ini, not hidden.
Keys appearing before any section header (orphans)          : 0
Comment lines using an unsupported character ('#')         : 0
```

The validator caught **three real bugs in my own first draft** — I had written
`r.Lumen.ScreenProbeGather.ShortRangeAO.ForegroundSampleRejectPower`, but the
shipped key is
`r.Lumen.ScreenProbeGather.ShortRangeAO.HorizonSearch.ForegroundSampleRejectPower`
(`BaseScalability.ini:352, 401, 448`). The missing `.HorizonSearch.` segment
made three keys silently dead. Fixed. This is the concrete argument for running
the validator on every config change rather than eyeballing the names — the
error was invisible on screen and would have shipped as three more lines of the
exact defect class this project already has four of.

### cvar provenance — every shipped cvar, with its registration site

| cvar | verified at |
|---|---|
| `r.RayTracing` | `Runtime/Renderer/Private/DeferredShadingRenderer.cpp:278` |
| `r.RayTracing.Shadows` | `Runtime/Renderer/Private/LightRendering.cpp:84` |
| `r.Lumen.HardwareRayTracing` | `Runtime/Renderer/Private/Lumen/LumenHardwareRayTracingCommon.cpp:17` |
| `r.Nanite.ProjectEnabled` | `Runtime/RenderCore/Private/RenderUtils.cpp:33` |
| `r.Shadow.Virtual.Enable` | `Runtime/Renderer/Private/VirtualShadowMaps/VirtualShadowMapArray.cpp:161` |
| `r.AntiAliasingMethod` | `Runtime/Engine/Private/SceneView.cpp:237` |
| `r.MSAACount` | `Runtime/Renderer/Private/SceneTextures.cpp:49` |
| `r.Streaming.PoolSize` | `Runtime/Engine/Private/Streaming/TextureStreamingHelpers.cpp:120` |
| `r.Streaming.LimitPoolSizeToVRAM` | `Runtime/Engine/Private/Streaming/TextureStreamingHelpers.cpp:226` |
| 8 more used in the `sg.*` blocks (`r.SSR.Quality`, `r.ShadowQuality`, `r.VolumetricFog`, `r.DistanceFieldAO`, `r.AOQuality`, `r.SkylightIntensityMultiplier`, `r.ViewDistanceScale`, `r.SkeletalMeshLODBias`, `r.MaterialQualityLevel`, `r.MaxAnisotropy`, `r.SSR.HalfResSceneColor`, `r.HeterogeneousVolumes.Allowed`, `r.SSS.*`, `r.SkyAtmosphere.*`, `r.MegaLights.*`, `r.Shadow.Virtual.*`, `r.Lumen.*`) | see §1 of `DefaultScalability.ini` — each block cites the shipped `BaseScalability.ini` level it came from, and the bulk pass validated all 650 at their own level |
| `AsyncTraceDelegateHitchThresholdMS` | pattern copied from `BaseDeviceProfiles.ini:229` `[WindowsClient DeviceProfile]` |

**Note on `BaseEngine.ini`:** the brief asked me to verify cvars there. They are
almost not in it — a sweep of all 4028 lines found **zero** occurrences of
`r.RayTracing`, `r.Lumen.HardwareRayTracing`, `r.Nanite.ProjectEnabled`,
`r.Shadow.Virtual.Enable` and most of the rest. In UE 5.8 these are registered
in C++, not declared in `BaseEngine.ini`. Verification was therefore done
against the engine's own C++ registration sites, which is a **stronger**
guarantee than an ini mention: an ini line proves someone *wrote* a value, a
`TAutoConsoleVariable` registration proves the cvar **exists**. The one file
that *is* authoritative for this work is `BaseScalability.ini`, because those
groups are applied by name and a name that is not in the shipped schema does
nothing.
