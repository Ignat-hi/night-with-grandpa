# RV29 — Read-only review of the NVIDIA DLSS plugins (UE 5.8.3 → 5.9 migration)

Lane: **RV29**, read-only. Nothing outside this file was created, edited or deleted.
No UBT build, no editor, no automation run. Compile status is *inherited* from the migration
lane ("first green UE 5.9 Editor build"), not measured here; every claim below is about code,
verified by reading and by grep.

Date: 2026-12-06. Project: `E:\GNight`. Working tree is mid-migration.

## Scope actually read

| Area | Files |
|---|---|
| `Plugins/DLSS/Source/**` | all `.h`/`.cpp` under `DLSS/`, `DLSSBlueprint/`, `DLSSEditor/`, `DLSSUtility/`, `NGXRHI/`, `NGXD3D11RHI/`, `NGXD3D12RHI/`, `NGXVulkanRHI/`, `NGXVulkanRHIPreInit/`, and the two test files — every line |
| Build/tooling | all 11 `*.Build.cs` (incl. `ThirdParty/NGX/NGX.Build.cs`), `Plugins/DLSS/Config/FilterPlugin.ini` |
| Shaders | `CreateBiasCurrentColor.usf` (63), `VelocityCombine.usf` (192), `GBufferResolve.usf` (321) — every line |
| `Plugins/DLSSMoviePipelineSupport/**` | all `.h`/`.cpp`, `.uplugin`, `.Build.cs` |
| Manifests | `Plugins/DLSS/DLSS.uplugin`, `Plugins/DLSSMoviePipelineSupport/DLSSMoviePipelineSupport.uplugin` |

`Intermediate/` not reviewed (generated). `ThirdParty/NGX/Include/*` not reviewed (NVIDIA SDK
headers, not project logic); `NGX.Build.cs` and `NGX.tps` reviewed because the Build.cs is logic.

## Two premise corrections (from the lane brief)

1. **The `.uplugin` manifests no longer declare `"EngineVersion": "5.8.0"`.** In this working
   tree both are already `"5.9.0"` — `git diff --ignore-cr-at-eol` shows exactly that hunk in
   `Plugins/DLSS/DLSS.uplugin:16` and `Plugins/DLSSMoviePipelineSupport/DLSSMoviePipelineSupport.uplugin:16`.
   Nothing to report here; the migration lane has done it.
2. **The prior FormatStringSan lane changed 10 lines, not 11.** `git diff --ignore-cr-at-eol`
   over `Plugins/DLSS` shows 6 hunks in `DLSSUpscaler.cpp` (901, 910, 1389, 1395, 1401, 1407)
   and 4 in `DLSSLibrary.cpp` (158, 224, 727, 846) — 10 sites total. All 10 are semantically
   correct and are *not* re-reported: each cast matches its specifier (`%u`/`%d`/`%lld` with
   `int32`/`int64`), including the two `%lld` ↔ `int64(DLSSMode)` pairs at `DLSSLibrary.cpp:224`
   and `:727` and the `int32` casts at `:158`, `:846`, `DLSSUpscaler.cpp:901/910/1389/1395/1401/1407`.
   Restored verbatim: nothing to change in them.

Also noted while diffing: `Plugins/DLSS/Content/DLSSMacros.uasset` has a binary change in the
working tree (`81507 → 83076` bytes). Not part of this lane's scope; flagging so the migration
owner knows an asset was re-saved alongside the code.

---

# Findings

## P1 — functional bugs

### 1. Vulkan evaluates the bias-current-color mask with the wrong Y origin
`Plugins/DLSS/Source/NGXVulkanRHI/Private/NGXVulkanRHI.cpp:451-452`

```cpp
DlssEvalParams.InBiasCurrentColorSubrectBase.X = InArguments.SrcRect.Min.X;
DlssEvalParams.InBiasCurrentColorSubrectBase.Y = InArguments.DestRect.Min.Y;   // <-- wrong source
```

