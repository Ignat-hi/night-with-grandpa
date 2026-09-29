# Dead-code / wrong-code audit — `_staging` automation, 2026-09-29

**Lane:** READ-ONLY audit. No script was edited. No editor, no UBT, no git, no Config.
**Engine verified:** UE 5.8.3 at `C:\Users\Ignat\UE5.8\UE_5.8`.

## 0. HEADLINE — the "confirmed instance" in the brief is a FALSE POSITIVE

The brief states `unreal.EditorLoadingAndSavingUtils` "does not exist in this engine at all"
and that another lane is fixing that instance this wave. **That premise is wrong, and acting
on it would damage working code.**

Evidence:

- `Engine/Source/Editor/UnrealEd/Public/FileHelpers.h:38-39`
  ```
  UCLASS(transient)
  class UEditorLoadingAndSavingUtils : public UObject
  ```
- It carries ~10 `UFUNCTION(BlueprintCallable, ...)` members: `SavePackages` (`:85-86`),
  `SavePackagesWithDialog` (`:96-97`), `SaveDirtyPackages` (`:107-108`), `SaveMap` (`:74-75`),
  `LoadMap` (`:63-64`), `NewBlankMap` (`:44-45`), `GetDirtyContentPackages` (`FileHelpers.cpp:6053`), …
- Export rule, `PyGenUtil.cpp:1769-1772`:
  ```cpp
  bool ShouldExportClass(const UClass* InClass)
  {
      return InClass->GetOuter()->IsA<UPackage>() && (IsScriptExposedClass(InClass) || HasScriptExposedFields(InClass));
  }
  ```
  and `HasScriptExposedFields` (`:1627-1648`) returns true if any `UFunction` is
  `FUNC_BlueprintCallable | FUNC_BlueprintEvent` (`:1618`). The OR is decisive.

**The class is exported. The fallback is dead for a different reason:** the *method name* is
wrong — see F5.

> **Action required from the other lane:** do **not** delete the ELSU fallback as "class
> absent", and do **not** delete the two `hasattr` guards in `build_home_umap.py:570` /
> `build_tower_umap.py:486`. Those are **live, working code** (F7). The correct fix is one
> word: `save_loaded_packages` → `save_packages`.

## 1. Method actually used

1. Enumerated every `unreal.*` reference in all 148 first-party `.py` files under
   `_staging/` (third-party `_staging/Streamline/**` excluded) → **167 unique symbols,
   689 (symbol, file, line) sites**.
2. Built a single-pass index of **38 512** `UCLASS`/`USTRUCT`/`UENUM` declarations and
   **7 573** enums across `Engine/Source` + `Engine/Plugins` (79 881 headers).
3. Re-derived the Python-export rule from source rather than pattern-matching on
   `BlueprintType`, then **validated it against a built-in control case** (§2).
4. Read the actual code context of every hit to separate *live code* from *documentation of
   absence* and from *already-guarded code*.

## 2. The export rule, with its control case

| Gate | Source | Rule |
|---|---|---|
| Class | `PyGenUtil.cpp:1769-1772` | `BlueprintType` **OR** any `BlueprintCallable`/`BlueprintEvent` member |
| Struct | `PyGenUtil.cpp:1774-1792` | `BlueprintType` **OR** any exposed field |
| Enum | `PyGenUtil.cpp:1583-1601` | **`BlueprintType` ONLY** — no fallback |

**Control case (proves the rule on this exact header, not in theory):** in
`EngineTypes.h`, `EBlendMode` is `UENUM(BlueprintType)` (`:244`) and `unreal.BlendMode`
genuinely exists; `EMaterialShadingModel` (`:706`) and `ETranslucencyLightingMode` (`:315`)
are bare `UENUM()` and do **not** exist. Same header, same rule, opposite outcomes — the
enum rule is real and is the source of F1–F3.

## 3. Findings — highest risk first

