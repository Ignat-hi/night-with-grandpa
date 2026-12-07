# W99 — UE 5.9 Preview 2 plugin sweep (read-only)

Snapshot: **2026-12-06 19:08 +0500**. No files were edited by this lane.
Evidence: `_staging/b59_editor.log` (5.9 build attempt, 2026-11-30 20:30) plus source reads of
`E:\fortnite\UE_5.9\Engine\Source\...`. The working tree was being edited by other lanes while
this sweep ran (mtimes 18:57–19:05 on DLSS/Streamline files); statuses below are the 19:08 state.

---

## 1. Inventory — 9 plugin directories, 9 `.uplugin`

All nine declare `"EngineVersion": "5.8.0"` and `"Installed": true`. None declares
`EnabledByDefault` (engine default = true). `NightWithGrandpa.uproject` has
`"EngineAssociation": "5.9"` and explicitly enables DLSS, Streamline, DLSSMoviePipelineSupport
and StreamlineDLSSG; the rest load by default or as dependencies (NIS is not listed).

| Plugin | VersionName / Version | Source? | Binaries? | Modules | Notes |
|---|---|---|---|---|---|
| DLSS | 8.8.0-NGX310.9.1 / 68 | yes | 9 module DLLs + 4 third-party | 9 | CanContainContent; deps StreamlineNGXCommon |
| DLSSMoviePipelineSupport | 8.8.0 / 40 | yes | 1 module DLL | 1 | deps MovieRenderPipeline, DLSS, StreamlineNGXCommon |
| NIS | 8.8.0 / 22 | yes | 3 module DLLs | 3 | CanContainContent false |
| Streamline | 8.8.0 / 139 | **no** | **no** | **0** | Deprecated compatibility shim; `Hidden: true`; only depends on Core/DLSSG/DeepDVC/Reflex |
| StreamlineCore | 8.8.0-SL2.14.1 / 141 | yes | 8 module DLLs + 17 third-party DLLs | 8 | `Hidden: true` |
| StreamlineDLSSG | 8.8.0-SL2.14.1 / 141 | yes | 1 module DLL | 1 | deps StreamlineCore, StreamlineReflex |
| StreamlineDeepDVC | 8.8.0-SL2.14.1 / 141 | yes | 1 module DLL | 1 | deps StreamlineCore |
| StreamlineNGXCommon | 8.8.0 / 134 | yes | 1 module DLL | 1 | `Hidden: true` |
| StreamlineReflex | 8.8.0-SL2.14.1 / 141 | yes | 1 module DLL | 1 | deps StreamlineCore |

Every one of the **25 declared modules** has a build-rules file (checked individually), e.g.
`Plugins/StreamlineDLSSG/Source/StreamlineDLSSGBlueprint/StreamlineDLSSGBlueprint.build.cs`
(lowercase extension) and `Plugins/StreamlineReflex/Source/StreamlineReflexBlueprint/StreamlineReflexBlueprint.build.cs`.
**There is no binary-only Unreal module**: all module DLLs under `Binaries/Win64` are matched by
source + `.Build.cs` and will be recompiled. The ThirdParty DLLs (`sl.*.dll`, `nvngx_*.dll`,
`Plugins/StreamlineCore/Binaries/ThirdParty/Win64/...`) are NVIDIA runtime libraries, not Unreal
modules, and are not recompiled by design.

## 2. The real load gate is `EngineVersion`, not `Installed` (answers item 3)

`Installed` is not consulted by the compatibility check. The gate is the descriptor's
`EngineVersion`:

- `PluginManager.cpp:2787-2806` — `IsPluginCompatible()` parses `Descriptor.EngineVersion` and
  compares it with `FEngineVersion::CompatibleWith()`; on mismatch it logs *"Plugin 'X' requires
  engine version '5.8.0' and may not be compatible with the current engine version"* and returns
  false. `CompatibleWith` is built from `ENGINE_MAJOR/MINOR_VERSION`
  (`EngineVersion.cpp:202-207`), i.e. 5.9 here.
- `PluginManager.cpp:1911-1916` — if incompatible and `PromptToLoadIncompatiblePlugin()` returns
  false, the plugin is **skipped** (`"Skipping load of 'X'"`).
- `PluginManager.cpp:2811` — prompt text: *"The 'X' plugin was designed for build 5.8.0. Attempt
  to load it anyway?"*
- `MessageDialog.cpp:97-99` — for `YesNo` the default is **No**.
- `MessageDialog.cpp:157-170` — in unattended mode the dialog returns that default immediately.

Consequence for the 5.9 migration: **all nine plugins will prompt once each in an interactive
editor, and will be silently skipped in an unattended run** unless `EngineVersion` is updated to
`"5.9.0"` (or the prompt is answered Yes). This is independent of whether they compile.
Third-party mutant-DLL ABI is not a factor; only this descriptor check is.

## 3. Format-string sweep

### 3.1 The 5.9 rule (from engine source)