The X component uses the input rect and the Y component uses the **output** rect, in the same
two-line pair. The other two backends use the input rect for both components:
`NGXD3D11RHI.cpp:208-209` and `NGXD3D12RHI.cpp:258-259` both read `SrcRect.Min.X` **and**
`SrcRect.Min.Y`. The mask itself is created in input space: `BiasCurrentColorPass.cpp:81`
creates the texture at `InputViewRect.Size()` and `:110` binds it with a viewport derived from
`InputViewRect`. So on Vulkan the mask is sampled at the wrong row whenever the input and output
view rects have different `Min.Y` (split-screen / viewport-offset rendering; identical for DLAA,
where the rects are equal). This is backend-divergence evidence, not a style opinion: two
implementations agree and one differs, and the differing one mixes the two spaces in one pair.

Fix:
```cpp
DlssEvalParams.InBiasCurrentColorSubrectBase.Y = InArguments.SrcRect.Min.Y;
```

### 2. `GetQualityMode` falls through from `Auto` into `UltraQuality`
`Plugins/DLSS/Source/DLSS/Private/DLSSUpscalerModularFeature.cpp:410-420`

```cpp
case EDLSSUpscalerModularFeatureQuality::Auto:
{
    FDLSSUpscaler* Upscaler = GetUpscaler();
    if (Upscaler != nullptr)
    {
        return Upscaler->GetAutoQualityModeFromPixels(PixelCount);
    }
}                                        // no break / no return
case EDLSSUpscalerModularFeatureQuality::UltraQuality:     return EDLSSQualityMode::UltraQuality;
```

When the requested quality is `Auto` and `GetUpscaler()` returns null, control falls through to
the next case and silently answers `UltraQuality`. `GetQualityMode` is part of the
`IUpscalerModularFeature` surface (`PostConfigureViewFamily` calls it at `:328`), so a caller
that reaches it before the upscaler exists gets a plausible-looking wrong quality mode instead
of "unsupported". The earlier `GetUpscaler()` guard in `PostConfigureViewFamily` (`:312-316`)
does not protect the function itself, and any other caller of the interface has no such guard.

Fix — terminate the branch:
```cpp
case EDLSSUpscalerModularFeatureQuality::Auto:
{
    FDLSSUpscaler* Upscaler = GetUpscaler();
    if (Upscaler != nullptr)
    {
        return Upscaler->GetAutoQualityModeFromPixels(PixelCount);
    }
    return NullOpt;
}
```

### 3. The camera-cut `bReset` path asserts an invariant the code never establishes
`NGXD3D11RHI.cpp:240-244`, `NGXD3D12RHI.cpp:306-310`, `NGXVulkanRHI.cpp:193-197` (identical shape)

```cpp
if (InDLSSState->RequiresFeatureRecreation(InArguments))
{
    check(!InDLSSState->DLSSFeature || InDLSSState->HasValidFeature());
    InDLSSState->DLSSFeature = nullptr;
}

if (InArguments.bReset)
{
    check(!InDLSSState->DLSSFeature);        // <-- can be non-null
    InDLSSState->DLSSFeature = FindFreeFeature(InArguments);
}
```

`bReset` is the camera-cut flag: `DLSSUpscaler.cpp:885` computes
`bCameraCut = View.bCameraCut || !InputCustomHistoryInterface.IsValid()` and `:1078` assigns it
to `DLSSArguments.bReset`. `RequiresFeatureRecreation` (`NGXRHI.cpp:637-648`) only compares the
feature desc — it never looks at `bReset`. So on a camera cut where the desc is unchanged (the
common case: same viewport, same preset, same quality) the feature is deliberately *not*
released, `DLSSFeature` is non-null, and the `check` fires in any configuration where checks are
compiled in. Whether UE also invalidates `CustomTemporalAAHistory` on a camera cut (which would
make `DLSSState` fresh and hide the path) is **UNVERIFIED** — the UE source tree is not available
on this machine (`C:\Users\Ignat\UE5.8` is empty), so I could not confirm reachability. The code
defect stands regardless of that answer: the assert is not implied by anything the function
does, and it is one frame away from being hit by any caller that reuses a history across a cut.