### F1 · `setup_rain.py:908` · `unreal.MaterialShadingModel` absent · **HARD CRASH**
`EMaterialShadingModel` is a bare `UENUM()` (`EngineTypes.h:706-707`) → not exported.
`_enum(unreal.MaterialShadingModel, …)` evaluates the attribute *before* entering `_enum`, so
this raises `AttributeError`. Reached by `main("all")` → `"rainmat"` → `rain_material()`.
**`preflight()` does not check it** — `:459-469` checks `BlendMode`, `TranslucencyLightingMode`,
`MaterialUsage`, `SpriteAlignment`, `SpriteFacingMode` but not `MaterialShadingModel`, so
preflight reports a false all-clear. Line `:904` (`unreal.BlendMode`) is fine.
**Fix:** delete the `shading_model` assignment (engine default is already `MSM_DefaultLit`), or
pass the integer `1`.

### F2 · `setup_rain.py:911` · `unreal.TranslucencyLightingMode` absent · **HARD CRASH**
Bare `UENUM()` at `EngineTypes.h:315-316` → not exported. Same failure mode, four lines after
F1. `preflight():461` checks the name and would print `NO`, then the code uses it anyway.
**Fix:** delete the `translucency_lighting_mode` assignment or pass the integer.

### F3 · `setup_rain.py:1111-1112` · `unreal.SpriteAlignment` / `SpriteFacingMode` absent · **HARD CRASH**
The real enums are `ENiagaraSpriteAlignment` / `ENiagaraSpriteFacingMode`
(`NiagaraSpriteRendererProperties.h:17` and `:33`) — so the names are wrong — **and** both are
bare `UENUM()` (`:16`, `:32`), so neither is exported under any name. There is no Python name
for these at all. Reached by `main("finish")`.
**Fix:** this is a genuine engine gap, not a naming slip. Remove both lines and report
`DEFERRED — set Alignment/FacingMode in the .niagara asset`; the `preflight()` rows at
`:466-469` should be corrected to the real names so the report stops lying.

### F4 · `rebuild_physics.py:693-694` · `unreal.CollisionResponse.ECR_BLOCK` wrong twice · **SILENT WRONG ANSWER**
`ECollisionResponse` is declared `UENUM(BlueprintType, meta=(ScriptName="CollisionResponseType"))`
(`EngineTypes.h:1345`); the `ScriptName` meta renames the generated Python name via
`GetFieldPythonNameImpl(InEnum, ScriptName)` (`PyGenUtil.cpp:3100`). So the enum is
`unreal.CollisionResponseType`. Separately, the members are prefix-stripped by
`PythonizeName(…, Upper)` (`PyGenUtil.cpp:3161`) → `IGNORE` / `OVERLAP` / `BLOCK`, not
`ECR_BLOCK` / `ECR_OVERLAP`. (The project already documents this mangling at
`ingest_level_materials.py:1149-1155`.)
The `try/except` at `:696` swallows the `AttributeError` into `pawn = "UNREADABLE (…)"`, and
`:698` then does `if pawn != "BLOCK": bad.append(bone)` — so **every bone in the mesh is
reported as having a non-BLOCK Pawn response.** The validation returns total failure that is
purely an artifact of the typo.
**Fix:** `unreal.CollisionResponseType.BLOCK` / `.OVERLAP`.

### F5 · `ingest_level_materials.py:1457-1464` · ELSU fallback dead — **wrong method name, not a missing class**
`probe()` (`ingest_level_materials.py:1115-1131`) walks the dotted chain and returns `None` on
the first miss. The class resolves; the **method** does not: `UEditorLoadingAndSavingUtils`
has no `SaveLoadedPackages`. Its real members are `SavePackages`, `SavePackagesWithDialog`,
`SaveDirtyPackages`, `SaveMap`, `LoadMap`, `NewBlankMap`, `GetDirtyContentPackages`…
(`FileHelpers.h:44-120`). The probe therefore returns `None`, and the branch at `:1459` can
never run. The capability report is honest — `CAPS` records it `MISSING` at `unreal.EditorLoadingAndSavingUtils.save_loaded_packages`.
**Fix:** `probe("EditorLoadingAndSavingUtils", "EditorLoadingAndSavingUtils", "save_packages")`
and call `elasu([tex], False)`. Also correct the docstring at `:1439` and the claim in F6.

