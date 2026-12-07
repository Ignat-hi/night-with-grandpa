# w99 — Config audit against UE 5.9

**Date:** 2026-12-06 · **Mode:** READ-ONLY · **Authority:** `E:\fortnite\UE_5.9\Engine\Source`, `E:\fortnite\UE_5.9\Engine\Config`, plus `E:\GNight\Plugins` for plugin cvars.
**Scope:** all six `E:\GNight\Config\*.ini` files, plus the stale section in `E:\GNight\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini` (the brief's item 4).
**No project file was edited.** This report is the only file created.

---

## 0. Counts by verdict

| Verdict | Count | Items |
|---|---|---|
| VALID (no action) | 25 checks | listed in §3 |
| DEPRECATED | 1 | MCP settings section in the Saved per-user ini (§2) |
| REMOVED | 3 | `EngineSettings.ProjectSettings`/ProjectID · `r.Shadow.Virtual.ResolutionLevel` · `RecastNavMesh.AgentStepHeight` |
| RENAMED | 1 | `gc.AssetClusteringEnabled` → `gc.AssetClustreringEnabled` (engine-side typo) |
| INVALID (wrong config category) | 1 | `[/Script/UnrealEd.ProjectPackagingSettings]` in DefaultEngine.ini |
| INERT | 1 | `+ConsoleKeys=ё` |
| STALE COMMENT | 2 | "Engine: UE 5.8" headers (2 files) · drifted line pointers in comments |
| UNVERIFIED | 2 | DefaultEditor.ini field-by-field audit · load-time logging of the `ё` key |

Nothing in `Config/` was found to break the 5.9 build at boot. Three keys are silently dead, one key is in a file the owning class never reads, and one class section does not exist in 5.9.

---

## 1. The ten most important findings

| # | Project file:line | Setting / value | Engine evidence (5.9) | Verdict | Recommended action |
|---|---|---|---|---|---|
| 1 | `Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini:3910-3914` | `[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]` + `ServerUrlPath=/mcp`, `ServerPortNumber=8000`, `bAutoStartServer=True`, `bEnableToolSearch=True` | Remap entry `Engine\Config\ConfigRedirects.ini:29-30`; warning path `ConfigCacheIni.cpp:1674-1693`; remap applied to the loaded section at `ConfigCacheIni.cpp:2011-2017`; current class `UCLASS(MinimalAPI, config=EditorPerProjectUserSettings)` at `ModelContextProtocolSettings.h:32`, properties `:44`/`:62`/`:66`/`:82`; new section already used by `BaseEditorPerProjectUserSettings.ini:1024` | **DEPRECATED** (functional via remap, warns every load) | Rename the header to `[/Script/ModelContextProtocol.ModelContextProtocolSettings]`; keep all four keys. See §2. Do not apply from this lane. |
| 2 | `Config\DefaultEngine.ini:745-746` | `[/Script/EngineSettings.ProjectSettings]` · `ProjectID=63f6fd9b-29b7-42ca-96ea-489cf0f17e44` | `UProjectSettings` does not exist: 0 files with a hit across `Engine\Source`. `ProjectID` is a property of `UGeneralProjectSettings` (`UCLASS(config=Game, defaultconfig)` `GeneralProjectSettings.h:12`, property `:48`). The engine reads it from `[/Script/EngineSettings.GeneralProjectSettings]` in **GGameIni**: `StudioTelemetry.cpp:85`; consumers `EngineAnalytics.cpp:251`, `EngineAnalyticsSessionSummary.cpp:217`. Canonical section: `BaseGame.ini:73` | **REMOVED** (section class absent; key never loads) | Move the key to `Config\DefaultGame.ini` under `[/Script/EngineSettings.GeneralProjectSettings]`. Until then analytics/telemetry report an empty ProjectID. |
| 3 | `Config\DefaultEngine.ini:758` | `gc.AssetClusteringEnabled=True` | Engine registers `gc.AssetClustreringEnabled` (sic): `UObjectClusters.cpp:34-37`; base sets it `False` at `BaseEngine.ini:1755`. This section is applied as **console variables** at `LaunchEngineLoop.cpp:2832` (`ECVF_SetByProjectSetting`), so the project's spelling creates a dummy and the real cvar stays at base `False` | **RENAMED** (silent no-op; intent not applied) | Change the key to `gc.AssetClustreringEnabled=True`, with a comment that the engine spelling is misspelled. `gc.ActorClusteringEnabled=True` on `:759` is correctly spelled and works. |
| 4 | `Config\DefaultEngine.ini:408` | `r.Shadow.Virtual.ResolutionLevel=2` | 0 exact-name hits across `Engine\Source`, `Engine\Config`, `Engine\Plugins`, `GNight\Plugins`; same sweep returns 15 hits for the real sibling `r.Shadow.Virtual.Enable` (instrument proven). The project's own `DefaultDeviceProfiles.ini:108-111` already records it as nonexistent and inert | **REMOVED** (dead cvar) | Delete line 408. |
| 5 | `Config\DefaultEngine.ini:837` | `AgentStepHeight=45.000000` under `[/Script/NavigationSystem.RecastNavMesh]` | No `AgentStepHeight` property on `ARecastNavMesh`/`ANavigationData`. The class has `AgentMaxStepHeight` — itself `UE_DEPRECATED(all)` in favour of `NavMeshResolutionParams` (`RecastNavMesh.h:831-833`; generation default `:570`) — plus radius/height/max-slope (`:843`/`:847`/`:851`). The step height actually read is `FNavAgentProperties::AgentStepHeight` (`NavigationTypes.h:460`) inside the SupportedAgents entry | **REMOVED** (ghost key; inert) | Delete `:837`. The live value is `AgentStepHeight=45.000000` in the SupportedAgents entry at `:930`, which is valid. |
| 6 | `Config\DefaultEngine.ini:6-8` | `[/Script/UnrealEd.ProjectPackagingSettings]` · `BuildConfiguration=PPBC_Development` · `UsePakFile=True` | The owning class is `UCLASS(MinimalAPI, config=Game, defaultconfig)` at `ProjectPackagingSettings.h:178`, so it never reads `DefaultEngine.ini`. The real section lives in `Config\DefaultGame.ini:8`, which documents this exact rule at `:21-22`. Effective values currently equal the engine defaults (`BaseGame.ini` packaging defaults: Development, pak on), so no behaviour change today | **INVALID** (wrong config file; values coincide with defaults) | Delete the two keys from DefaultEngine.ini. If they must be pinned, add them deliberately to `DefaultGame.ini`; moving them changes nothing now but stops the file lying. |
| 7 | `Config\DefaultInput.ini:91` | `+ConsoleKeys=ё` | `FKey::ImportTextItem` accepts any token as the key name and returns true (`InputCoreTypes.cpp:1493-1507`); `EKeys` contains no key named `ё` (0 files with a hit under `Runtime\InputCore`), so the entry imports as an FKey with no key details and can never match a physical key. `+ConsoleKeys=Tilde` on `:90` already binds the physical key that produces `ё` on a Russian layout | **INERT** | Delete line 91. |
| 8 | `Config\DefaultScalability.ini:5` · `Config\DefaultDeviceProfiles.ini:5` | `Engine: UE 5.8 (C:\Users\Ignat\UE5.8\UE_5.8)` | The project is now on UE 5.9 at `E:\fortnite\UE_5.9`; the comments are 5.8 metadata | **STALE COMMENT** | Update the header text; no runtime effect. |
| 9 | `Config\DefaultEngine.ini:928` · `Config\DefaultDeviceProfiles.ini:110-111` · `Config\DefaultDeviceProfiles.ini:40` | `44/192` comment vs `:930 AgentHeight=196.000000` · "in DefaultEngine.ini line 244" vs actual `:408` · "BaseDeviceProfiles.ini line 893" vs 5.9 `:936` | 5.9 re-check: `BaseDeviceProfiles.ini:936` is still the only MatchingRules section in the engine tree (Android), so the claim holds and only the pointer drifted; the Windows selector line `:104` and regex lines `:33-34`/`:84` cited elsewhere in that file are still exact | **STALE COMMENT** | Update the three pointers; the underlying claims are correct. |
| 10 | `Config\DefaultEngine.ini:884-931`, `:882` | NavigationSystemV1 keys; `bForceRebuildOnLoad=True`; SupportedAgents `44/196` | All keys exist (`NavigationSystem.h:317-429`); `!SupportedAgents`/`+SupportedAgents` map to `FNavDataConfig`/`FNavAgentProperties` (`NavigationTypes.h:446`, `AgentStepHeight:460`, `PreferredNavData:468`, `FNavDataConfig:518`, `DefaultQueryExtent:532`, `NavDataClass:537`); `bForceRebuildOnLoad` is a real `UPROPERTY(config)` (`NavigationData.h:574`, reader `:692`) | **VALID** | None. Doc note: this file's `PreferredNavData=` is a real 5.9 field; the `AGENTS.md` claim that it is not is stale for 5.9. |

---

## 2. ModelContextProtocol deprecation — verdict and minimal fix

**Verdict: DEPRECATED, not broken.** The values still load.

**Mechanism (measured):**
- `Engine\Config\ConfigRedirects.ini:29-30` contains a `[SectionNameRemap]` entry:
  `/Script/ModelContextProtocolEngine.ModelContextProtocolSettings=/Script/ModelContextProtocol.ModelContextProtocolSettings`.
- `ConfigCacheIni.cpp:2011-2017` looks up every section header against that map, calls `WarnAboutSectionRemap` (`:1674-1693`) and then **loads the section under the new name**. The file header states the design: remaps apply on load, saving writes the new names.
- The plugin's own `DefaultModelContextProtocol.ini:1-2` ships only a `[CoreRedirects] +ClassRedirects=`, which redirects class paths, not config section names — that is why the redirect alone did not silence the warning.

**Keys:** all four still exist on the current class — `ServerUrlPath` (`ModelContextProtocolSettings.h:44`), `ServerPortNumber` (`:62`), `bAutoStartServer` (`:66`), `bEnableToolSearch` (`:82`). `BaseEditorPerProjectUserSettings.ini:1024-1025` already uses the new section name.

**Minimal correct fix (NOT applied):** in `E:\GNight\Saved\Config\WindowsEditor\EditorPerProjectUserSettings.ini`, rename the header on line 3910 to

```
[/Script/ModelContextProtocol.ModelContextProtocolSettings]
```

and leave lines 3911-3914 exactly as they are. Opening the editor and saving settings achieves the same rewrite. **No project `Config\DefaultEditorPerProjectUserSettings.ini` and no project `Config\ConfigRedirects.ini` are needed** — neither file exists today, and the engine already ships the remap. The per-user class is `config=EditorPerProjectUserSettings` (`:32`); the only project-scoped MCP class is `UModelContextProtocolProjectSettings` (`:94`, `config=Game`) and it holds only `Instructions`, none of these four keys.

---

## 3. Valid checks (no action)

- **Maps** `DefaultEngine.ini:1-4` — `UCLASS(config=Engine, defaultconfig)` `GameMapsSettings.h:100`; the three keys exist in the same header.
- **WindowsTargetSettings** `:12-48` — `UCLASS(MinimalAPI, config=Engine, defaultconfig)` `WindowsTargetSettings.h:44`; every key exists (`AudioMaxChannels:99`, `DefaultGraphicsRHI:55`, `RayTracingMode:79`, etc.).
- **RendererSettings + SystemSettings** `:50-407` — all engine-owned keys exist; the section is applied as cvars at `LaunchEngineLoop.cpp:2829`.
- **DLSS / Streamline / Reflex cvars** `:410-578` — all registrations found in `E:\GNight\Plugins` (`DLSSUpscaler.cpp:41/49`, `DLSSDenoiser.cpp:38`, `StreamlineDLSSG.cpp:46/109/120`, `StreamlineReflex.cpp:34/42/74`). Note: plugin binary compatibility with 5.9 is out of this lane.
- **AudioSettings** `:617-713` — `UCLASS(config=Engine, defaultconfig)` `AudioSettings.h:125`; `QualityLevels` `:210`; `FAudioQualitySettings::DisplayName` `:85`, `MaxChannels` `:90`. `AudioMaxChannels=32` (`:26`) is a WindowsTargetSettings property and is fine.
- **AndroidFileServer** `:723-735` — class exists (`UCLASS(Config = Engine, DefaultConfig)`), all keys verified in its header.
- **ShaderPlatformConfig VULKAN_SM6** `:737-739` — section format built by `RHIShaderPlatformConfig.cpp`; keys in `ShaderPlatformConfigSettings.h:32/36`.
- **HardwareTargeting** `:748-752` — all four keys in `HardwareTargetingSettings.h:52/56/60/64`.
- **AudioPlatformSettings per-object section** `:754-755` — `UPlatformSettings` is `UCLASS(Abstract, perObjectConfig)` (`PlatformSettings.h:57`) and the manager names the object `AudioPlatformSettings_Windows` (`PlatformSettingsManager.cpp:66`); `[ObjectName ClassName]` is exactly the per-object section format. `DecodeCacheSettings` is a real property (`AudioPlatformSettings.h:41`, struct `:9`).
- **GarbageCollectionSettings** `:759` — `gc.ActorClusteringEnabled=True` is correctly spelled and works.
- **PhysicsSettings** `:761-764` — `UCLASS(config=Engine)`; `PhysicsPrediction` fields all match.
- **TextureEncodingProjectSettings** `:766-773` — class and every key exist; enum values `High` and `Enabled_256KB` exist.
- **Engine section** `:775-797` — `UEngine` is `UCLASS(abstract, config=Engine, defaultconfig, transient, MinimalAPI)` `Engine.h:725`; `DefaultPhysMaterialName` and `GameUserSettingsClassName` exist.
- **RecastNavMesh valid keys** `:835-836`, `:838`, `:882` — radius/height/max-slope and `bForceRebuildOnLoad` all exist.
- **NavigationSystemV1** `:884-931` — every key exists; agent fields map as listed in finding 10.
- **DeviceProfiles registration** `DefaultDeviceProfiles.ini:127-129` — selector regex `^%s_(\w+) DeviceProfile$` (`WindowsDeviceProfileSelectorModule.cpp:33-34`) and RHI suffix `:84` still match `Windows_D3D12` / `WindowsEditor_D3D12`; schema matches `BaseDeviceProfiles.ini:6-7`.
- **Windows_D3D12 / WindowsEditor_D3D12 headers** `:169-181` — `DeviceType`, `BaseProfileName`, `bIsVisibleForAssets` all exist (`DeviceProfile.cpp:28`).
- **Five `+CVars`** `:184`, `:265`, `:296`, `:297`, `:366` — all exist in 5.9: `r.RayTracing`, `r.Nanite.ProjectEnabled` (`RendererSettings.h:720`), `r.AntiAliasingMethod`, `r.MSAACount`, `AsyncTraceDelegateHitchThresholdMS`.
- **Absent-cvar comment claims** `:100-112` — re-verified for 5.9: `r.RayTracing.Denoiser`, `r.RayTracing.Denoiser.Mode`, `r.SkyLightQuality`, `r.Lumen.Quality`, `r.Shadow.Virtual.HardwareOmniShadowMaps`, `r.Shadow.Virtual.ResolutionLevel`, `r.MegaLights.Enable` (real name `r.MegaLights.EnableForProject`, `RendererSettings.h:657`) all return 0 exact hits. The comments are still accurate.
- **Scalability keys** `DefaultScalability.ini` — all **195** project keys exist in 5.9 `BaseScalability.ini` (211 keys); no missing key at any level.
- **Scalability group/comment claims** — 11 groups still; retired `sg.*` names still absent; `sg.LandscapeQuality` still Android-only (no `[LandscapeQuality@N]` group).
- **InputSettings** `DefaultInput.ini:1-88` — all keys exist (`InputSettings.h:40-232`); Enhanced Input class paths valid; `DefaultViewportMouseCaptureMode=CapturePermanently_IncludingInitialMouseDown` valid (`EngineBaseTypes.h:47`).
- **AssetManagerSettings** `DefaultGame.ini:1-7` — `UCLASS(config = Game)` `AssetManagerSettings.h:81`; `PrimaryAssetTypesToScan` `:96`; `FPrimaryAssetTypeInfo` fields exist.
- **ProjectPackagingSettings in DefaultGame.ini** `:8-164` — correct file for a `config=Game` class; `bGenerateChunks:265`, `FullRebuild:230`, `DirectoriesToAlwaysCook:568`, `StageAsUFS:591`, `StageAsNonUFS:599` all exist.
- **DefaultEditor SharedProfiles schema** `:1-6` — `USharedProfiles` exists (`AssetViewerSettings.h:320`), `Version` is a property (`:334`).

---

## 4. UNVERIFIED

1. **`+ConsoleKeys=ё` load-time logging.** The import semantics are proven (`FKey::ImportTextItem` accepts the token; no such registered key), but whether the config loader additionally logs a warning for it was not observed. No 5.9 editor/process was run in this lane.
2. **`DefaultEditor.ini` field-by-field audit.** 58,470 B of engine preview-scene profiles; the section class and `Version` key are verified, but the ~200 field names of each profile were not individually checked against `AssetViewerSettings.h`. Low risk: the editor rewrites this file itself.
3. **Plugin binary compatibility.** All DLSS/Streamline/Reflex cvar names exist in the project's plugin *source*; whether the 5.8-built plugin binaries load and register them under 5.9 is a plugin-sweep question, not a config one.

**Method note.** Zero-hit claims use exact fixed-string searches over `Engine\Source`, `Engine\Config`, `Engine\Plugins` and `GNight\Plugins`; where a name could be a prefix of a longer cvar, a name-boundary lookahead was used, and the `r.Shadow.Virtual.ResolutionLevel` zero was proven with a same-sweep positive control (`r.Shadow.Virtual.Enable`, 15 hits). Config-category claims are derived from each class's `UCLASS(config=...)`; runtime effect was not observed in a running 5.9 process.