Fix — the reuse path is what `FindFreeFeature` is for, so guard it instead of asserting:
```cpp
if (InArguments.bReset && !InDLSSState->DLSSFeature)
{
    InDLSSState->DLSSFeature = FindFreeFeature(InArguments);
}
```
and delete the `check(!InDLSSState->DLSSFeature);` in all three backends. This preserves the
"borrow a pooled feature on cut" optimisation and removes a dev-build crash.

---

## P2 — correctness / robustness

### 4. Driver-version members are uninitialized and are read on every failed startup path
`Plugins/DLSS/Source/DLSS/Public/DLSS.h:90-93`

```cpp
int32 MinSRDriverVersionMinor;   // no initializer
int32 MinSRDriverVersionMajor;
int32 MinRRDriverVersionMinor;
int32 MinRRDriverVersionMajor;
```

The only assignments are inside `if (NGXRHIExtensions)` in `DLSS.cpp:351-372`. `StartupModule`
returns before that block for every early-out: no dynamic RHI (`DLSS.cpp:153-158`), non-NVIDIA
GPU (`:184-188`), too-old Windows (`:190-199`), `r.NGX.Enable=0` (`:201-205`), unsupported
execution mode (`:206-210`), or a null `NGXRHIExtensions` (`:379-383`). On any of those,
`GetDLSSSRMinDriverVersion` / `GetDLSSRRMinDriverVersion` (`DLSS.cpp:521-532`) return
indeterminate values, and `UDLSSLibrary::TryInitDLSSLibrary` calls them unconditionally
(`DLSSLibrary.cpp:843-844`) after a successful module lookup — so a Blueprint calling
`Get DLSS Minimum Driver Version` on a machine that disabled NGX reads uninitialized memory.
`MinDLSSSRDriverVersionMajor` etc. in `DLSSLibrary.cpp:55-58` are zero-initialized, so the
defect is the overwrite with garbage, not a missing default at the consumer.

Fix:
```cpp
int32 MinSRDriverVersionMinor = 0;
int32 MinSRDriverVersionMajor = 0;
int32 MinRRDriverVersionMinor = 0;
int32 MinRRDriverVersionMajor = 0;
```

### 5. The "DLSS-SR binary not found" warning is gated on the DLSS-RR flag
`Plugins/DLSS/Source/NGXRHI/Private/NGXRHI.cpp:240-268`

```cpp
bool bDLSSSRBinaryWasFound = false;
bool bDLSSRRBinaryWasFound = false;
...
if (!bDLSSRRBinaryWasFound)          // line 260 — wrong flag
{
    UE_LOG(..., Warning, TEXT("NVIDIA NGX DLSS-SR binary %s was not found ..."), NGX_DLSS_SR_BINARY_NAME);
}
if (!bDLSSRRBinaryWasFound)          // line 265 — correct for RR
{
    UE_LOG(..., Warning, TEXT("NVIDIA NGX DLSS-RR binary %s was not found ..."), NGX_DLSS_RR_BINARY_NAME);
}
```

`bDLSSSRBinaryWasFound` is accumulated at `:252` and then never read. Consequences: a missing
`nvngx_dlss.dll` produces no warning when `nvngx_dlssd.dll` happens to be present, and a present
`nvngx_dlss.dll` produces a false "DLSS-SR binary was not found" warning when only RR is missing.
The log line names the SR DLL while the condition tests the RR one, which is the copy-paste tell.

Fix: `if (!bDLSSSRBinaryWasFound)` at line 260.

### 6. The Ultra Quality preset settings are read by the upscaler but cannot be configured
`Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h:168-170` and `:206-208`

```cpp
/** DLSS quality mode preset setting. ... */
// NOT IMPLEMENTED YET UPROPERTY(Config, EditAnywhere, Category = "DLSS-SR Settings", DisplayName = "DLSS Ultra Quality Preset", AdvancedDisplay)
    EDLSSPreset DLSSUltraQualityPreset = EDLSSPreset::Default;
...
// NOT IMPLEMENTED YET UPROPERTY(Config, EditAnywhere, Category = "DLSS-SR Settings", DisplayName = "DLSS Ultra Quality Preset", AdvancedDisplay)
    EDLSSRRPreset DLSSRRUltraQualityPreset = EDLSSRRPreset::Default;
```