### F6 · `author_audio_zones.py:222-227` · **false claim written into a rationale block** · HIGH
```
10b. `EditorLoadingAndSavingUtils` DOES NOT EXIST IN THIS ENGINE.  A recursive search of
     Engine/ and Engine/Plugins for EditorLoadingAndSavingUtils.h returns nothing.  So
     `unreal.EditorLoadingAndSavingUtils` is unavailable and the save fallback below can
     never fire … ingest_level_materials.py:1457-1464 … is dead code on this build.
```
The premise is false (§0) and the specific error is instructive: the header is
`FileHelpers.h`, not a file named `EditorLoadingAndSavingUtils.h`, so a filename search finds
nothing and the author concluded the class was absent. This is a **documented falsehood that
propagates** — it is cited as justification elsewhere.
**Fix:** rewrite the entry to the §0 finding: class exists, exported via `HasScriptExposedFields`,
method name is `save_packages`.

### F7 · `build_home_umap.py:570-572`, `build_tower_umap.py:486-488` · **LIVE AND WORKING — DO NOT DELETE**
```python
if hasattr(unreal, "EditorLoadingAndSavingUtils"):
    try:
        dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()
```
`hasattr` is **True** and `get_dirty_content_packages` is a real member
(`FileHelpers.cpp:6053` `GetDirtyContentPackages`). These dirty-package guards run and warn
before `new_level()` discards unsaved work. Flagged explicitly because a lane acting on the
brief's false premise would plausibly strip them as dead code.
**No change.** Add a comment recording that the guard is live, so the next audit does not
re-raise it.

### F8 · `setup_metasound.py:32-66` and `:639-650` · **factually wrong verdict, blocks real work** · HIGH
The script concludes `unreal.MetaSoundBuilderSubsystem` does not exist, because
`UCLASS(MinimalAPI, meta = (DisplayName = "MetaSound Builder Subsystem"))`
(`MetasoundBuilderSubsystem.h:163`) has no `BlueprintType`, citing
`IsScriptExposedClass` (`PyGenUtil.cpp:1537-1559`).

The quoted header line is **accurate**; the rule is **misapplied**. The gate is
`ShouldExportClass` (`PyGenUtil.cpp:1771`) = `IsScriptExposedClass(…) || HasScriptExposedFields(…)`.
`HasScriptExposedFields` is satisfied: `CreatePatchBuilder` is `UFUNCTION(BlueprintCallable)` at
`MetasoundBuilderSubsystem.h:178`, `CreateSourceBuilder` at `:181` (decl `:182-189`),
`CreatePatchPresetBuilder` at `:192`, `CreateSourcePresetBuilder` at `:198`. **The subsystem
IS exported** and `CreateSourceBuilder()` IS callable from Python.

Consequence: `try_build_metasounds` returns `reason_not_built` unconditionally and the four
MetaSound families are never authored — on a false premise, in a script whose header claims
*"every line below was read out of this engine install, not assumed"* (`:22`).

`author_audio_zones.py:1385-1389` **already contains this exact correction**, citing the same
`PyGenUtil.cpp:1771` and the same header lines, and notes that `setup_metasound.py`'s report
"is wrong". The correction exists in the repo; the wrong script was never updated.
The same misapplied rule is used at `:60` for `UMetaSoundAssetSubsystem`
(`MetasoundAssetSubsystem.h:261`) — treat as suspect until its members are checked.
**Fix:** delete verdict 2, replace with the `ShouldExportClass` rule, and let
`try_build_metasounds` actually run.

### F9 · `gen_props.py:9` and `:11` · stale docstring contradicting its own code · MEDIUM
- `:9` — "Emits multi-material groups via usemtl so the import produces several real material
  slots." The code emits exactly **one** usemtl, deliberately: `:136-137` "ONE usemtl group
  only. UE's OBJ importer is hardwired to the legacy FbxFactory (.fbx/.obj only) and handles a
  single group faithfully", `:154` "single usemtl group on purpose", `:164` the sole emission.
