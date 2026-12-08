# Config 5.9 fix receipt — 2026-12-07

**Lane:** config-fix (writes limited to `Config/*.ini` + this file).
**Input spec:** `_staging/roadmap/config_59_audit.md` (read in full).
**State:** HEAD `b0cb55e`; engine UE 5.9 CL 60738873 at `E:\fortnite\UE_5.9`.
**No builds, no editor, no suite run, no git commit.** Every engine-source line below was read in this session; every project receipt line was re-read in this session.

## Files changed

```
git diff --numstat (final, after every edit):
88	47	Config/DefaultEngine.ini
34	3	Config/DefaultGame.ini
2	2	Config/DefaultScalability.ini
```

`git status --short` shows exactly those three as `M` plus this receipt as `??`; `DefaultDeviceProfiles.ini`, `DefaultInput.ini`, `DefaultEditor.ini` are clean. `DefaultDeviceProfiles.ini`, `DefaultInput.ini` and `DefaultEditor.ini` were **not modified** (F9 = no action; F3's sibling comment in DefaultDeviceProfiles.ini:196 is already correct per the audit).

---

## F1 — MEDIUM — ProjectID did not import: fixed with the 32-hex `EGuidFormats::Digits` form

**File:** `Config/DefaultGame.ini` (comment :24-39, value :40).

Before (46 bytes, 36-char dashed GUID):
```
ProjectID=63f6fd9b-29b7-42ca-96ea-489cf0f17e44
```
After (42 bytes, 32 hex digits, **same 128-bit value**):
```
ProjectID=63F6FD9B29B742CA96EA489CF0F17E44
```

Value derivation: dashed `63f6fd9b-29b7-42ca-96ea-489cf0f17e44` → `A=0x63F6FD9B, B=0x29B742CA, C=0x96EA489C, D=0xF0F17E44` under the engine's own `%08X-%04X-%04X-%04X-%04X%08X` split (`Guid.cpp:61-62`); the `Digits` form is `%08X%08X%08X%08X` of the same four words (`Guid.cpp:212-214`). Nothing else about the value changed.

**Engine-source evidence (all re-read this session):**

- `Runtime/CoreUObject/Private/UObject/Property.cpp:469-483` — `TStructOpsTypeTraits<FGuid>` **DOES exist**, with `WithExportTextItem = true` and `WithImportTextItem = true`.
- `Runtime/CoreUObject/Private/UObject/Class.cpp:3319-3328` — those traits set `STRUCT_ExportTextItemNative` / `STRUCT_ImportTextItemNative`.
- `Runtime/CoreUObject/Private/UObject/Class.cpp:3492-3500` — `UScriptStruct::ImportText` calls `ICppStructOps::ImportTextItem` **first** when the native flag is set.
- `Runtime/Core/Private/Misc/Guid.cpp:37-54` — `FGuid::ImportTextItem` requires `Strnlen >= 32` and `ParseExact(..., EGuidFormats::Digits)`; `Guid.cpp:463-471` requires length **32**; `Guid.cpp:618-632` requires every char to be a hex digit (`FChar::IsHexDigit`, case-insensitive) and rebuilds A/B/C/D with `FParse::HexNumber`.
- `Runtime/Core/Private/Misc/Guid.cpp:29-34` — `FGuid::ExportTextItem` writes `EGuidFormats::Digits`, i.e. the same 32-digit form, so an editor save round-trips this line.
- `Class.cpp:3505-3506` and `:3573-3577` — when the native parser declines, the generic USTRUCT path requires `(` and emits exactly `ImportText (%s): Missing opening parenthesis: %s`.

The dashed value fails the native parser (hyphens at positions 8/13/18/23 are not hex digits) and falls through to the generic path, producing the logged error. Log proof, `_staging/testrun_w99e1_nullrhi.log:1362-1363`:
```
ImportText (ProjectID): Missing opening parenthesis: 63f6fd9b-29b7-42ca-96ea-489cf0f17e44
LogObj: Error: LoadConfig (/Script/EngineSettings.Default__GeneralProjectSettings): import failed for ProjectID in: 63f6fd9b-29b7-42ca-96ea-489cf0f17e44
```

**Audit claim refuted on re-measurement:** the audit (§F1) states *"No `TStructOpsTypeTraits<FGuid>` exists in the 5.9 tree … returns 0 hits"*. That is **wrong**: it is at `Property.cpp:469-483`, and `UE_IMPLEMENT_STRUCT("/Script/CoreUObject", Guid)` follows it at `:483`. The audit's struct-literal suggestion (`ProjectID=(A=...,B=...,C=...,D=...)`) would also import via the generic fallback, but it is **not** the form the engine writes; the 32-hex form is both the written and the accepted form, so it is the one used.

**Residual:** not executed in an editor. The source path above is complete, but the positive confirmation is the next boot log (below).

---

## F2 — MEDIUM — GameFeatureData scan rule rewritten in real 5.9 field syntax

**File:** `Config/DefaultGame.ini` (comment :1-19, rule :20).

Before:
```
+PrimaryAssetTypesToScan=(PrimaryAssetType="GameFeatureData",AssetBaseClass="/Script/GameFeatures.GameFeatureData",bHasBlueprintClasses=True,bIsEditorOnly=False,Directory="/Game",RecursivePaths=True,SpecificRules=None)
```
After:
```
+PrimaryAssetTypesToScan=(PrimaryAssetType="GameFeatureData",AssetBaseClass="/Script/GameFeatures.GameFeatureData",bHasBlueprintClasses=True,bIsEditorOnly=False,Directories=((Path="/Game")),SpecificAssets=,Rules=(Priority=-1,ChunkId=-1,bApplyRecursively=True,CookRule=Unknown))
```

**Engine-source evidence (re-read):**

- `Runtime/Engine/Classes/Engine/AssetManagerTypes.h:137` `FName PrimaryAssetType`; `:153` `bool bHasBlueprintClasses`; `:162` `bool bIsEditorOnly`.
- `:184` `TArray<FDirectoryPath> Directories;` — there is **no** `Directory`.
- `:188` `TArray<FSoftObjectPath> SpecificAssets;`
- `:193` `FPrimaryAssetRules Rules;` — there is **no** `SpecificRules`.
- `:80` `FPrimaryAssetRules::bApplyRecursively`; `:72` `Priority`; `:76` `ChunkId`; `:84` `CookRule`.
- `Engine/Config/BaseGame.ini:254-255` — the engine's own two entries use exactly `Directories=((Path="…")),SpecificAssets=,Rules=(Priority=-1,ChunkId=-1,bApplyRecursively=True,CookRule=Unknown)`.
- `Runtime/CoreUObject/Private/UObject/Property.cpp:1672-1676` — an unknown struct key returns with `UE_SUPPRESS(LogExec, Verbose, Warn->Logf("Unknown property in %s: %s"))`, i.e. dropped with a warning that is invisible at default verbosity. That is why the old entry produced no visible complaint.
- The suppression error this rule exists for is real and its 5.9 text is `GameFeaturesSubsystem.cpp:795`: *"Asset manager settings do not include a rule for assets of type %ls, which is required for game feature plugins to function"* (the ini comment now quotes it instead of the older paraphrase).

**Residual:** the rule's effect cannot be proven by absence of a log line — the E1 log contains **0** hits for `Unknown property`, `no rule for assets`, and `ScanPathsForPrimaryAssets`, so there was no warning to remove. The durable check is a cook/scan that discovers a GameFeatureData asset (see "Next boot checks").

---

## F4 — LOW — dead `r.GraphicsAdapter=0` removed

**File:** `Config/DefaultEngine.ini` (removal note :9-14).

Before: `r.GraphicsAdapter=0` under `[/Script/WindowsTargetPlatform.WindowsTargetSettings]`.
After: the key is gone; a removal note cites the evidence.

**Engine-source evidence (re-read):**

- `Developer/Windows/WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h` — every `UPROPERTY(config…)`/`UPROPERTY(GlobalConfig…)` was enumerated; no `r.GraphicsAdapter` (27 config keys; this is the one non-property the audit found).
- `Runtime/RHI/Private/RHI.cpp:71-81` — `r.GraphicsAdapter` is a cvar, default `-1`, `ECVF_ReadOnly | ECVF_RenderThreadSafe`; `-2` = first eligible, `-1` = favour non-integrated (default), `0` = adapter #0.

The value was never read in that section. Moving it to `[SystemSettings]` was **not** done: `0` would pin adapter #0, not necessarily the discrete GPU. Adapter pinning remains an owner decision.

**Verification:** `Select-String` over the six active config files returns no `r.GraphicsAdapter` key; the only occurrence is inside the removal comment at `DefaultEngine.ini:9`.

---

## F5 — LOW — dead `bEnableNonProductionBinariesInShipping=True` removed

**File:** `Config/DefaultEngine.ini` (removal note :607-613).

Before: `bEnableNonProductionBinariesInShipping=True` under `[/Script/DLSS.DLSSSettings]`.
After: the key is gone; a removal note records why.

**Engine/plugin evidence (re-read):**

- `E:\GNight\Plugins\DLSS\Source\DLSS\Public\DLSSSettings.h` — declares `NVIDIANGXApplicationId` (:115), `bEnableDLSSInEditorViewports` (:139), `bEnableDLSSInPlayInEditorViewports` (:143); **no** `NonProduction` property.
- `E:\GNight\Plugins\DLSS\DLSS.uplugin` — `"VersionName": "8.8.0-NGX310.9.1"`, `"EngineVersion": "5.9.0"`.
- `grep`-equivalent over `E:\GNight\Plugins` for `bEnableNonProductionBinariesInShipping`: **0 occurrences**.

In versions that do define it, `True` controls whether non-production NGX binaries ship, so deleting (rather than leaving `True`) is the correct state.

**Verification:** `Select-String` over the six active config files returns no `bEnableNonProductionBinariesInShipping` key; the only occurrence is the removal comment at `DefaultEngine.ini:607`.

---

## F6 — LOW — navmesh comment corrected; setting kept

**File:** `Config/DefaultEngine.ini:877-928`; the setting `bForceRebuildOnLoad=True` is at `:929` — **unchanged**.

The four-row 2026-09-29 table and the two paragraphs built on it were replaced with the measured state:

- `L_TowerNight` **bakes**: `_staging/pie_L_TowerNight.log:3218` `RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`, in the world the log registers as `L_TowerNight` at `:3215` (re-read this session). Coverage/island count remain **UNVERIFIED** (recorded bake band z 280..2210 vs ground floor z 0).
- `L_HomeDawn` **bakes**: `_staging/homecol_final4.json:10` `HOME 21x21@400 tested=441 on_mesh=418 ... z=[0.0..260.0]` — 418/441 on-mesh at z=0.0. That JSON's own `:3` records `5.8.3`, so it is marked 5.8-era in the comment. The old `no-floor: 1681` is attributed to `project_point_to_navigation`'s `query_extent` default `(0,0,0)` (zero extent matches nothing), per AGENTS.md §2.4 — not to missing collision.
- The retraction is explicit: "Tower … does NOT bake", "Home … does NOT bake", "Tower's non-zero bounds came from some OTHER trigger", "Home never produced a polygon" are labelled RETRACTED, so the next reader is not taught the old diagnosis.
- The engine-source explanation was kept and re-pointed: `NavigationData.h:571-574` (doc + `UPROPERTY(config)` + `uint32 bForceRebuildOnLoad : 1`) and `:692` `NeedsRebuildOnLoad()`; `bRequiresInitialRebuild` at `:602` (plain runtime field, no UPROPERTY — verified).
- Acceptance text now says "RebuildAll building NavData for all four levels" and sends Tower coverage to `showdebug navigation` in PIE.

**Residual:** the Home receipt is 5.8-era (5.9 has no equivalent re-measure); Tower coverage/island count stays UNVERIFIED.

---

## F7 — LOW — 5.8-era pointers

Applied (5.9 source re-read this session):

| Where | Was | Now | 5.9 source verification |
|---|---|---|---|
| `DefaultEngine.ini:114-115` | `IndirectLightRendering.cpp:93` / `:104` | `:97` / `:108` | `:97` `TEXT("r.DynamicGlobalIlluminationMethod"), 0`; `:108` `TEXT("r.ReflectionMethod"), 2` |
| `DefaultEngine.ini:177-197` | `LumenHardwareRayTracingCommon.cpp:32-40`, default 0, no `ECVF_Scalability` | `:19-31`, default **1** at `:21`, `ECVF_Scalability \| ECVF_RenderThreadSafe` at `:31` | read directly (F3 block) |
| `DefaultEngine.ini:127-129` | `[SystemSettings] (line 260)` | `[SystemSettings] below in this file` (no number) | self-reference; the section currently sits at `:405`, but the file's own line numbers move with every edit, so a number here is a future false pointer |
| `DefaultEngine.ini:407-408` | `DeferredShadingRenderer.cpp:277` | `:285-291` (name `:286`, default 0 `:287`, flags `:291`) | read directly |
| `DefaultEngine.ini:412-413` | `RenderUtils.cpp:36` | `:33-39` (default 1 `:33`, name `:35`, flags `:38`) | read directly |
| `DefaultEngine.ini:903, :908, :913` | `NavigationData.h:559-562`, `:680`, `:590` | `:571-574`, `:692`, `:602` | read directly |

**Two audit sub-items refuted on re-measurement — no edit made:**

1. **`BaseScalability.ini "lines 24-34"`** (audit says → `:25-35`). Measured: `[ScalabilitySettings]` starts at `:16`; the 11 `PerfIndexThresholds_*` lines are exactly **:24-34** (`PerfIndexThresholds_ResolutionQuality` at `:24` … `PerfIndexThresholds_ShadingQuality` at `:34`). The existing pointer is correct; the audit's replacement is off by one. **The file was left alone.**
2. **`SceneUtils.h:46-53`** (audit says → `:44-54`). Measured: the enum block is `:44-54`, and `:46-53` is exactly the enumerator list (`AAM_None` `:46` … `AAM_MAX` `:53`) — which is the precise subject of the comment ("still has NO DLSS member"). The existing pointer lands on the right lines; widening it would add nothing. **The file was left alone.**

Also corrected in the adjacent prose (same block, now that the facts were re-measured): "Both are values GNGameUserSettings writes" was false — current source writes GI=1 in every GIMode (`GNGameUserSettings.cpp:1781/:1787/:1794`) and ReflectionMethod=2 or 1 (`:1855/:1864/:1883`). The paragraph now says that.

**Residual:** `ConsoleManager.cpp:293-297`/`:304-308` and `GNGameUserSettings.cpp:509-510` citations inside the F3 history block were not in the audit's list and were not re-pointed. They were not read this session beyond the F3 rewrite; treat as 2026-09-27-era until re-measured.

---

## F3 — MEDIUM — `r.Lumen.HardwareRayTracing` 5.9 re-default: COMMENTS corrected, VALUES untouched

**Files:** `Config/DefaultEngine.ini:124-138` (historical note), `:177-197` (main correction), `:422-427` (`[SystemSettings]` correction).

No cvar value was changed anywhere. The project authors `r.Lumen.HardwareRayTracing` in **no active config** — verified: `^r\.Lumen\.HardwareRayTracing=` has 0 hits in the six active files (the only hits are in inactive `.bak-*` files).

**Measured 5.9 facts (re-read this session):**

- `Runtime/Renderer/Private/Lumen/LumenHardwareRayTracingCommon.cpp:19-31` — `r.Lumen.HardwareRayTracing`, default **1** at `:21`, flags `ECVF_Scalability | ECVF_RenderThreadSafe` at `:31`.
- The three old comments said default 0, "WITHOUT ECVF_Scalability", and "The project default of 1 now lives in DefaultScalability.ini instead" (the last naming a line that exists nowhere). All three are now corrected.
- Ownership facts kept and updated: `IConsoleManager.h:155` `ECVF_SetByConstructor = 0x00000000`, `:161` `ECVF_SetByGameSetting = 0x03000000`, `:163` `ECVF_SetByProjectSetting = 0x04000000` (re-read; the 5.8-era citations at :152/:161/:163 are still numerically correct in 5.9). `GNGameUserSettings` writes the cvar at 0x03: LumenSW→0 (`GNGameUserSettings.cpp:1782`), LumenHW→1 (`:1788`), PathTracing→1 (`:1795`). The old comment's `:1068`/`:1075` pointers were stale and are replaced.
- Because 5.9 added `ECVF_Scalability`, a `[Group@N]` entry **could** now carry the cvar; none does (DefaultScalability.ini sets only `r.Lumen.HardwareRayTracing.HitLighting.Allowed`).

### PENDING OWNER

`r.Lumen.HardwareRayTracing` has no project-authored pre-settings value. In 5.9 the engine default is **1**; the settings menu writes 0/1 by GIMode at 0x03. The owner must choose:

- (a) accept the 5.9 pre-settings default of **1** (nothing to do), or
- (b) have `GNGameUserSettings` write **0** during init so the pre-menu value matches the old 5.8-era intent.

Do **not** resolve this by adding `r.Lumen.HardwareRayTracing` to `[SystemSettings]`: 0x05 outranks the 0x03 menu write, which is the exact defect this file documents at `:417-421`.

---

## F8 — INFO — version labels

`Config/DefaultScalability.ini:27` `UE 5.8` → `UE 5.9`; `:58` `UE 5.8` → `UE 5.9`.

Verified before relabelling, against `Engine/Config/BaseScalability.ini`: `sg.ShadowResolution`, `sg.ShadowDistance`, `sg.ShadowFadeResolution`, `sg.ShadowTemporal`, `sg.PostProcessAAQuality`, `sg.FoliageLODDistance`, `sg.TerrainQuality`, `sg.InstancedFoliageLODDistance`, `sg.SkeletalMeshLODBias`, `sg.LandscapeQuality` — **0 hits**, so "do not exist" holds in 5.9. `EAntiAliasingMethod` (`SceneUtils.h:44-54`) ends `AAM_TSR=4, AAM_SMAA=5, AAM_MAX` — still **no DLSS member**, so the AA-method note holds in 5.9.

Other `UE 5.8` strings in these files (`DefaultEngine.ini:371-373`, the DLSS plugin zip provenance) were **not** touched — they describe a genuine 5.8-era package, not a stale engine fact.

---

## F9 — INFO — DefaultEditor.ini

No action, file untouched. The audit found section/key/profile names valid in 5.9 (`USharedProfiles`, `Version=ApplyNewGridMaterial`, the three profile names); profile values were never field-by-field diffed and remain the audit's U2.

---

## Verification performed

1. **Per-edit re-read:** every changed block was re-read after the edit and quoted (see above).
2. **Duplicate-key scan** — `Select-String` over the six active config files, pattern `^\s*(ProjectID|r\.GraphicsAdapter|bEnableNonProductionBinariesInShipping)\s*=`, `^\+PrimaryAssetTypesToScan=`, `^r\.Lumen\.HardwareRayTracing\s*=`:
   - `+PrimaryAssetTypesToScan=` — exactly **1**, `Config\DefaultGame.ini:20`.
   - `ProjectID=` — exactly **1**, `Config\DefaultGame.ini:40`.
   - `r.GraphicsAdapter=` — **0** active keys (comment-only at `DefaultEngine.ini:9`).
   - `bEnableNonProductionBinariesInShipping=` — **0** active keys (comment-only at `:607`).
   - `r.Lumen.HardwareRayTracing=` — **0** active keys (correct: the project must not pin it).
3. **Stale-pointer sweep** in `DefaultEngine.ini` for the old strings `IndirectLightRendering.cpp:93/:104`, `LumenHardwareRayTracingCommon.cpp:32-40`, `DeferredShadingRenderer.cpp:277`, `RenderUtils.cpp:36`, `NavigationData.h:559-562/:680/:590`, `(line 260)`, `lives in DefaultScalability.ini instead`, `does NOT bake` outside the RETRACTED sentence — **0 hits**.
4. **`git diff --numstat`** over the six files: only `DefaultEngine.ini` (+88/−47), `DefaultGame.ini` (+34/−3), `DefaultScalability.ini` (+2/−2) changed.

No command exceeded a bounded timeout; no `/tmp` scripts were written.

---

## Next boot checks (for the orchestrator)

1. **ProjectID** — these two lines must be **absent** from the next editor boot log:
   - `ImportText (ProjectID): Missing opening parenthesis: 63f6fd9b-29b7-42ca-96ea-489cf0f17e44`
   - `LogObj: Error: LoadConfig (/Script/EngineSettings.Default__GeneralProjectSettings): import failed for ProjectID in: …`
   (the E1 receipt for the failure is `_staging/testrun_w99e1_nullrhi.log:1362-1363`).
2. **AssetManager rule** — must be **absent**:
   - `LogGameFeatures: Error: Asset manager settings do not include a rule for assets of type GameFeatureData, which is required for game feature plugins to function` (`GameFeaturesSubsystem.cpp:795`).
   ⚠ Absence alone is **not** proof: the old broken rule also produced no visible error (unknown keys are Verbose-suppressed, `Property.cpp:1672-1676`; the E1 log has 0 hits for `Unknown property` and for that GameFeatures Error). The positive check is a **cook or editor scan** where a `GameFeatureData` asset under `/Game` is discovered by the Asset Manager, or an editor-session API check that `UAssetManager::GetPrimaryAssetTypeInfo(FPrimaryAssetType("GameFeatureData"))` now reports one `Directories` entry instead of none.
3. **F3** — no cvar-value change is expected in the log: `r.Lumen.HardwareRayTracing` should still show the engine default `1` at boot and the menu's 0x03 write afterwards, exactly as before this pass. This lane changed comments only.

---

## UNVERIFIED register (this lane)

| # | What | Why | Check |
|---|---|---|---|
| V1 | The 5.8 side of every "changed in 5.9" statement (F3, F5, F7) | No UE 5.8 tree on this machine (`C:\Users\Ignat\UE5.8` empty; `E:\fortnite` has only UE_5.9) | Diff against a 5.8 tree or 5.8 boot log |
| V2 | Positive proof that the editor accepts the 32-hex ProjectID | No editor run in this lane; the source path is complete but unexecuted | Next boot: no `import failed for ProjectID` |
| V3 | The AssetManager rule actually scans `/Game` for GameFeatureData | No cook/editor run; the old rule failed silently | Cook/editor scan as in check 2 |
| V4 | `L_HomeDawn` navmesh on 5.9 | The 418/441 receipt is 5.8-era (`homecol_final4.json:3`) | Re-run the 21×21 projection on 5.9 |
| V5 | `L_TowerNight` navmesh coverage / island count | Unchanged open item; bake itself is proven at `pie_L_TowerNight.log:3218` | `showdebug navigation` in PIE |
| V6 | `DefaultEditor.ini` profile values vs 5.9 defaults | Editor-only, not diffed (audit U2) | Asset Viewer comparison |