The `UPROPERTY` macro is commented out, so neither member is serialized from
`DefaultEngine.ini` nor shown in Project Settings, yet `DLSSUpscaler.cpp:398` and `:440` read
them when `EDLSSQualityMode::UltraQuality` is used. They are permanently `Default`, so the
Ultra Quality path silently ignores the same per-quality preset mechanism every other mode
honours. The RR member's commented metadata is also copy-pasted from the SR block (wrong
category and display name — it says "DLSS-SR Settings").

Fix (restore the feature):
```cpp
UPROPERTY(Config, EditAnywhere, Category = "DLSS-SR Settings", DisplayName = "DLSS Ultra Quality Preset", AdvancedDisplay)
    EDLSSPreset DLSSUltraQualityPreset = EDLSSPreset::Default;
...
UPROPERTY(Config, EditAnywhere, Category = "DLSS-RR Settings", DisplayName = "DLSS-RR Ultra Quality Preset", AdvancedDisplay)
    EDLSSRRPreset DLSSRRUltraQualityPreset = EDLSSRRPreset::Default;
```
If Ultra Quality preset control is deliberately out of scope, the alternative is to delete both
members and return `EDLSSPreset::Default` / `EDLSSRRPreset::Default` at the two call sites — but
do not leave a dead member that reads like a setting.

### 7. D3D11/D3D12 constructors dereference the RHI pointer before the `ensure` that validates it
`NGXD3D11RHI.cpp:116-123`, `NGXD3D12RHI.cpp:123-132`

```cpp
FNGXD3D11RHI::FNGXD3D11RHI(...)
    : NGXRHI(Arguments)
    , D3D11RHI(CastDynamicRHI<ID3D11DynamicRHI>(Arguments.DynamicRHI))
    , Direct3DDevice(D3D11RHI->RHIGetDevice())          // deref before any check
    , Direct3DDeviceIMContext(D3D11RHI->RHIGetDeviceContext())
{
    ensure(D3D11RHI);                                    // too late
```
```cpp
FNGXD3D12RHI::FNGXD3D12RHI(...)
    : NGXRHI(Arguments)
    , D3D12RHI(CastDynamicRHI<ID3D12DynamicRHI>(Arguments.DynamicRHI))
{
    ID3D12Device* Direct3DDevice = D3D12RHI->RHIGetDevice(0);   // deref before ensure
    ensure(D3D12RHI);
```

If the cast ever fails, the constructor faults on a null pointer before the diagnostic runs —
the `ensure` can never report the condition it was written for. `FNGXVulkanRHI` stores its
pointer and checks elsewhere, so only these two are affected.

Fix: validate first, then dereference. For D3D12:
```cpp
ensure(D3D12RHI);
if (!D3D12RHI) { return; }             // leaves bNGXInitialized == false
ID3D12Device* Direct3DDevice = D3D12RHI->RHIGetDevice(0);
```
For D3D11 move `Direct3DDevice` / `Direct3DDeviceIMContext` out of the initializer list into the
body after `ensure(D3D11RHI)` and the same early return.

### 8. `EnableDLSSRR` dereferences console variables without the null checks its sibling uses
`Plugins/DLSS/Source/DLSSBlueprint/Private/DLSSLibrary.cpp:523-524`, `:534-569`

```cpp
static IConsoleVariable* CVarDLSSRREnable = IConsoleManager::Get().FindConsoleVariable(TEXT("r.NGX.DLSS.DenoiserMode"));
const bool bDLSSRREnabled = CVarDLSSRREnable->GetInt() != 0;     // unchecked
...
PreviousShadowDenoiser = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Shadow.Denoiser"))->GetInt();  // unchecked
IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.Reflections.ScreenSpaceReconstruction"))->GetInt(); // unchecked
```

`IsDLSSRREnabled` in the same file guards the identical lookup (`:608-609`:
`CVarDLSSDenoiserMode && (...)`), so the two functions disagree about whether the CVar can be
absent. In practice the RR-support early-out at `:516-520` makes the first lookup safe when RR
is supported, but the Lumen/shadow CVars are not guaranteed to exist in every renderer
configuration, and a null `FindConsoleVariable` result is a hard crash inside a Blueprint call.
Fix: use the guarded pattern from `:608-609` for all four lookups (or cache each pointer once and
bail out if any is null).