- `:11` — "Right-handed, **Y up, metres**", contradicting the Z-up / centimetre contract the
  same file derives and documents at `:139-143` and `:153`.
**Fix:** rewrite lines 9 and 11 to match `write()`.

### F10 · `ingest_audio.py:1663` · `parse_args` instead of `parse_known_args` under the editor · MEDIUM
Every sibling script uses `parse_known_args` **specifically** because under
`-ExecutePythonScript=` `sys.argv` is Unreal's own command line
(`author_cutscenes.py:1363`, `setup_cloak_cloth.py:1969`, `ingest_level_materials.py:2387`,
`fix_doubled_texture_refs.py:701`). `ingest_audio.py` is the outlier: bare
`_ap.parse_args()` at `:1663`. Under the editor this meets UE's tokens and **exits 2 with an
argparse usage error** rather than degrading. It also has no `MODE` constant — its only write
switch is the `--execute` flag (`:1666`), which the editor cannot deliver, so the documented
console path at `:1676-1677` is the sole working route.
**Fix:** `parse_known_args`, plus a `MODE = "DRY"` constant mirroring the other scripts.

### F11 · `rebuild_physics.py:757` · `dry_run = "--dry-run" in sys.argv` · **writes when asked not to** · MEDIUM
Under `-ExecutePythonScript=` the token is never present, so `dry_run` is always `False` and
the script **executes the rebuild** even when the operator asked for a dry run. The dangerous
direction. Compounding it, `:733` and `:777` instruct the user to "re-run with `--dry-run`" —
advice that silently does nothing under the editor.
**Fix:** replace with a `MODE` constant, as `setup_cloak_cloth.py:28-30` already argues at
length.

### F12 · `setup_rain.py:1572` · `main(sys.argv[1] …)` · MEDIUM
`main(sys.argv[1] if len(sys.argv) > 1 else "all")` — under the editor `sys.argv[1]` is UE's
own token, not a mode name, so an arbitrary branch of the `modes` dispatch is taken.
**Fix:** constant, not argv.

### F13 · `blender/physics_apply_ue_v2.py:202-218` · env-var write switch · LOW-MEDIUM
`GN_PHYSICS_MODE` (`:202`) and `--mode=` / `--dry-run` (`:210-218`) select the write path, and
`DEFAULT_MODE = "fresh"` (`:197`) is itself a **write** mode. The environment block is not
forwarded under `-ExecutePythonScript=` (the file acknowledges the argv half at `:186-187` but
still presents the env var as the control at `:9`), so it always writes.
**Fix:** invert the default to a non-writing probe, or use an explicit `MODE` constant.

## 4. Checked and found CLEAN (so nobody re-audits them)

| Category | Result |
|---|---|
| **2 — stale `get_bounds`** | No violation. `ingest_gap_props.py:72-76, 372-375` and `foliage/write_foliage_plan.py:322-326` both document the trap and avoid a bare read; `ingest_gap_props.py:171-172` deliberately sets `import_uniform_scale = 1.0` instead of measuring. `rebuild_physics.py:227` is a single fresh load of a mesh the script does not re-import. **One wrong comment:** `:69` says the documented figure "is only used to warn", but `:238-245` uses the measured height to **scale every design radius**. |
| **3 — OBJ authoring** | No violation. All writers emit exactly one `usemtl` and assert it: `gen_factory.py:194`, `gen_home.py:1277`, `gen_tower.py:1255`, `gen_gap_props.py:1754/1801`, `gen_park_props.py:922-973`, `gen_level_shells.py:619`, `decimate_cloth_sim.py:283-292`. The Z-up / `(x,y,z)→(x,-y,z)` contract is derived from a 10/20/30 probe in each. Only the stale docstring (F9) breaks. |
| **4 — scale** | No hardcoded-dimension violation. Park-in-metres-at-100 vs everything-in-cm-at-1 is respected; `ingest_gap_props.py:171-172` states the decision explicitly. Only F9's `"metres, Y up"` is wrong. |
| **6 — `SupportsHDRDisplayOutput`** | **Not present in any `_staging` script** — the brief's example is already resolved. The C++ has been fixed: `GNGameUserSettings.cpp:1930-1939` and `:2185`, `GNNitCalibration.cpp:658-659` and `GNNitCalibration.h:598-600` all record that the predicate is hard-coded `true` on Windows and that the branch was replaced with the `GRHISupportsHDROutput` check. No other platform-constant `if` found. |

