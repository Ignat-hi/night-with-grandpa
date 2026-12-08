# Config audit against UE 5.9 — 2026-12-07

**Lane:** read-only audit of `E:\GNight\Config\*.ini`. **Only write:** this file. No project edits, no build, no editor, no commits.
**State:** HEAD `b0cb55e`; engine UE 5.9, CL 60738873; engine source `E:\fortnite\UE_5.9\Engine`.
**Scope:** section classes, key existence (UPROPERTY / cvar), 5.9 re-defaults, 5.8-era comments, cross-section duplicate keys, and the `DefaultGame.ini` always-cook/stage rules. Gameplay values (agent size, quality tiers) were **not** judged.

**Method.** Every non-comment key in every active `Config/*.ini` was checked against (a) the 5.9 header of the class that owns its section, (b) the 5.9 cvar registration site, or (c) the actual 5.9 runtime log `_staging/testrun_w99e1_nullrhi.log` (the E1 suite run of 2026-12-07). Backups (`.bak-*`) are inactive and were excluded.

---

## 0. Count

| Severity | Count |
|---|---|
| HIGH | **0** |
| MEDIUM | **3** |
| LOW | **4** |
| INFO | **2** |
| UNVERIFIED | **1** (register, §5) |

No section class was removed in 5.9. No key in any section is a **renamed** 5.9 property. Two keys are **not properties at all** (dead), one 5.9 default **changed under a comment that says it did not**, and one 5.9 runtime **import failure** is proven in the log.

---

## 1. Files

| File | Lines | Bytes | Read by engine? |
|---|---:|---:|---|
| `Config/DefaultEngine.ini` | 938 | 53 487 | yes |
| `Config/DefaultGame.ini` | 172 | 11 537 | yes |
| `Config/DefaultInput.ini` | 91 | 9 483 | yes |
| `Config/DefaultScalability.ini` | 1 008 | 42 381 | yes |
| `Config/DefaultDeviceProfiles.ini` | 443 | 27 240 | yes |
| `Config/DefaultEditor.ini` | 6 | 58 470 | editor only |

Excluded, inactive: `DefaultDeviceProfiles.ini.bak-20260926-032934`, `DefaultEngine.ini.bak-20260925-212521`, `DefaultEngine.ini.bak-20260925-2255`, `DefaultEngine.ini.bak-editorlane-20260925-231753`, `DefaultScalability.ini.bak-20260926-032934`.

---

## 2. Findings table