---

## P3 — diagnostics, dead code, cleanup

### 9. Dead local in `FDLSSState::RequiresFeatureRecreation`
`Plugins/DLSS/Source/NGXRHI/Private/NGXRHI.cpp:640`

```cpp
float NewUpscaleRatio = static_cast<float>(InArguments.SrcRect.Width()) / static_cast<float>(InArguments.DestRect.Width());
```
Computed, never read; the function only compares the feature desc. Remove the line (and the
unused division that can also divide by zero if `DestRect.Width()` is ever 0).

### 10. Unused shader-permutation class in the bias-current-color pass
`Plugins/DLSS/Source/DLSSUtility/Private/BiasCurrentColorPass.cpp:27`

```cpp
class FDilateMotionVectorsDimTest : SHADER_PERMUTATION_BOOL("DILATE_MOTION_VECTORS");
```
Grep over the whole plugin returns exactly one occurrence — its own declaration. It is a
copy of `FDilateMotionVectorsDim` from `VelocityCombinePass.cpp:30`, it is not part of any
`FPermutationDomain` (the pass has no permutation domain), and the name still says "Test".
Remove it.

### 11. The first `AddBiasCurrentColorPass` overload has no callers and duplicates the second
`Plugins/DLSS/Source/DLSSUtility/Private/BiasCurrentColorPass.cpp:68-129`,
`Plugins/DLSS/Source/DLSSUtility/Public/BiasCurrentColorPass.h:21-31`

Repo-wide grep for `AddBiasCurrentColorPass` finds exactly one call site —
`DLSSUpscaler.cpp:788` — and it passes a `FCustomDepthTextures`, i.e. the second overload
(`BiasCurrentColorPass.cpp:131`). The depth-texture overload is exported API with no consumer and
a near-identical body (same texture creation, same dispatch, only the stencil source and
`uint32` vs `uint8` offset differ). Remove both the declaration and the definition, or fold the
two into one with an overload for `FCustomDepthTextures`; keeping two copies is how the two
offset types drifted apart in the first place.

### 12. `Validate()`'s message states the opposite of the assertion
`Plugins/DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:242-246`

```cpp
checkf(OutputViewRect.Min == FIntPoint::ZeroValue,
    TEXT("The DLSS OutputViewRect %dx%d must be non-zero"), OutputViewRect.Min.X, OutputViewRect.Min.Y);
```
The condition asserts the rect **origin is zero** (required by NGX subrect semantics); the message
says the rect "must be non-zero" and prints the origin components as if they were a size. A
failure will send the next reader looking for a zero-sized viewport that is not the problem.

Fix:
```cpp
checkf(OutputViewRect.Min == FIntPoint::ZeroValue,
    TEXT("The DLSS OutputViewRect must have a zero origin, but its Min is (%d,%d)"),
    OutputViewRect.Min.X, OutputViewRect.Min.Y);
```

### 13. Both preset-parsing warnings name the wrong console variable
`Plugins/DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:254` and `:264`

The CVars are registered at `:48-49` as `r.NGX.DLSS.Preset` and at `:69-70` as
`r.NGX.DLSSRR.Preset`. Both warnings say `r.NGX.DLSS.DLSSPreset`, which does not exist. Fix line
254 to `r.NGX.DLSS.Preset` and line 264 to `r.NGX.DLSSRR.Preset`.

### 14. Wrong comment on the Ray Reconstruction creation branch
`Plugins/DLSS/Source/NGXVulkanRHI/Private/NGXVulkanRHI.cpp:211`

Inside `if (InArguments.DenoiserMode == ENGXDLSSDenoiserMode::DLSSRR)` the comment reads
`// DLSS-SR feature creation` while the code calls `NGX_VULKAN_CREATE_DLSSD_EXT1`. It is a
comment only, but it is the kind that makes the next reader mis-trace the fallback. Change to
`// DLSS-RR feature creation`.

### 15. The bias-current-color shader's viewport test is dead after its own clamp
`Plugins/DLSS/Shaders/Private/CreateBiasCurrentColor.usf:49-55`