## 5. Absent symbols that are DOCUMENTATION or GUARDS — do not "fix" these

| Site | What it is |
|---|---|
| `author_cutscenes.py:437-446` | `NOT_PRESENT` list — `MovieSceneCinematicCameraTrack`, `MovieSceneScriptingSection`, `SequencerScriptingUtility`. Intentional record of absent symbols. |
| `author_audio_zones.py:41-46` | `AReverbZone` retraction block. Intentional. |
| `build_home_umap.py:395-405` | `SkyLightSourceType` explanation in a docstring. The live path at `:407-408` is safe: `need()` (`:388`) returns `None` and the caller guards `if cls is not None`. |
| `rebuild_physics.py:374` | `unreal.TransformSpace.PARENT` inside a docstring only. |
| `ingest_gap_props.py:161-164` | `FBXIT_StaticMesh` absent; guarded, `else` supplies the correct value `0`. |
| `ingest_gap_props.py:175-184` | Guarded by `hasattr`; `ESourceData`/`FBXNormalImportMethod` is in fact **exported**, so the guard is harmless redundancy. |
| `ingest_level_materials.py:1377-1381` | `TextureSourceColorSpace` **is** genuinely absent (bare `UENUM()`) — the brief is right about this one — and the script already probes both spellings and guards every use. Correctly handled. |
| `author_audio_zones.py:132-139` | `MetasoundOutputAudioFormat` absent (bare `UENUM()`, `MetasoundOutputFormatInterfaces.h:15`). The analysis is **correct** and the script probes and reports. Good model to copy. |

## 6. Totals

| Category | Live defects | Notes |
|---|---|---|
| 1 — absent `unreal.*`, live & unguarded | **4** | F1, F2, F3 (crash) · F4 (silent wrong answer) |
| 1 — absent, dead for a *different* reason than documented | **2** | F5, F6 |
| 1 — live code at risk from a false fix | **2 sites** | F7 |
| 7 — purpose contradicted by later finding | **2** | F8, F9 |
| 5 — argv/env write-path trap | **4** | F10, F11, F12, F13 |
| 6 — unreachable / dead branch | **0** | HDR item already resolved in C++ |
| 2 / 3 / 4 — bounds, OBJ, scale | **0** (+1 wrong comment) | see §4 |
| **False premises in the brief** | **2** | `EditorLoadingAndSavingUtils`; `TextureSourceColorSpace` is correct but already handled |
| **Total** | **14** | |

**Nothing in `_staging` was modified.** Two scripts outside `_staging` were read for
cross-reference only (`Source/GrandpaNight/GNGameUserSettings.*`, `GNNitCalibration.*`).

## 7. Suggested wave order

1. **F1, F2, F3** — `setup_rain.py` currently cannot complete a clean run. One lane, one file.
2. **F8 + F5 + F6** — one lane, the MetaSound verdict and the ELSU correction, so the three
   files stop disagreeing. Coordinate with the lane currently "fixing" ELSU: **it must not
   delete `build_home_umap.py:570` or `build_tower_umap.py:486`.**
3. **F4** — `rebuild_physics.py`; one-word fix, unblocks a validation that currently reports
   a false total failure.
4. **F10–F13** — argv traps; one lane per file, all four files distinct.
5. **F9** — cosmetic, `gen_props.py` alone.