| # | Sev | File:line | Finding | Action |
|---|---|---|---|---|
| F1 | MEDIUM | `DefaultGame.ini:9` | `ProjectID` fails to import in the 5.9 runtime — dashed GUID is not the format the 5.9 importer takes. Log-proven. | Re-author in the format the editor writes; verify the boot error is gone |
| F2 | MEDIUM | `DefaultGame.ini:5` | AssetManager scan rule for `GameFeatureData` uses 3 fields that do not exist in 5.9 (`Directory`, `RecursivePaths`, `SpecificRules`); the real field is `Directories`, and recursion lives inside `Rules`. The rule scans nothing. | Rewrite the entry in the 5.9 field syntax |
| F3 | MEDIUM | `DefaultEngine.ini:167-178`, `:401` | `r.Lumen.HardwareRayTracing` was **re-defaulted 0 → 1** in 5.9 and **gained `ECVF_Scalability`**; three comments in this file assert the opposite, and `:401`'s "the project default of 1 now lives in DefaultScalability.ini" names a line that exists nowhere. | Needs owner: decide the boot default, then correct the comments |
| F4 | LOW | `DefaultEngine.ini:9` | `r.GraphicsAdapter=0` is not a `UWindowsTargetSettings` property. It is an RHI cvar; in this section it is never read. | Remove, or move to `[SystemSettings]` only if adapter pinning is actually wanted (value 0 = adapter #0, possibly the iGPU) |
| F5 | LOW | `DefaultEngine.ini:582` | `bEnableNonProductionBinariesInShipping=True` is not a property of the installed DLSS plugin (8.8.0-NGX310.9.1); dead key. The value is a shipping-content flag in plugin versions that define it. | Remove (or set False if a future plugin re-adds it) |
| F6 | LOW | `DefaultEngine.ini:849-852` | The navmesh comment states two measurements later refuted by this project's own receipts: `L_TowerNight` "does NOT bake" and `L_HomeDawn` "does NOT bake … never produced a polygon". Both were artefacts; Tower and Home do bake. The setting (`bForceRebuildOnLoad`) stays; the justification text is wrong. | Correct the comment, keep the setting |
| F7 | LOW | `DefaultEngine.ini` (several) | 5.8-era line pointers, all shifted by 5.9: `IndirectLightRendering.cpp:93/:104` → `:97/:108`; `LumenHardwareRayTracingCommon.cpp:32-40` → `:19-31`; `NavigationData.h:559-562/:680` → `:571-574/:692`; `DeferredShadingRenderer.cpp:277` → `:285-290`; `RenderUtils.cpp:36` → `:34-40`; `SceneUtils.h:46-53` → `:44-54`; `BaseScalability.ini` "lines 24-34" → `:25-35` | Re-point, or mark as historical |
| F8 | INFO | `DefaultScalability.ini:27`, `:58` | Comments label facts as "UE 5.8"; the facts are **still true in 5.9** (the 11-group list is unchanged; `EAntiAliasingMethod` still has no DLSS member). Version label only. | Optionally s/5.8/5.9/ |
| F9 | INFO | `DefaultEditor.ini:1`, `:5` | Section, key and the three profile names are all valid in 5.9 (`USharedProfiles`, `Version=ApplyNewGridMaterial`, `Epic Headquarters` / `Grey Wireframe` / `Grey Ambient`). Profile **values** not field-by-field diffed (editor-only). | None; see §5 |

---

## 3. Findings in detail

### F1 — MEDIUM — `ProjectID` does not import in 5.9

- `Config/DefaultGame.ini:9`
  ```
  ProjectID=63f6fd9b-29b7-42ca-96ea-489cf0f17e44
  ```
- 5.9 runtime, measured in this session:
  - `_staging/testrun_w99e1_nullrhi.log:1362`
    `ImportText (ProjectID): Missing opening parenthesis: 63f6fd9b-29b7-42ca-96ea-489cf0f17e44`
  - `_staging/testrun_w99e1_nullrhi.log:1363`
    `LogObj: Error: LoadConfig (/Script/EngineSettings.Default__GeneralProjectSettings): import failed for ProjectID in: 63f6fd9b-29b7-42ca-96ea-489cf0f17e44`
- 5.9 truth:
  - `Runtime/EngineSettings/Classes/GeneralProjectSettings.h:48` — `FGuid ProjectID;` (the section is right).
  - `Runtime/CoreUObject/Private/UObject/PropertyStruct.cpp:314` — struct properties import through `Struct->ImportText(...)`.
  - `Runtime/CoreUObject/Private/UObject/Class.cpp:3492-3499` — the native `ImportTextItem` hook is used only when `StructFlags & STRUCT_ImportTextItemNative`, which is set from `TStructOpsTypeTraits` at `Class.cpp:3324-3327`.
  - **No `TStructOpsTypeTraits<FGuid>` exists in the 5.9 tree** — `rg "TStructOpsTypeTraits<\s*FGuid"` over `Engine/Source` and `Engine/Intermediate` returns **0 hits**; `Misc/Guid.h` ends with only `TCanBulkSerialize`, `DECLARE_INTRINSIC_TYPE_LAYOUT` and `TIsPODType`. `FGuid::ImportTextItem` (`Misc/Guid.cpp:37-54`) therefore is **not wired** into config import in 5.9, and the generic USTRUCT text path requires parentheses — exactly the error logged.
- Reference formats:
  - Generic USTRUCT text (what `UScriptStruct::ImportText` parses): `ProjectID=(A=1677131163,B=699876042,C=2531936412,D=4042358340)`, derived from the same GUID (`A=0x63F6FD9B`, `B=0x29B742CA`, `C=0x96EA489C`, `D=0xF0F17E44`).
  - The engine's project generator writes the 32-hex form `ProjectID=<32 hex>` (`Editor/GameProjectGeneration/Private/GameProjectUtils.cpp:2247` uses `OutProjectID.ToString()`, default `EGuidFormats::Digits`, `Guid.h:325`), and the engine's own `Source/Programs/LiveLinkHub/Config/DefaultGame.ini:21` carries `ProjectID=914C155297C9471A9E34100517697A75`. Whether that form imports in 5.9 is `UNVERIFIED` (the missing traits suggest it cannot; the generatated template suggests Epic believes it does).
- **Recommended action:** set the Project ID once from the editor (Project Settings → About → Project ID → set → save) and take whichever format the editor writes; then confirm the `import failed for ProjectID` line is gone from the next boot log. The current dashed value is preserved for reference: `63F6FD9B-29B7-42CA-96EA-489CF0F17E44`.
- Not proven 5.8-specific: no UE 5.8 tree exists on this machine, so whether 5.8 accepted the dashed form is `UNVERIFIED`. What is proven is that **5.9 rejects it**.

### F2 — MEDIUM — the `GameFeatureData` AssetManager rule cannot scan

- `Config/DefaultGame.ini:5`
  ```
  +PrimaryAssetTypesToScan=(PrimaryAssetType="GameFeatureData",AssetBaseClass="/Script/GameFeatures.GameFeatureData",bHasBlueprintClasses=True,bIsEditorOnly=False,Directory="/Game",RecursivePaths=True,SpecificRules=None)
  ```
- 5.9 truth — `Runtime/Engine/Classes/Engine/AssetManagerTypes.h`:
  - `:137 FName PrimaryAssetType` ✓
  - `:153 bool bHasBlueprintClasses` ✓
  - `:162 bool bIsEditorOnly` ✓
  - `:184 TArray<FDirectoryPath> Directories;` — **`Directory` does not exist**; the field is `Directories`, and a `FDirectoryPath` entry is `(Path="…")`.
  - `:193 FPrimaryAssetRules Rules;` — **`SpecificRules` does not exist**; recursion is `Rules=(…,bApplyRecursively=True,…)`.
  - **`RecursivePaths` does not exist** anywhere in the struct.
- The engine's own syntax, `Engine/Config/BaseGame.ini:254`:
  ```
  +PrimaryAssetTypesToScan=(PrimaryAssetType="Map",AssetBaseClass=/Script/Engine.World,bHasBlueprintClasses=False,bIsEditorOnly=True,Directories=((Path="/Game/Maps")),SpecificAssets=,Rules=(Priority=-1,ChunkId=-1,bApplyRecursively=True,CookRule=Unknown))
  ```
- **Consequence:** the entry registers a `GameFeatureData` type with an **empty** directory list, so it cannot discover anything under `/Game`; the `"no rule for assets of type GameFeatureData"` LoadError it was written to suppress can return, and GameFeatureData assets will not be scanned.
- **Recommended action:** rewrite `Directory="/Game",RecursivePaths=True,SpecificRules=None` as `Directories=((Path="/Game")),SpecificAssets=,Rules=(Priority=-1,ChunkId=-1,bApplyRecursively=True,CookRule=Unknown)`.
- Note: no `Unknown property` warning for this line appears in the 5.9 log, so struct import drops the unknown keys silently — the same "silent no-op that reads like a fix" class the config files elsewhere document.

### F3 — MEDIUM — `r.Lumen.HardwareRayTracing`: 5.9 re-defaulted it and changed its flags

- `Config/DefaultEngine.ini:167-171` (quoted):
  ```
  ; NO REGRESSION - THE DEFAULT IS THE SAME NUMBER. The cvar is registered at
  ; LumenHardwareRayTracingCommon.cpp:32-40 with default 0 and flags
  ; ECVF_RenderThreadSafe only, notably WITHOUT ECVF_Scalability, so no [Group@N]
  ; in DefaultScalability.ini can carry it (and none tries - that file only sets
  ; r.Lumen.HardwareRayTracing.HitLighting.Allowed).
  ```
- `Config/DefaultEngine.ini:401`:
  ```
  ; The project default of 1 now lives in DefaultScalability.ini instead.
  ```
- 5.9 truth — `Runtime/Renderer/Private/Lumen/LumenHardwareRayTracingCommon.cpp:19-31`:
  ```
  static TAutoConsoleVariable<int32> CVarLumenUseHardwareRayTracing(
      TEXT("r.Lumen.HardwareRayTracing"),   // :20
      1,                                     // :21  <-- default is now 1
      ...
      ECVF_Scalability | ECVF_RenderThreadSafe   // :31  <-- ECVF_Scalability is now present
  );
  ```
- The project sets the cvar **nowhere**: `rg -n "^r\.Lumen\.HardwareRayTracing=" Config/*.ini` returns no line (only comments, plus `r.Lumen.HardwareRayTracing.HitLighting.Allowed` in `DefaultScalability.ini:205/:255/:304`). So the pre-settings value is now the **engine default 1**, where the file says it is 0. The file also contradicts itself: `:176-177` says "The value was 0 before this removal and is 0 after it", while `:401` says "the project default of 1".
- This is a 5.9 re-default of a cvar the project deliberately does **not** author, not a rename. `UC` note: the sibling comment in `DefaultDeviceProfiles.ini:196` cites `LumenHardwareRayTracingCommon.cpp:19`, which is the correct 5.9 pointer — the two files disagree.
- **Recommended action:** needs owner. Either (a) accept the 5.9 boot default of 1 and rewrite `:167-178`/`:401` to say so, or (b) if 0 is the intended pre-settings value, have `GNGameUserSettings` write it at `ECVF_SetByGameSetting` during init. **Do not** pin it in `[SystemSettings]`: at 0x05 it would outrank the menu, which is exactly the failure this block was written to fix.
- `UNVERIFIED`: the 5.8 side of the comparison (no UE 5.8 tree on disk). The 5.9 side above is measured.

### F4 — LOW — `r.GraphicsAdapter` is a dead key in this section

- `Config/DefaultEngine.ini:8-9`
  ```
  [/Script/WindowsTargetPlatform.WindowsTargetSettings]
  r.GraphicsAdapter=0
  ```
- 5.9 truth: `UWindowsTargetSettings` has no such property (the section sweep over `Developer/Windows/WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h` finds 27 of 28 keys; this is the only miss). `r.GraphicsAdapter` is a **cvar**, registered at `Runtime/RHI/Private/RHI.cpp:72-81`, default `-1`, flags `ECVF_ReadOnly | ECVF_RenderThreadSafe`, with documented values `-2` first eligible, `-1` favour non-integrated (default), `0` adapter #0. No engine `.ini` sets it.
- **Consequence:** the line is never read. If it were moved to `[SystemSettings]` unchanged, `0` would select **adapter #0**, which is not necessarily the discrete GPU; the engine default `-1` exists precisely to avoid that. This is why "move it" is not an automatic fix.
- **Recommended action:** delete the line. If a specific adapter must be pinned, that is a separate, owner-level decision with the `-1/-2/0…` semantics in hand.

### F5 — LOW — `bEnableNonProductionBinariesInShipping` is dead in the installed DLSS plugin

- `Config/DefaultEngine.ini:579-583`
  ```
  [/Script/DLSS.DLSSSettings]
  bEnableDLSSInEditorViewports=True
  bEnableDLSSInPlayInEditorViewports=True
  bEnableNonProductionBinariesInShipping=True
  NVIDIANGXApplicationId=0
  ```
- 5.9 truth: `Plugins/DLSS/DLSSSettings.h` declares 34 `Config` properties; the names present are `NVIDIANGXApplicationId` (`:115`), `bEnableDLSSInEditorViewports` (`:139`), `bEnableDLSSInPlayInEditorViewports` (`:143`), plus the preset/binary-path properties. `rg -n "bEnableNonProductionBinariesInShipping" Plugins --glob '*.h' --glob '*.cpp'` returns **0 hits across all project plugins**. Plugin descriptor: `Plugins/DLSS/DLSS.uplugin` — `8.8.0-NGX310.9.1`, `EngineVersion 5.9.0`.
- **Recommended action:** remove the line. The `True` value is the hazard-shaped part: in plugin versions that do define the property it controls whether non-production NGX binaries ship. It is inert today; it would become live (and wrong) if a future plugin upgrade re-adds the property. Delete it rather than leave `True`.

### F6 — LOW — the navmesh justification comment contains two refuted measurements

- `Config/DefaultEngine.ini:849-852` (quoted):
  ```
  ;   L_ParkNight    Recast bounds z[20,560]     bakes on load   (3 build lines)
  ;   L_FactoryNight Recast bounds z[10,940]     bakes on load   (2 build lines)
  ;   L_TowerNight   Recast bounds z[-20,2210]   does NOT bake   (0 build lines)
  ;   L_HomeDawn     Recast bounds [0,0,0,0,0,0] does NOT bake  (0 build lines)
  ```
  and `:855-857`: "Home never produced a polygon at all, so the antagonist stood inert…".
- Current project receipts contradict both red rows:
  - `L_TowerNight` **does** bake — `_staging/pie_L_TowerNight.log:3218` `RebuildAll building NavData … agent radius 44.0`, in the world the log registers as `L_TowerNight` at `:3215`.
  - `L_HomeDawn` **does** bake — 418/441 on-mesh at z=0.0 (`_staging/homecol_final4.json:10`); the old `no-floor: 1681` was `project_point_to_navigation`'s `query_extent` defaulting to `(0,0,0)`, not missing collision.
- The setting itself (`bForceRebuildOnLoad=True`, `:888`) is authored on `ANavigationData` (`NavigationData.h:571-574`, a `config` UPROPERTY) and this section is the supported place for it — the value stays.
- **Recommended action:** replace the four-row measurement block and the "never produced a polygon" sentence with the current state (all four levels bake; coverage for Tower still `UNVERIFIED`), so the next reader is not taught a retracted diagnosis.

### F7 — LOW — stale 5.8 line pointers (batch)

All of these are `file:line` drift between 5.8 and 5.9; the facts they support were re-checked and still hold.

| Where | Comment says | 5.9 actual |
|---|---|---|
| `DefaultEngine.ini:108-109` | `IndirectLightRendering.cpp:93` / `:104` | `:97` `TEXT("r.DynamicGlobalIlluminationMethod"), 0`; `:108` `TEXT("r.ReflectionMethod"), 2` |
| `DefaultEngine.ini:167-168` | `LumenHardwareRayTracingCommon.cpp:32-40`, default 0, no `ECVF_Scalability` | `:19-31`, default **1** at `:21`, `ECVF_Scalability \| ECVF_RenderThreadSafe` at `:31` (see F3) |
| `DefaultEngine.ini:120` | `[SystemSettings] (line 260)` | `[SystemSettings]` is `:386` |
| `DefaultEngine.ini:388` | `DeferredShadingRenderer.cpp:277` (r.RayTracing read-only) | registration `:285-290`; name `:286`, default 0, `ECVF_RenderThreadSafe \| ECVF_ReadOnly` |
| `DefaultEngine.ini:392` | `RenderUtils.cpp:36` (r.Nanite.ProjectEnabled read-only) | block `:34-40`; name `:35`, default 1, `ECVF_ReadOnly \| ECVF_RenderThreadSafe` |
| `DefaultEngine.ini:860-867` | `NavigationData.h:559-562` and `:680` | doc `:571-572`, `UPROPERTY(config…)` `:573`, `uint32 bForceRebuildOnLoad : 1;` `:574`; `NeedsRebuildOnLoad` `:692` |
| `DefaultScalability.ini:22-23` | groups "lines 24-34" | `Engine/Config/BaseScalability.ini:25-35` (11 groups) |
| `DefaultScalability.ini:54` | `SceneUtils.h:46-53` | `:44-54` (`enum EAntiAliasingMethod`, no DLSS member) |

Verified-and-correct pointers (no action): `DefaultEngine.ini:776` `Engine.h:1405` `DefaultPhysMaterialName`; `:781` `UnrealEngine.cpp:3675-3683`; `:901-913` `NavigationSystem.cpp:4463`, `:5971`, `WITH_EDITOR` block `:1061-1072`; `:617` `AudioSpeakers.h:5-16`; `:483/:491` `DLSSSettings.h:29`/`:53`.

### F8 — INFO — 5.8 version labels that are still factually true

- `DefaultScalability.ini:27` `;  * GROUPS THAT DO NOT EXIST IN UE 5.8 …` — still true in 5.9: `sg.ShadowResolution`, `sg.PostProcessAAQuality`, `sg.FoliageLODDistance`, `sg.LandscapeQuality` have **0 hits** in `Engine/Config/BaseScalability.ini`.
- `DefaultScalability.ini:58` `;     anti-aliasing METHOD in UE 5.8; …` — still true: `EAntiAliasingMethod` in 5.9 (`SceneUtils.h:44-54`) ends `AAM_TSR=4`, `AAM_SMAA=5`, `AAM_MAX`; no DLSS member.
- **Action:** cosmetic relabel only.

### F9 — INFO — `DefaultEditor.ini` is structurally valid in 5.9

- `Config/DefaultEditor.ini:1` section `[/Script/AdvancedPreviewScene.SharedProfiles]`; `:5` `Version=ApplyNewGridMaterial`; three entries named `Epic Headquarters`, `Grey Wireframe`, `Grey Ambient`.
- 5.9 truth: `USharedProfiles` is `UCLASS(config = Editor, defaultconfig)` (`Editor/AdvancedPreviewScene/Public/AssetViewerSettings.h:319-330`) and is read at `AssetViewerSettings.cpp:121-124`, `:206-224`. The three names match `UDefaultEditorProfiles::DefaultProfileName/EditingProfileName/GreyAmbientProfileName` exactly (`AssetViewerSettings.cpp:11-13`). `EProfileConfigVersion::ApplyNewGridMaterial` exists and is the current migration gate (`AssetViewerSettings.cpp:211-224`).
- Values not diffed field-by-field against `FPreviewSceneProfile`'s 5.9 initializers — editor-only, zero runtime effect. See §5.

---

## 4. Section-by-section verification (what came back clean)

### `Config/DefaultEngine.ini` — 17 sections, 292 keys, 2 dead

| Section | Keys | Missing | 5.9 authority |
|---|---:|---:|---|
| `GameMapsSettings` | 3 | 0 | `EngineSettings/Classes/GameMapsSettings.h` |
| `WindowsTargetSettings` | 28 | **1** (F4) | `WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h` |
| `RendererSettings` | **182** | **0** | `Engine/Classes/Engine/RendererSettings.h` (178 `ConsoleVariable` metas + plain property names) |
| `SystemSettings` | 13 | 0 | all 13 applied in the 5.9 log, one hit each (`testrun_w99e1_nullrhi.log:672-684`): 2 engine cvars + 11 DLSS/Streamline cvars |
| `DLSS.DLSSSettings` | 4 | **1** (F5) | `Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h` |
| `StreamlineRHI.StreamlineSettings` | 1 | 0 | `Plugins/StreamlineCore/Source/StreamlineRHI/Public/StreamlineSettings.h` |
| `Engine.AudioSettings` | 5 | 0 | `Engine/Classes/Sound/AudioSettings.h` (`+QualityLevels` struct included) |
| `AndroidFileServerEditor.AndroidFileServerRuntimeSettings` | 12 | 0 | `Engine/Plugins/Runtime/AndroidFileServer/.../AndroidFileServerRuntimeSettings.h` |
| `ShaderPlatformConfig VULKAN_SM6` | 2 | 0 | `RenderCore/Private/ShaderPlatformConfig.cpp:82-83` (`GET_CONFIG_BOOL`) |
| `HardwareTargeting.HardwareTargetingSettings` | 4 | 0 | `Editor/HardwareTargeting/Public/HardwareTargetingSettings.h`; `Desktop`/`Maximum` valid |
| `AudioPlatformSettings_Windows AudioPlatformSettings` | 1 | 0 | `Engine/Classes/Sound/AudioPlatformSettings.h`; section format per `PlatformSettingsManager.cpp:66` |
| `Engine.GarbageCollectionSettings` | 2 | 0 | cvars, not UPROPERTYs: `gc.AssetClustreringEnabled` `CoreUObject/Private/UObject/UObjectClusters.cpp:36`; `gc.ActorClusteringEnabled` `Engine/Private/Level.cpp:97` (the sweep reports 2 "misses" only because it was given no class header — instrument artefact, not a finding) |
| `Engine.PhysicsSettings` | 3 | 0 | `PhysicsEngine/PhysicsSettings.h` + `PhysicsCore/Public/PhysicsSettingsCore.h` |
| `Engine.TextureEncodingProjectSettings` | 7 | 0 | `TextureEncodingSettings.h` / `TextureEncodingSettingsPrivate.h`; `High`, `Enabled_256KB`, `ECompilerVersion::Default` valid |
| `Engine` | 2 | 0 | `Engine.h:1405` (`DefaultPhysMaterialName`), `GameUserSettingsClassName` |
| `NavigationSystem.RecastNavMesh` | 4 | 0 | `NavigationData.h:574` (`bForceRebuildOnLoad`), `RecastNavMesh.h`, `NavigationTypes.h` |
| `NavigationSystem.NavigationSystemV1` | 19 + agent struct | 0 | `NavigationSystem/Public/NavigationSystem.h`; `DataGatheringMode=Instant` valid (`Engine/Classes/AI/Navigation/NavigationTypes.h:72-77`) |

Other value checks: `RayTracingMode=Full` (`ETargetSettingsRaytracingRuntimeMode::Full` exists), `Compiler=Default` (`ECompilerVersion`), `DefaultBackBufferPixelFormat=4` (`A2B10G10R10`), `r.AntiAliasingMethod=4` (`AAM_TSR`), `DefaultAudioCompressionType=PCM`, `VoiPSampleRate=Normal24000Hz`, `ConnectionType=USBOnly`, `WorkingColorSpaceChoice=sRGB`. `SpatializationPlugin`/`ReverbPlugin=Resonance Audio`: the plugin exists in 5.9 at `Engine/Plugins/Runtime/ResonanceAudio/ResonanceAudio.uplugin` (`EnabledByDefault: true`, FriendlyName `Resonance Audio`).

### `Config/DefaultGame.ini`

- `[/Script/UnrealEd.ProjectPackagingSettings]` is the **correct** section even though 5.9 moved the class: `ProjectPackagingSettings.h:190-192` `OverrideConfigSection` forces `/Script/UnrealEd.ProjectPackagingSettings`, and the class is still `config=Game` (`:178`).
- 12 packaging keys verified as properties: `bGenerateChunks`, `FullRebuild`, `BuildConfiguration` (`PPBC_Development`, enum `:18/:27`), `UsePakFile`, `DirectoriesToAlwaysStageAsNonUFS`, `DirectoriesToAlwaysStageAsUFS`, `DirectoriesToAlwaysCook`.
- `GeneralProjectSettings` — `ProjectID` fails (F1).
- `AssetManagerSettings` — rule fields wrong (F2).

### `Config/DefaultInput.ini`

27 unique settings keys, **0 missing** against `InputSettings.h` + `PlayerInput.h`. `+AxisConfig`/`-AxisConfig` entries match `FInputAxisProperties` (`PlayerInput.h:98-125`: `DeadZone`, `Sensitivity`, `Exponent`, `bInvert`) and the 5.9 `BaseInput.ini` entry shape. The `-AxisConfig` + `+AxisConfig` pairs are the intended replace idiom, not duplicates.

### `Config/DefaultScalability.ini`

41 `[Group@N]` sections. **0** project keys are absent from `Engine/Config/BaseScalability.ini`. Seven keys are set at `[ReflectionQuality@1]` (`r.Lumen.Reflections.DownsampleFactor`, `.MaxRoughnessToTraceForFoliage`, `.ScreenSpaceReconstruction.MinWeight`, `.ScreenSpaceReconstruction.NumSamples`, `r.Lumen.ScreenProbeGather.MaxRoughnessToEvaluateRoughSpecularForFoliage`, `r.Lumen.TranslucencyReflections.FrontLayer.Allow`, `.Enable`) and are documented in-file as cross-level; they exist elsewhere in the base file. No `ECVF_Scalability`-refused entry was found.

### `Config/DefaultDeviceProfiles.ini`

- `[DeviceProfiles]` `+DeviceProfileNameAndTypes=Windows_D3D12,Windows` / `WindowsEditor_D3D12,Windows` matches the 5.9 selector contract (`WindowsDeviceProfileSelectorModule.cpp:15-108`; `BaseDeviceProfiles.ini:6-12`).
- Profile properties `DeviceType`, `BaseProfileName`, `bIsVisibleForAssets` all exist (`DeviceProfile.h:32-67`).
- 10 unique `+CVars` names across the profiles; **none** intersects the 82 `dummy variable created` lines in the 5.9 boot log — i.e. every device-profile cvar applied to a real cvar (or a plugin cvar deferred to its later registration).

---

## 5. UNVERIFIED register

| # | What | Why it cannot be checked now | Named check |
|---|---|---|---|
| U1 | The **5.8 side** of every "changed in 5.9" statement (F3, F5, F7) | There is no UE 5.8 tree on this machine: `E:\fortnite` contains only `DeliverAtAllCosts`, `Fortnite`, `UE_5.9`; `C:\Users\Ignat\UE5.8` is an empty directory | Diff the same registrations against a UE 5.8 engine tree (or a 5.8 boot log) |
| U2 | `DefaultEditor.ini` profile **values** vs 5.9 defaults | Editor-only asset-viewer lighting; no runtime effect; a field-by-field diff of three serialized profiles against `FPreviewSceneProfile`'s 5.9 initializers was not performed | Open the Asset Viewer in 5.9 and compare, or diff the three entries against `AssetViewerSettings.h`'s `FPreviewSceneProfile` defaults |
| U3 | Which ProjectID text form the 5.9 importer actually accepts (32 hex vs struct literal) | The source path says struct literal (no native traits); the engine's own generator writes 32 hex. Cannot run the editor in this lane | Set the value via Project Settings, save, read back the written line, and confirm no `import failed for ProjectID` in the next boot log |
| U4 | `L_TowerNight` navmesh **coverage / island count** | Unchanged open item; the recorded bake band disagrees with the ground floor | `showdebug navigation` in PIE on `L_TowerNight` |

---

## 6. `DefaultGame.ini` always-cook / always-stage rules (task item 5)

Confirmed against the shipped layout on disk (all 8 target directories exist):

| Rule | Line | Target | On disk |
|---|---:|---|---|
| `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")` | `:70` | `Audio/Voice` | OK |
| `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Generated")` | `:88` | `Audio/Generated` | OK |
| `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Music")` | **`:114`** | `Audio/Music` | OK |
| `+DirectoriesToAlwaysCook=(Path="/Game/Audio/Music")` | **`:148`** | `Content/Audio/Music` | OK |
| `+DirectoriesToAlwaysCook=(Path="/Game/GrandpaNight/Cutscenes")` | `:149` | `Content/GrandpaNight/Cutscenes` | OK |
| `+DirectoriesToAlwaysCook=(Path="/Game/GN_Character")` | `:150` | `Content/GN_Character` | OK |
| `+DirectoriesToAlwaysCook=(Path="/Game/GrandpaNight/PhysicalMaterials")` | `:151` | `Content/GrandpaNight/PhysicalMaterials` | OK |
| `+DirectoriesToAlwaysStageAsUFS=(Path="../CutsceneScripts")` | `:171` | `CutsceneScripts` | OK |

The audio lane's citations **`:148`** and **`:114`** are exact. All eight keys are real `UProjectPackagingSettings` properties (verified in the 5.9 header). The leading `../` convention (relative to `Content\`, not the project root) is unchanged by the 5.9 migration.

---

## 7. Duplicate-key scan (task item 2d)

- **Cross-section duplicates in `DefaultEngine.ini`:** exactly two.
  - `r.AntiAliasingMethod` — `[/Script/Engine.RendererSettings]:266` = `4`, `[SystemSettings]:387` = `4`.
  - `r.PathTracing` — `RendererSettings:236` = `False`, `SystemSettings:403` = `False`.
  Both pairs carry **the same value**, so the "which section wins" question has no behavioural consequence today. `[SystemSettings]` is applied after the renderer section at boot; the log confirms `Set CVar [[r.AntiAliasingMethod:4]]` and `[[r.PathTracing:0]]` (`testrun_w99e1_nullrhi.log:672-673`). Not the `SupportedAgents` class of bug.
- **Duplicate section headers:** none in any file.
- **Intra-section repeated keys:** only array appends, all intentional — `+D3D12TargetedShaderFormats` (DefaultEngine), `+DirectoriesToAlwaysCook` / `+DirectoriesToAlwaysStageAsNonUFS` (DefaultGame), `+DeviceProfileNameAndTypes` and `+CVars` (DefaultDeviceProfiles), `±AxisConfig` (DefaultInput).
- **No wrong-section-wins bug found.** The navmesh `SupportedAgents` values live in the correct `NavigationSystemV1` section (`:935-936`), and `SupportedAgentsMask` (`:937`) is a `UNavigationSystemV1` property (`NavigationSystem.h:429`) — correct where it sits.

---

## 8. Evidence index

- Project config: `Config/DefaultEngine.ini` (938 lines), `Config/DefaultGame.ini` (172), `Config/DefaultInput.ini` (91), `Config/DefaultScalability.ini` (1008), `Config/DefaultDeviceProfiles.ini` (443), `Config/DefaultEditor.ini` (6).
- 5.9 runtime: `_staging/testrun_w99e1_nullrhi.log` — `:1362-1363` ProjectID failure; `:672-684` all 13 `[SystemSettings]` cvars applied; `:656-872` the 82 `dummy variable created` lines (none from device-profile `+CVars`).
- 5.9 engine sources (all under `E:\fortnite\UE_5.9\Engine`): `Runtime/Renderer/Private/Lumen/LumenHardwareRayTracingCommon.cpp:19-31`; `Runtime/Renderer/Private/IndirectLightRendering.cpp:97/:108`; `Runtime/Renderer/Private/MegaLights/MegaLights.cpp:29`; `Runtime/Renderer/Private/DeferredShadingRenderer.cpp:285-290`; `Runtime/RenderCore/Private/RenderUtils.cpp:34-40`; `Runtime/NavigationSystem/Public/NavigationData.h:571-574/:692`; `Runtime/NavigationSystem/Public/NavigationSystem.h:429`; `Runtime/Engine/Classes/AI/Navigation/NavigationTypes.h:72-77`; `Runtime/Engine/Classes/Engine/RendererSettings.h` (178 `ConsoleVariable` metas); `Runtime/Engine/Classes/Engine/AssetManagerTypes.h:137/:153/:162/:184/:193`; `Runtime/EngineSettings/Classes/GeneralProjectSettings.h:48`; `Runtime/CoreUObject/Private/UObject/PropertyStruct.cpp:314`; `Runtime/CoreUObject/Private/UObject/Class.cpp:3324-3327`, `:3492-3499`; `Runtime/Core/Public/Misc/Guid.h` (tail: no `TStructOpsTypeTraits<FGuid>`), `Runtime/Core/Private/Misc/Guid.cpp:29-54`; `Engine/Config/BaseGame.ini:254`; `Engine/Config/BaseScalability.ini:25-35`; `Engine/Config/Windows/BaseWindowsEngine.ini:13`.
- Plugin sources: `Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h:115/:139/:143`; `Plugins/DLSS/DLSS.uplugin` (`8.8.0-NGX310.9.1`, EngineVersion 5.9.0); `Plugins/StreamlineCore/Source/StreamlineRHI/Public/StreamlineSettings.h`.

**No project file was modified by this audit.**