```hlsl
uint2 PixelPos = min(DispatchThreadId + DepthStencil_ViewportMin, DepthStencil_ViewportMax - 1);
uint2 OutputPixelPos = BiasCurrentColor_ViewportMin + DispatchThreadId;
const bool bInsideViewport = all(PixelPos.xy < DepthStencil_ViewportMax);
BRANCH
if (!bInsideViewport) return;
```
After the `min`, `PixelPos < DepthStencil_ViewportMax` is unconditionally true, so the early-out
never fires. The clamp also changes the intended semantics: a thread outside the depth viewport
duplicates the last edge stencil value into the mask instead of writing 0. Today the dispatch and
the output texture are both the input view size (`BiasCurrentColorPass.cpp:81`, `:126`), so the
case cannot occur — but the two lines contradict each other.

Fix (write 0 outside the viewport, one obvious meaning):
```hlsl
uint2 PixelPos = DispatchThreadId + DepthStencil_ViewportMin;
float bIsResponsiveDLSSPixel = 0.f;
if (all(PixelPos < DepthStencil_ViewportMax))
{
    uint SceneStencilRef = StencilTexture.Load(int3((int2)PixelPos, 0)) STENCIL_COMPONENT_SWIZZLE;
    bIsResponsiveDLSSPixel = (SceneStencilRef == (uint)CustomOffset) ? 1.f : 0.f;
}
OutBiasCurrentColorTexture[OutputPixelPos] = bIsResponsiveDLSSPixel;
```

### 16. The dilated-motion-vector path in VelocityCombine is dead, by its own admission
`Plugins/DLSS/Source/DLSSUtility/Private/VelocityCombinePass.cpp:97-101` sets
`const bool bDilateMotionVectors = false;` with the comment "Eventually we should remove the
shader permutation but for now, we keep things the way they are in here". Consequences:
`FDilateMotionVectorsDim` (`:30`) is always false, `VelocityCombine.usf:28-32` and `:64-148`
(the whole `DILATE_MOTION_VECTORS` branch, including `TemporalJitterPixels` and the
`#error Fix me!` non-inverted-Z arm at `:126`) can never compile into a used permutation, and
`PassParameters->TemporalJitterPixels` (`:150`) is only read by that dead branch. No runtime
behaviour change either way; it is ~90 shader lines plus a permutation to remove. The comment
means this is a known decision, not an oversight — recorded here as an explicit cleanup task
rather than a defect.

### 17. Unreachable Arm64 branches in `NGX.Build.cs`
`Plugins/DLSS/Source/ThirdParty/NGX/NGX.Build.cs:19-51`