`FormatStringSan.h:304-324`, for `%d/%i/%x/%X/%u`:
- pointer-to-character → `DNeedsIntegerArg` (`:309-312`);
- anything that is not an **unscoped** enum, an integral, or a pointer → `DNeedsIntegerArg`
  (`:313-316`);
- `sizeof(Arg) > sizeof(int)` → `DNeedsSmallerIntegerArg` (`:317-320`).
`TIsIntegralEnum_V` is `UE::CUnscopedEnum<T>` (`:78`), and `CUnscopedEnum` requires
`CConvertibleTo<T,int>` (`Concepts/UnscopedEnum.h:10-12`) — so **all `enum class` are rejected**
even when 32-bit. Messages: `FormatStringSanErrors.inl:41-42`.
`UE_LOG`/`UE_CLOG` are checked (`LogMacros.h:339` calls `UE_VALIDATE_FORMAT_STRING`);
`FString::Printf`, `checkf`, `ensureMsgf`, `KismetExecutionMessage` are checked as the build log
demonstrates.

### 3.2 Confirmed by the 5.9 build (`_staging/b59_editor.log`)

18 `error C` lines total; the unique plugin sites are:

| Site | Defect | Status at 19:08 |
|---|---|---|
| `Plugins/StreamlineCore/Source/StreamlineBlueprint/Public/StreamlineLibrary.h:169` | `%d` with `int64(Value)` (instantiated `__int64`) | fixed to `%lld` |
| `.../StreamlineLibrary.h:203` | `%d` with `int64(Value)` | fixed to `%lld` |
| `Plugins/DLSS/Source/DLSSBlueprint/Private/DLSSLibrary.cpp:224` | `%d` with `int64(DLSSMode)` | fixed to `%lld` |
| `.../DLSSLibrary.cpp:727` | `%d` with `int64(DLSSMode)` | fixed to `%lld` |
| `Plugins/NIS/Source/NISBlueprint/Private/NISLibrary.cpp:176` | `%d` with `int64(NISMode)` | fixed to `%lld` |
| `Plugins/DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:901` | `%u` with `EDLSSQualityMode` (`enum class`, `DLSSUpscaler.h:23`) | fixed to `int32(DLSSQualityMode)` |

The log is **not exhaustive**: no link line exists for `UnrealEditor-DLSS`, `-DLSSBlueprint`,
`-NISBlueprint`, `-StreamlineBlueprint`, `-StreamlineRHI`, `-StreamlineCore`,
`-StreamlineDLSSG`, `-StreamlineDeepDVC` or `-StreamlineReflex`, i.e. those modules never
completed. The build failed at `Result: Failed (OtherCompilationError)` after 4607 s.

### 3.3 Additional sites found statically (all now cast in the working tree)

Same two classes, in modules the build never finished:

| Site | Defect | Current form |
|---|---|---|
| `DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:909` | `%d` + `EDLSSQualityMode` (ensureMsgf) | `int32(DLSSQualityMode)` |
| `.../DLSSUpscaler.cpp:1389, 1395, 1401, 1407` | `%u` + `EDLSSQualityMode Quality` | `int32(Quality)` |
| `DLSS/Source/DLSSBlueprint/Private/DLSSLibrary.cpp:158` | `%d` + `UDLSSMode` (`enum class : uint8`, `DLSSLibrary.h:46`) | `int32(InDLSSQualityMode)` |
| `StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:683` | `%d` + `sl::DLSSGStatus` (`enum class : uint32_t`, `sl_dlss_g.h:125`) | `static_cast<int32>(State.status)` |
| `StreamlineCore/Source/StreamlineRHI/Private/StreamlineRHI.cpp:1233` | `%u` + `sl::LogLevel` (`enum class : uint32_t`, `sl_core_types.h:267`) | `static_cast<uint32>(Preferences.logLevel)` |
| `.../StreamlineRHI.cpp:1235` | `%x` + `sl::PreferenceFlags` (`enum class : uint64_t`, `sl_core_types.h:520`) | `%llx` + `static_cast<uint64>(Preferences.flags)` |
| `.../StreamlineRHI.cpp:1251` | `%d` + `sl::Result` (`enum class`, `sl_result.h:32`) | `static_cast<int32>(Result)` |
| `StreamlineCore/Source/StreamlineRHI/Private/StreamlineAPI.cpp:101, 109, 113` | `%d` + `sl::Result` (`SupportedResult`, `VersionResult`, `RequirementsResult`) | `static_cast<int32>(...)` |
| `StreamlineCore/Source/StreamlineD3D11RHI/Private/StreamlineD3D11RHI.cpp:311` | `%d` + `sl::Result` | `static_cast<int32>(Result)` |
| `StreamlineCore/Source/StreamlineD3D12RHI/Private/StreamlineD3D12RHI.cpp:604` | `%d` + `sl::Result` | `static_cast<int32>(Result)` |

`DLSSUpscaler.cpp:901/909/1389/1395/1401/1407`, `DLSSLibrary.cpp:158` and the Streamline sites
were bare at the start of this sweep and were cast by the other lanes during it; none were in
the b59 log because those modules were not reached.