`IsSupportedWindowsPlatform` returns true only for `Target.Architecture == UnrealArch.X64`
(`:19-22`), and the entire body that calls `GetPlatformDir`/`GetLibDir` is inside
`if (IsSupportedWindowsPlatform(Target))` (`:58`). Therefore the `Arm64`/`Arm64ec` branches at
`:28-36` and `:43-51` are unreachable — their own comments say so ("will return false for arm
targets"). Either delete the branches (keeping the functions trivially returning `Win64`/`x64`),
or drop the architecture restriction in `IsSupportedWindowsPlatform` if Arm support is intended;
today the two halves of the file disagree.

### 18. Non-Windows builds register an empty dynamically-loaded module name
`Plugins/DLSS/Source/DLSS/DLSS.Build.cs:17-30` and `:106`

```cpp
return new string[] { "" };            // line 28
...
DynamicallyLoadedModuleNames.AddRange(SupportedDynamicallyLoadedNGXRHIModules(Target));
```
Every non-Windows target gets a single empty-string module name in
`DynamicallyLoadedModuleNames`. The module itself is Win64-only in the uplugin, so this is
currently unreachable, but an empty name is never a valid module and should not be emitted.

Fix: `return new string[] { };`

### 19. Movie Render Graph pass: unchecked cast, dead version guard comments, inconsistent token
`Plugins/DLSSMoviePipelineSupport/Source/DLSSMoviePipelineSupport/Private/Graph/Nodes/MovieGraphDLSSRenderPassNode.cpp`

- `:109-110` — `UMovieGraphDLSSRenderPassNode* ParentNode = Cast<UMovieGraphDLSSRenderPassNode>(InLayer.RenderPassNode); DLSSQuality = ParentNode->GetDLSSQuality();`
  The cast result is dereferenced without a null check. The instance is created only from this
  node type today (`CreateInstance`, `:196-200`), so it is a latent failure, but a one-line guard
  costs nothing:
  ```cpp
  if (UMovieGraphDLSSRenderPassNode* ParentNode = Cast<UMovieGraphDLSSRenderPassNode>(InLayer.RenderPassNode))
  {
      DLSSQuality = ParentNode->GetDLSSQuality();
  }
  ```
- `:14` and `:203` — `//#if !UE_VERSION_OLDER_THAN(5,7,0)` / `//#endif` are commented-out version
  guards whose bodies are *not* commented out: the graph headers are included unconditionally at
  `:15-20`, and the only real guard is around `GetNodeValidationErrors` at `:158`. The file
  therefore cannot build on < 5.7 despite the comments implying it can. Either restore the
  guards or delete the two comment lines.
- `:191-192` vs the classic setting `MoviePipelineDLSSSetting.cpp:83-84` — the graph path writes
  the filename argument `dlssQuality` with the value of `UEnum::GetValueAsString(DLSSQuality)`
  (e.g. `EMoviePipelineDLSSQuality::EMoviePipelineDLSSQuality_Performance`), while the classic
  path writes `dlss_quality` with the display name (`Performance`). Two output paths for the same
  feature now produce different tokens and different values. If parity is intended, use the
  display name and the same `dlss_quality` key; if not, say why in a comment.

### 20. Tooltip typo in the public Blueprint enum
`Plugins/DLSS/Source/DLSSBlueprint/Public/DLSSLibrary.h:40`

`"This platform doesn't not support DLSS at build time. ..."` — double negative, shown to
Blueprint users. Fix: `"This platform doesn't support DLSS at build time. ..."`.

---

# UNVERIFIED / deliberately not reported as defects

- **`FDLSSFeatureDesc::operator!=` (`NGXRHI.h:70-82`) ignores `SrcRect` entirely.** The desc
  stores `SrcRect`, and the debug string prints it, but equality compares only
  `DestRect.Size()`. Whether reusing an NGX feature across input-resolution changes (dynamic
  resolution at fixed output) is legal is a question for the NGX SDK, whose headers here
  (`Source/ThirdParty/NGX/Include/*`) do not state it. Marked UNVERIFIED; the code works for the
  fixed-screen-percentage configurations this project ships. Do not "fix" without the SDK spec.
- **Camera-cut history invalidation** (finding 3): whether UE releases
  `CustomTemporalAAHistory` on `View.bCameraCut` could not be checked because no UE source tree
  is present on this machine (`C:\Users\Ignat\UE5.8` exists but is empty). The assert defect is
  independent of the answer; reachability of a crash is what remains unproven.
- **All compile/format-string claims** rest on the migration lane's green 5.9 build, not on a
  build run in this lane (read-only). The 10 prior edits were verified by reading and by
  `git diff --ignore-cr-at-eol`, not by compiling.
- **`StreamlineNGXCommon` / `StreamlineDLSSG` plugins** are dependencies of these plugins but
  are outside the lane's scope and were not reviewed.

# Method / evidence

- `git diff --ignore-cr-at-eol --stat -- Plugins/DLSS Plugins/DLSSMoviePipelineSupport` and the
  per-hunk diff (10 content hunks; the rest of the working-tree `M` entries are LF→CRLF only).
- Repo-wide greps for `AddBiasCurrentColorPass` (3 files: declaration, definition, one call site),
  `FDilateMotionVectorsDimTest` (1 occurrence), `MinSRDriverVersion|MinRRDriverVersion`
  (assignment and read sites), `FindConsoleVariable` in `DLSSLibrary.cpp`.
- Engine-path probe: `ls C:/Users/Ignat/UE5.8` → empty, so engine-side verification of the
  camera-cut history behaviour is impossible in this lane.
- No file was modified except this report; no build, editor, or test was run.

Found 20 issue(s). Ready for implementer.