### 3.4 Verified safe — do not "fix"

- `sl::Feature` is `using Feature = uint32_t;` (`sl_core_types.h:221`), and `sl::BufferType` is
  `using BufferType = uint32_t;` (`:57`) — every `%u` with `feature`/`Tag.type` is fine.
- `NVSDK_NGX_Result` and `NVSDK_NGX_Feature` are C `typedef enum` (unscoped), see
  `nvsdk_ngx_defs.h:96` and `:186` — all `%u`/`%d` with `Result` in `NGXD3D11RHI.cpp`,
  `NGXD3D12RHI.cpp`, `NGXVulkanRHI.cpp`, `NGXRHI.cpp` are fine.
- `EPlayModeType` is `enum EPlayModeType : int` (unscoped) — `StreamlineRHI.cpp:362` `%u` fine.
- `bool` arguments (e.g. `StreamlineNGXCommon.cpp:26-32`, `DLSSEditor.cpp:46`) are integral,
  `sizeof == 1` — accepted.
- `uint32`/`int32` args (`Num()`, `Width()`, `ViewKey`, `GetFlags()`, NGX preset ints) fine;
  `View.GetViewKey()` is `uint32` (`SceneView.h:2072`); `StaleViews` are `uint32`.
- All `%lld` sites pair with `int64`; `%llx` at `StreamlineAPI.cpp:227` pairs with
  `uint64_t sdkVersion` (`:217`); `%llx` at `StreamlineRHI.cpp:1235` pairs with `uint64`.
- `%ld`/`%lu` in `StreamlineDXGISwapchainProxy.cpp:67,85,107,110,111` use `LONG`/`ULONG`
  (32-bit on Windows) — accepted.

A final scan of the current tree for integer-specifier format lines found **no remaining
64-bit-argument or scoped-enum site** in `Plugins/**/*.{cpp,h}` (no `.inl` exists outside
`Intermediate/`). The same build also failed on four project-test sites (out of this lane):
`Source/GrandpaNight/Tests/GNFearToolsTests.cpp:1663`, `GNLoadingScreenTests.cpp:1643`,
`GNModuleBoundaryTests.cpp:467`, `GNNThreatCollisionTests.cpp:1749`.

## 4. Version guards

No guard changes branch between 5.8 and 5.9. Greps for `UE_VERSION_AT_LEAST/OLDER_THAN/
NEWER_THAN(5,9)`, `ENGINE_MINOR_VERSION` compared with 9, `== 8`, `<= 8`, and
`UE_VERSION_NEWER_THAN(5,8,...)` return **zero** hits in plugin sources.

The only 5.8-boundary comparison is `DLSS/Source/DLSS/Private/DLSSUpscalerHistory.h:27`
`#if ENGINE_MAJOR_VERSION == 5 && ENGINE_MINOR_VERSION >= 8`, true on both 5.8 and 5.9.
The many `UE_VERSION_OLDER_THAN(5,8,0)` / `!UE_VERSION_OLDER_THAN(5,8,0)` pairs in DLSS,
NIS, NGXRHI/NGXVulkan/D3D11 and Streamline evaluate identically on 5.8 and 5.9 (e.g.
`DLSSDenoiser.cpp:18`, `DLSSUpscaler.cpp:767,1005`, `NGXD3D11RHI.cpp:305`, `NGXRHI.cpp:588`,
`StreamlineLibrary.cpp:257`, `StreamlineDLSSG.cpp:29,191,200,215,248`,
`StreamlineViewExtension.cpp:175,192,614`, `StreamlineRHI.cpp:892`).

Related landmine (not a 5.8→5.9 flip): `StreamlineCore/Source/StreamlineCore/Private/
StreamlineViewExtension.cpp:219` keeps a live
`checkf(UE_VERSION_OLDER_THAN(5,8,0) == true, TEXT("Slate callbacks ... not supported for UE 5.8+"))`
outside the matching `#if`. It is `checkf(false)` on both 5.8 and 5.9 whenever
`FStreamlineDXGISwapChainProxy::IsEnabled()` is false, i.e. a pre-existing non-shipping crash
path that 5.9 does not worsen.

## 5. UNVERIFIED

- **No 5.9 rebuild was run by this lane.** All "fixed" statuses are reads of the current working
  tree, not compile results. The last compile evidence is the 2026-11-30 log, which predates
  every fix listed here.
- The tree changed during the sweep (DLSS files 18:57–18:58, Streamline files 19:03–19:05);
  another lane's later edit could move a line number after 19:08.
- The exact failed/cancelled module set is inferred from missing `Link [x64] UnrealEditor-*`
  lines in `b59_editor.log`, not from an explicit UBT summary.
- The unattended skip behaviour is read from `MessageDialog.cpp:157-170`; it was not observed in
  a running 5.9 editor.
- Which of NIS / Hidden plugins actually load at runtime was not observed; inferred from
  `.uplugin` defaults and `.uproject` dependencies.
