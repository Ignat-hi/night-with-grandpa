# INGEST.md — CC0 batch import runbook (UE 5.8.3)

Companion to `E:\GNight\_staging\build\ingest_assets.py`.
Source of truth for what is on disk: `E:\GNight\_staging\build\download_log.md`.
Every engine claim below was measured against `C:\Users\Ignat\UE5.8\UE_5.8`
(5.8.3, CL 58210709) and carries a `file:line`.

### API spot-checks requested by the brief

| claim | verdict | evidence |
|---|---|---|
| `unreal.AssetToolsHelpers` exists | **yes** | class at `Engine/Source/Developer/AssetTools/Public/IAssetTools.h:892`; `static GetAssetTools()` at **`:898`** (the brief said 897 — the accessor is at 898, the class at 892) |
| python `save` / `delete` / `mkdir` API | **no, not via EditorAssetLibrary** | that class is in the `EditorScriptingUtilities` plugin, which `NightWithGrandpa.uproject` does **not** enable. `UEditorAssetSubsystem` (`Editor/UnrealEd/Public/Subsystems/EditorAssetSubsystem.h:37`, `SaveAsset` `:296`) is core and is probed, but not depended on |
| `unreal.SoundGroup` | **confirmed absent** | no `SoundGroup.h` anywhere in the 5.8 source tree. No audio-group work is attempted by this script |
| USTRUCT round-trips from python | avoided, not trusted | no `FbxImportUI` / `FbxStaticMeshImportData` is constructed; the default Interchange pipeline is used instead. `FImportAssetParameters` *is* constructed (it must be) but every field goes through `set_prop()`, which raises rather than assuming |

---

## 0. How to run

Inside the Unreal Editor (Python console, or `-ExecutePythonScript=`), **not** a
standalone interpreter — the script hard-fails on a missing `unreal` module:

```python
exec(open(r"E:\GNight\_staging\build\ingest_assets.py").read())
main(do_c=True, do_a=True, do_b=True, do_swap=True, dry=True)   # dry run first
main(do_c=True, do_a=True, do_b=True, do_swap=True, dry=False)  # real
```

Reports: `_staging\build\ingest_report.txt` (human) and `ingest_report.json`
(machine). Extracted maps and glTF payloads go to a `tempfile.mkdtemp()` scratch
dir; nothing is written to `_staging\downloads\`, so the byte-exact 221 979 609 B
total stays intact.

---

## 1. Import order, and why

| # | Job | Why here |
|---|---|---|
| **C** | 8 authored mesh sets → `_v3`, + `SM_ParkGround` audit | Cheapest (5 small OBJs, ~250 KB total) and the only job with a *pre-existing* consumer: actors already point at `_v2`. Fixing it de-risks the level immediately and proves the OBJ import path before we trust it on 22 glTF files. |
| **A** | 15 ambientCG sets as loose textures | Before B, because Interchange's material generator binds texture assets that already exist. Importing 66 textures first means the glTF import reuses them instead of spawning a second set. Also the fastest visual payoff — `Asphalt033` goes straight onto the greybox `L_ParkNight` floor, which is the project's top blocker. |
| **B** | 22 Poly Haven glTF models | Last. Heaviest (4k/8k geometry — see §5.3), 44 material slots, most failure modes, and it is the only job that may need the Interchange path validated from scratch. |

Rationale for the *reverse* of a naive order: textures are cheap and
idempotent, meshes are expensive and opinionated, and the actor swap is
reversible. Do the cheap reversible thing that unblocks a screenshot first.

**Note on "17 ambientCG material sets":** the batch is **15 material zips + 2
HDRI zips = 17 archives**. There are 15 material *sets*. The 2 HDRI zips are
HDRIs, not materials, and are handled manually (§6).

---

## 2. Setting table — textures (jobs A and B)

`UTextureFactory` is `Engine/Source/Editor/UnrealEd/Classes/Factories/TextureFactory.h:47-48`.

### 2.1 ⚠ `UTextureFactory` has **no** `srgb` property

The `bool SRGB = true` that looks like one is on the plain struct `FImportImage`
(`TextureFactory.h:15-31`, field at **`:23`**) — not on the factory. Setting
`factory.srgb` would raise.

The factory's real colour-space control is `ColorSpaceMode`
(`ETextureSourceColorSpace{Auto,Linear,SRGB}`, `TextureFactory.h:38-45`;
property at **`:151-153`**).

sRGB is **also** forced off automatically by `CompressionSettings`:

```cpp
// Runtime/Engine/Private/Texture.cpp:772-778
const bool bPreventSRGB = CompressionSettings == TC_Alpha
                      || CompressionSettings == TC_Normalmap
                      || CompressionSettings == TC_Masks
                      || UE::TextureDefines::IsHDR(CompressionSettings);
if (bPreventSRGB && SRGB == true) { SRGB = false; bRequiresNotifyMaterials = true; }
```

So the brief's sRGB contract is satisfied **by the compression setting alone** for
`TC_Default` / `TC_Normalmap` / `TC_Masks`. The one case that needs a hand is
`TC_Grayscale`, which is **absent** from that list — see the trap in §4.1.

### 2.2 Role table

| Role | Used for | `CompressionSettings` | `LODGroup` | `ColorSpaceMode` | flip green | Citation |
|---|---|---|---|---|---|---|
| `albedo` | ambientCG `Color`, PH `_diff`, `_emissive` | `TC_Default` | `TEXTUREGROUP_World` | `Auto` | no | `TextureDefines.h:393` |
| `normal` | ambientCG `NormalDX`, PH `_nor_gl` | `TC_Normalmap` | `TEXTUREGROUP_WorldNormalMap` | `Auto` | **ambientCG: no** / **PH: yes** | `TextureDefines.h:394` |
| `linear_gray` | `Roughness`, `AmbientOcclusion`, `Metalness`, `Opacity`, `Displacement` | `TC_Grayscale` | `TEXTUREGROUP_WorldSpecular` | **`Linear`** | no | `TextureDefines.h:396` |
| `packed` | PH `_arm` (AO+Rough+Metal in RGB) | `TC_Masks` | `TEXTUREGROUP_WorldSpecular` | `Auto` | no | `TextureDefines.h:395` |

`MipGenSettings = TMGS_FromTextureGroup` for every role
(`TextureDefines.h:128`, member at `:131`) — mip filtering is then driven by
each `LODGroup`'s own ini entry, so the groups above are the real control.

Enum values are resolved at runtime through a `getattr` ladder
(`enum_member()`), because UE's Python layer strips a leading `b` and the shared
enum-name prefix, so `TEXTUREGROUP_World` may arrive as `WORLD`,
`TEXTUREGROUP_WORLD` or `world`. If none match the script **raises** rather than
picking one.

### 2.3 The normal-convention decision

**Use `NormalDX` unflipped for ambientCG. Use `_nor_gl` WITH a green flip for
Poly Haven. This asymmetry is deliberate.**

* ambientCG ships **both** `NormalDX` and `NormalGL` for all 15 sets. They are
  the same image with green inverted, so choosing DX loses no information and
  imports **half** the normal VRAM. UE's normal compression is DX/BC5
  (`TextureDefines.h:394`, "Normalmap (BC5)").
* The alternative — `NormalGL` + `bFlipNormalMapGreenChannel=True`
  (`TextureFactory.h:132-133`, "If enabled, the texture's green channel will be
  inverted") — is also correct, and is what the shipped Godot `.tres` and
  MaterialX `.mtlx` do. But it puts a correctness-critical boolean into the
  import settings of 15 materials, and **one missed flip inverts a surface's
  lighting with no obvious tell at night**, which is exactly the failure
  `download_log.md` §3.2 warns about.
* Poly Haven ships **`nor_gl` only**. There is no DX variant on disk, so the
  flip is mandatory there and `import_texture(role=normal)` sets
  `flip_normal_map_green_channel=True` for those files only.

The script therefore **skips** `NormalGL` when a `NormalDX` is present in the
same archive (logged as a warning, not a silent drop) and imports `NormalDX`.

### 2.4 `Tiling` is NOT an import setting

There is no per-texture tiling. `UTiling UTiling = 1.0f;` lives on
`UMaterialExpressionTextureCoordinate`
(`Runtime/Engine/Public/Materials/MaterialExpressionTextureCoordinate.h:22`) —
i.e. **material-side**. The script computes the value, prints a tiling table, and
leaves the graph entry to a human (§6). This is why "one `Tiling` per material
family" is a material-authoring decision and not an import setting, and why no
import-time claim is made anywhere in the script.

World sizes reused verbatim from the texture audit — **none invented**:

| family | world size (cm) |
|---|---|
| asphalt | 1000 |
| concrete | 400 |
| steel | 200 |
| brick | 150 |
| soil | 400 |
| ripple | 400 *(not in this batch)* |
| rain | 100 *(not in this batch)* |

### 2.5 Per-material table (job A) — `Tiling` is the material-side value

| ID | family | albedo px | Tiling (X, Y) | note |
|---|---|---|---|---|
| `Asphalt033` | asphalt | 1024×1024 | 1.00, 1.00 | the hero surface; apply to `L_ParkNight` floor first |
| `Asphalt031` | asphalt | 1024×1024 | 1.00, 1.00 | |
| `PavingStones036` | concrete | 1024×1024 | 1.00, 1.00 | |
| `PavingStones046` | concrete | 1024×1024 | 1.00, 1.00 | |
| `PavingStones151` | concrete | 1024×1024 | 1.00, 1.00 | |
| `Gravel043` | soil | 1024×1024 | 1.00, 1.00 | |
| `Ground109` | soil | 1024×1024 | 1.00, 1.00 | |
| `CorrugatedSteel009` | steel | **1024×512** | 1.00, **0.50** | 2:1 albedo → V halved |
| `MetalWalkway014` | steel | 1024×1024 | 1.00, 1.00 | + `Metalness`, `Opacity` |
| `Rust004` | steel | 1024×1024 | 1.00, 1.00 | + `Metalness`, **no AO** |
| `Bricks075A` | brick | **1024×512** | 1.00, **0.50** | 2:1 albedo |
| `Bricks097` | brick | **1024×512** | 1.00, **0.50** | 2:1 albedo |
| `Plaster007` | concrete | 1024×1024 | 1.00, 1.00 | |
| `PaintedPlaster017` | concrete | **1024×512** | 1.00, **0.50** | **no AO** |
| `Planks021` | **none** | 1024×1024 | **UNDECIDED** | wood has no audited world size |

**The 1024×512 handling.** 4 of 15 albedos are 2:1. Tiling a 2:1 map across the
same world square as a 1:1 map stretches texels 2:1 and the grain will not match
the park ground. The script keeps the family's **audited** world size and halves
the repeat on the texture's short axis, so texel density stays isotropic. This
is a *derived* correction to an existing number, not a new invented size.
**Confirm by eye** — it is arithmetic, not taste.

**`Planks021` is deliberately left undecided.** The audit established
asphalt/concrete/steel/brick/soil/ripple/rain. Wood is absent, and inventing a
value would violate the brief. The script emits a `NOTE` and the tiling table
prints `UNDECIDED`.

### 2.6 Setting table — meshes (jobs C and B)

`UAssetImportTask` is `Engine/Source/Editor/UnrealEd/Public/AssetImportTask.h:24`
(`UCLASS(Transient, BlueprintType)`). Fields used:

| field (python) | C++ | line | value |
|---|---|---|---|
| `filename` | `Filename` | 36 | absolute source path |
| `destination_path` | `DestinationPath` | 40 | `/Game/Art/...` |
| `destination_name` | `DestinationName` | 44 | asset name incl. `_v3` |
| `automated` | `bAutomated` | 56 | `True` |
| `save` | `bSave` | 60 | `True` |
| `replace_existing` | `bReplaceExisting` | 48 | `False` (never clobber) |
| `replace_existing_settings` | `bReplaceExistingSettings` | 52 | `True` |
| `options` | `Options` | 72 | `UTextureFactory` for textures |

⚠ `AssetImportTask.h:42` carries an engine comment worth heeding: *"Optional
custom name to import as (**if you are using interchange the name must be set in
a pipeline and this field will be ignored**)"*. So for job B the asset name is
set in **`FImportAssetParameters::DestinationName`**
(`Runtime/Interchange/Engine/Public/InterchangeManager.h:437`) instead, and the
script does not rely on `AssetImportTask.destination_name` for glTF.

Static-mesh import deliberately sets **no** custom mesh options — the default
Interchange pipeline is used, so there is no `FbxStaticMeshImportData` /
`FbxImportUI` round-trip to go wrong. (`FbxStaticMeshImportData.h:16` is
`UCLASS(BlueprintType, config=EditorPerProjectUserSettings, ...)`; the brief's
warning about unreliable USTRUCT round-trips is exactly why it is avoided.)

---

## 3. glTF vs FBX — the decision and its justification

**Decision: (i) use the Interchange glTF path, and (iii) skip the 8 duplicated
IDs. (ii), writing an FBX/OBJ conversion step, is deliberately NOT implemented.**

### 3.1 The "FBX-only" premise is false of the install

The brief states the measured importer "accepts .fbx and .obj ONLY — the legacy
FbxFactory rejects glTF." Measured against 5.8 source:

* **`UInterchangeGLTFTranslator` exists and is `UCLASS(BlueprintType)`** —
  `Interchange/Runtime/Source/Import/Public/Gltf/InterchangeGltfTranslator.h:25-26`.
* It **claims the extension unconditionally**:
  `Interchange/.../Import/Private/Gltf/InterchangeGltfTranslator.cpp:492-497`
  returns `{"gltf;GL Transmission Format", "glb;..."}`. There is **no**
  feature-flag gate on this path — contrast OBJ, which *is* gated at
  `InterchangeOBJTranslator.cpp:1241` (`GInterchangeEnableOBJImport`) and
  defaults to **`true`** at `:32`, cvar `Interchange.FeatureFlags.Import.OBJ`
  at `:34`.
* It supports `Materials | Meshes | Animations` (same file `:470-474`).
* `UInterchangeGLTFPipeline` is `UCLASS(MinimalAPI, BlueprintType)` —
  `Interchange/Runtime/Source/Pipelines/Public/InterchangeglTFPipeline.h:48-49`
  — and `DefaultGLTFPipeline.uasset` ships in
  `Interchange/Runtime/Content/Pipelines/`.
* `GLTFCore` is a **`Runtime Default`** module of `Interchange.uplugin`, so it
  loads without a project opt-in.
* The python entry point is **documented inside the engine source**:
  * `UInterchangeManager` — `UCLASS(Transient, BlueprintType, CustomConstructor, MinimalAPI)`,
    `Runtime/Interchange/Engine/Public/InterchangeManager.h:474-475`
  * `GetInterchangeManagerScripted()` — `UFUNCTION(BlueprintCallable)` **static**,
    `:487-491`, carrying the comment *"We need to return a pointer to have a
    valid Blueprint-callable function."*
  * `ScriptedImportAssetAsync()` — `UFUNCTION(BlueprintCallable)`, `:693-694`,
    doc comment at `:685` reads verbatim *"Call this from blueprint or python"*.
  * `FImportAssetParameters` — `USTRUCT(BlueprintType)`, `:406-407`
  * `UInterchangeSourceData` — `UCLASS(BlueprintType, Blueprintable, MinimalAPI)`,
    `Runtime/Interchange/Core/Public/InterchangeSourceData.h:21-22`, with
    `GetFilename()` at `:31-32` and `SetFilename()` at `:48-49`.

So **"the legacy FbxFactory rejects glTF" is true of the legacy factory and false
of the install.** `UnrealEd/Private/Fbx/FbxFactory.cpp` still exists but is no
longer the OBJ route, and never was the glTF route. The earlier measurement
almost certainly exercised the legacy factory rather than the Interchange
dispatcher.

Corroboration that Interchange is already live in this project: today's log has
`LogInterchangeEngine: Display: Missing Interchange reimport data for Texture2D
/nDisplay/LightCard/T_UVIndicator.T_UVIndicator`
(`Saved/Logs/NightWithGrandpa.log:1687`) — the engine's own Interchange reimport
bookkeeping, on a stock engine asset.

### 3.2 (iii) is not hypothetical — 8 IDs are already in the level

**All 20 FBX in `_staging\ph\` are already imported.** Measured:
`Content/Art/PH_Industrial/` holds 10 `SM_*` assets and
`Content/Art/PH_Props/` holds 10 — 20 total, covering exactly the 20 FBX
basenames. 8 of those overlap this batch's 30 glTF model IDs:

`concrete_road_barrier`, `dry_branches_medium_01`, `industrial_caged_sconce`,
`large_iron_gate`, `modular_airduct_rectangular_01`,
`modular_industrial_pipes_01`, `rollershutter_door`, `wooden_ladder`

Each was verified to exist on disk in **both** formats (FBX 2K in `ph\`, glTF 1K
in `downloads\`). Importing the glTF 1K twin would put two versions of the same
bench / gate / lamp into one level, at **half** the texture resolution. So the
script **skips all 8 and imports the remaining 22.**

### 3.3 Why not (ii)

A conversion step would add a Blender dependency plus a second unreviewed
transform stage (Z-up→Y-up, unit scaling, UV channel reindexing) in front of a
path the engine already implements and ships a default pipeline for. That is
strictly more failure surface for no gain. If Interchange's glTF import turns out
to be broken in practice, the correct fallback is to export the **22** remaining
models from Poly Haven's own downloader in FBX format (Poly Haven serves FBX
directly — that is where `ph\` came from) — not to build a glTF→FBX converter.
That fallback is deliberately not coded.

---

## 4. Traps, and how each is handled

### 4.1 `TC_Grayscale` does not disable sRGB — the real texture trap

`Texture.cpp:772` lists `TC_Alpha`, `TC_Normalmap`, `TC_Masks` and HDR formats.
**`TC_Grayscale` is not in it.** So a roughness / AO / metalness / opacity map
imported as `TC_Grayscale` with default colour space keeps **sRGB ON** and its
linear channel gets gamma-crushed. Every `linear_gray` texture in this script
therefore pins `ColorSpaceMode = Linear` **explicitly**. This is load-bearing,
not cosmetic, and it is invisible in a daylight screenshot.

### 4.2 ambientCG archive contaminants

Every 1K-JPG zip also carries five files that are **not** maps. All are
skipped by extension in `extract_maps()`:

| file | what it is | handling |
|---|---|---|
| `<ID>_1K-JPG.tres` | Godot `StandardMaterial3D`; first line `[gd_resource type="StandardMaterial3D" ...]` | **skipped.** The main trap: `.tres` reads like a UE material asset and sits next to the `.usdc`, but it is Godot format and will not open. |
| `<ID>_1K-JPG.usdc` | 2–3 KB flat preview quad, Godot/USD | **skipped.** A UV0 sanity reference at most; not a material. |
| `<ID>_1K-JPG.mtlx` | MaterialX 1.39 OpenPBR | **skipped.** Blender/MaterialX only. |
| `<ID>_1K-JPG.blend` | ~1.2 MB Blender scene | **skipped.** Re-export source. |
| `<ID>.png` | site preview render, **no** `_1K-JPG` infix | **skipped** by explicit `stem == mid` test. Misreading it as albedo is the obvious failure. |

Verified: extracting all 15 zips yields **0 unclassified maps** and **0**
contaminant leaks.

### 4.3 Genuinely absent maps — handled, never fatal

Measured by extraction, matching `download_log.md` §3:

| SKU | maps | absent |
|---|---|---|
| `Rust004` | 6 | **`AmbientOcclusion`** |
| `PaintedPlaster017` | 5 | **`AmbientOcclusion`** |
| `CorrugatedSteel009` | 7 | + has `Metalness` |
| `MetalWalkway014` | 8 | + has `Metalness`, **`Opacity`** |

Absence is a `NOTE` and the map is skipped. Only a **missing `Color`** raises
`IngestError`, because without an albedo the set is not importable.

### 4.4 Poly Haven material-slot mismatches — reported, not crashed

All 44 slots across 30 models were read out of the glTF `materials` arrays and
match `download_log.md` §4.1 exactly:

| model | slots | distinct names | fact |
|---|---|---|---|
| `street_lamp_01` | 3 | 3 | body / `_glass` / `_bulb` — the `_bulb` slot is the park's light source and wants an **emissive** material; `_glass` wants translucency. Separate slots, not one material. |
| `street_lamp_02` | 3 | 3 | same shape |
| `modular_street_seating` | **5** | **4** | indices 0 and 2 are **both** `modular_street_seating_armrests`. Expect 4 materials, not 5. |
| `modular_airduct_circular_01` | **2** | **1** | both slots named `modular_airduct_circular_01`, 1 texture set. Expect 1 material. |
| `rollershutter_door` | 2 | 2 | the `_graffiti` slot ships **`diff` only** — no `arm`, no `nor_gl`. Imports untextured-normal and fully rough unless it borrows the door's maps. |
| `caged_hanging_light` | 1 | 1 | + `emissive` |
| `industrial_caged_sconce` | 1 | 1 | + `emissive` |

The script prints a mismatch table from the parsed manifests and continues. It
does **not** attempt to fix the collisions — UE's import-side de-duplication of
same-named slots is a material-authoring decision.

### 4.5 `_nor_gl` is OpenGL, `NorGL` is not a thing, `_1k` is a suffix

`classify()` strips a trailing `_(1k|2k|4k|8k|16k)` before matching, so
`street_lamp_01_nor_gl_1k` → `normal`. Longest-suffix-wins keeps
`nor_gl` from being shadowed and `graffiti_diff` from matching as `_diff` only.
An unrecognised texture is **skipped with a warning**, never guessed.

### 4.6 `EditorAssetLibrary` is not available in this project

`unreal.EditorAssetLibrary` lives in the `EditorScriptingUtilities` plugin
(`Engine/Plugins/Editor/EditorScriptingUtilities/Source/EditorScriptingUtilities/Public/EditorAssetLibrary.h`).
**That plugin is not listed in `NightWithGrandpa.uproject`** — the uproject
enables 11 plugins, none of them that. So there is no verified `save`, `delete`
or `directory` API from that library. `unreal.EditorAssetSubsystem`
(`Engine/Source/Editor/UnrealEd/Public/Subsystems/EditorAssetSubsystem.h:37`,
with `SaveAsset` at `:296`) *is* core and is probed as an optional capability,
but the script does not depend on it: mesh/texture saving rides on
`AssetImportTask.save`.

This also means the **actor swap cannot be saved by the script** — see §6.

### 4.7 `AssetImportTask.h:42` — Interchange ignores `destination_name`

Covered in §2.6. The script sets the name in `FImportAssetParameters` for job B.

---

## 5. Job C — authored meshes, and the smoothing-warning correction

### 5.1 ⛔ `s 1` cannot clear this warning, because OBJ never reaches it

The brief's premise is that the shipped FBX OBJ reader builds a smoothing layer
only when `s` parses non-zero, so `s 1` silences `CheckSmoothingInfo`. The code
path is real. It is **not reachable from an OBJ import**:

| fact | citation |
|---|---|
| `CheckSmoothingInfo(FbxMesh*)` declared | `UnrealEd/Public/FbxImporter.h:1720` |
| implementation; tests `FbxMesh->GetLayer(0, eSmoothing)` | `UnrealEd/Private/Fbx/FbxMainImport.cpp:3243-3256`, test at **`:3250`** |
| the warning is emitted there | same file **`:3253`** |
| message token | `Generic_Mesh_NoSmoothingGroup`, `Core/Public/Misc/FbxErrors.h:54` (defined `Core/Private/Misc/FbxErrors.cpp:44`) |
| **only two callers, both FBX-SDK paths** | `FbxStaticMeshImport.cpp:1737`, `FbxSkeletalMeshImport.cpp:1801` — both pass `MeshNodeArray[0]->GetMesh()`, an `FbxMesh` from the FBX SDK |

`Generic_Mesh_NoSmoothingGroup` occurs in **exactly one place in the entire
engine**: `FbxMainImport.cpp:3253`. And **UE 5.8 has no `ObjFactory` at all** —
no `ObjFactory.cpp`/`ObjFactory.h` exists anywhere in the source tree. OBJ goes
through Interchange (`UInterchangeOBJTranslator`), which contains **zero**
smoothing handling — grepping it for `Smoothing` returns only the unrelated
`FaceSmoothingMasks` in the *skeletal* mesh factory.

Empirical corroboration: **0 occurrences** of `smoothing` or `NoSmoothingGroup`
in **all 12** logs under `Saved/Logs/` (earliest `NightWithGrandpa_2.log`,
26.09 04:30; latest `NightWithGrandpa.log`, 27.09 16:16).

**Therefore:** the warning cannot fire for an OBJ import, `s 1` cannot silence
it, and **there is no warning count to drop.** The `CheckSmoothingInfo`
once-per-import detail in the brief is correct about the FBX path
(`FbxMainImport.cpp:3246` — `if (FbxMesh && bFirstMesh) { bFirstMesh = false; …`
so it warns at most once per importer lifetime, i.e. 5 warnings would mean 5
separate importer runs) — but it is moot for OBJs.

**The re-import is still worth doing**, for reasons unrelated to the warning: the
OBJs on disk are unchanged, and `s 1` is genuine hardening against ever routing
these through FBX. But the success criterion is **not** "the warning count
dropped" — it is **"the 5 meshes re-imported and the actors point at `_v3`."**

### 5.2 The `_v3` swap plan for the factory actors

`Content/Art/Factory/` holds 5 meshes in **both** forms today —
`SM_FactoryColumn`, `SM_FactoryFloor`, `SM_FactoryMachine`, `SM_FactoryShelf`,
`SM_FactoryWall`, each as `X.uasset` and `X_v2.uasset`.

The script imports each as **`X_v3`**, then for every `StaticMeshComponent` whose
`static_mesh` path ends in `_v2`, loads `X_v3`, assigns it, calls `modify()`,
and **re-reads `static_mesh` to prove the assignment stuck** — raising
`IngestError` if not. `replace_existing=False` throughout, so nothing is clobbered.

⚠ **The brief's "17 actors" is not confirmed.** Measured: an ASCII scan of
`Content/GrandpaNight/Maps/L_FactoryNight.umap` finds only
`SM_FactoryColumn` ×2, `SM_FactoryFloor` ×3, `SM_FactoryMachine` ×2,
`SM_FactoryShelf` ×2, `SM_FactoryWall` ×2 = **11 raw occurrences**, and
`_v2` ×**10**. `L_ParkNight.umap` contains **0** `_v2`. A raw string scan is an
**upper bound** and cannot resolve real object references (the `.umap` stores
them as name-table indices). The true count is only obtainable by enumerating
actors at runtime — which is why `swap_actors()` **counts and reports** rather
than assuming 17, and emits a `NOTE` when the runtime number differs from 17.

⚠ `swap_actors()` will very likely report zero, because `unreal.EditorLevelLibrary`
is in the **same disabled plugin** as `EditorAssetLibrary` (§4.6). The script
says so explicitly and names the manual fallback. It does not pretend to succeed.

### 5.3 `SM_ParkGround.obj` — reported, not silently skipped, and not auto-patched

The brief calls it *"a shared-vertex 64x64 grid with no `s` and 2 face corners
whose `vt` index is out of range"* and asks for it to be handled explicitly.
**Measured, and the description is accurate:**

```
v = 4225   vt = 4225   f = 8192   32768 face-corner tokens
usemtl = 1   's' statements = 0
out-of-range corners = 2   -> file lines 12682 and 12683, corner 1 = "0/0"
max v index referenced = 4224  (valid in 1-based, since nv = 4225)
```

The file is **1-based** (max index 4224 against 4225 `vt`), and **exactly 2**
corners carry index `0`, which is invalid in 1-based OBJ. `audit_obj_smoothing()`
counts **distinct bad corners**, not index-channels — a corner bad in both `v`
and `vt` is one corner, not two, so it reports 2, not 4.

**It is not auto-patched, deliberately.** Two reasons: the file has **no
generator** in `_staging\geo\` (unlike the seven `gen_*.py` that emit `s 1` for
everything else), and a hand-patch of a mesh defect would hide a regression
rather than fix a cause. Two of the eleven `_v2`-free assets are also affected:
`SM_Ground_Park_Geo.obj` and `SM_Ground60.obj` — **66 of 71** OBJs carry an
`s` statement; the 5 without are those two, `SM_ParkGround.obj`, and the
`_probe`/`_axisprobe` fixtures.

The script emits a loud `WARN` naming the real defect: those 2 corners land on
garbage UVs. That is a genuine mesh bug, unrelated to warning-clearing.

### 5.4 VRAM note on job B geometry

`download_log.md` §4.2 corrects the verifier: the `.bin` is **not** 1k. 23 models
serve geometry from `8k`, 7 from `4k`, and **none** from `1k` —
`painted_wooden_bench`, `modular_street_seating`, `modular_airduct_circular_01`,
`barrel_03`, `wooden_ladder`, `bench_vice_01`, `russian_food_cans_01`. So job B
is 1k *textures* on 4k/8k *geometry*. Budget for it; it is the heaviest job.

---

## 6. What must be done by hand afterwards

These are the parts with no verified python API, or that are taste rather than
mechanics.

1. **Save `L_FactoryNight.umap`.** The `_v2`→`_v3` swap mutates loaded components,
   but the script has no verified save path (§4.6). Without this the swap is lost
   on editor close.
2. **Swap the actors by hand if `EditorLevelLibrary` is unavailable** (§5.2) —
   select the 5 `SM_Factory*_v3` meshes and reassign.
3. **Repair `SM_ParkGround.obj`** — add `s 1`, and fix the 2 bad corners
   (lines 12682, 12683, `0/0` → `1/1` if the intent is the first vertex, or drop
   the degenerate quad). No generator exists; ask whoever authored it.
4. **Author one material per ambientCG set:** `Color`→BaseColor,
   `NormalDX`→Normal, `Roughness`→Roughness, `AmbientOcclusion`→AmbientOcclusion,
   `Metalness`→Metallic, `Opacity`→Opacity, `Displacement`→**parallax only —
   do NOT tessellate** (8 GB VRAM budget). Then enter the `Tiling` from §2.5 in a
   `TextureCoordinate` node.
5. **Decide the world size for `Planks021`** (wood — no audited value).
6. **Import the 10 HDRIs by hand** and build the SkyAtmosphere. ambientCG ships
   **`.exr`** (`<ID>_1K_HDR.exr`) — there is **no `.hdr`** in those two archives.
   Poly Haven ships 8 × `.hdr` (Radiance, `#?RADIANCE` magic verified). All are
   **1K**, so a night sky from them will be soft at the horizon. Out of scope for
   this script.
7. **Give `street_lamp_01/02._bulb` and the two `*_light` emissive slots real
   emissive materials**, and `rollershutter_door._graffiti` a decision about
   borrowing the door's `arm`/`nor_gl` (§4.4).
8. **Confirm the 1024×512 Tiling by eye** against the 1024×1024 ground (§2.5).
9. **Clear the remaining licence blockers** — this batch is CC0-clean
   (`download_log.md` §6), but the 4 Sangam tracks and the 44 XTTS-v2
   non-commercial voice lines are untouched and still block a public build.

---

## 7. Verification

`$L = "E:\GNight\Saved\Logs\NightWithGrandpa.log"` — take a fresh log per run
(`Saved\Logs\` keeps ~12 rotated sessions, so grep the newest, and note the
timestamps). The authoritative check is always the **file**, not the log.

### 7.1 Job C — meshes

```powershell
# a) smoothing warning. EXPECTED: 0 hits, both BEFORE and AFTER the run.
Select-String -Path $L -Pattern "No smoothing group information","Generic_Mesh_NoSmoothingGroup"
#   Per the brief: CheckSmoothingInfo guards on bFirstMesh (FbxMainImport.cpp:3246),
#   so it fires AT MOST ONCE per importer lifetime -- 5 warnings would mean 5
#   separate imports. But it is FBX-only and OBJ cannot trigger it (§5.1), so
#   0 is the correct result and its correctness is the finding, not a pass/fail.

# b) Interchange OBJ activity (LogInterchangeObjImport, InterchangeOBJTranslator.cpp:28)
Select-String -Path $L -Pattern "LogInterchangeObjImport","LogInterchangeImport","LogInterchange"

# c) AUTHORITATIVE: 5 new _v3 meshes on disk
Get-ChildItem E:\GNight\Content\Art\Factory\SM_Factory*_v3.uasset | Select-Object Name,Length
#   expect exactly 5: Column, Floor, Machine, Shelf, Wall

# d) actors actually point at _v3  (needs the editor: load L_FactoryNight,
#    then in the Python console)
#    [a for a in unreal.EditorLevelLibrary.get_all_level_actors() ...]
#    or simply: grep the SAVED .umap for _v3 and confirm _v2 count fell
Select-String -Path E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap -Pattern "_v3" -Encoding Byte -Quiet
```

Compare the `_v2`/`_v3` counts in the map **before and after** the save in §6.1.
`replace_existing=False` means the old `_v2` assets are still on disk — that is
intended, not a failure.

### 7.2 Job A — textures

```powershell
# a) AUTHORITATIVE: per-material map counts, must match the manifest exactly
Get-ChildItem E:\GNight\Content\Art\ACG -Recurse -Filter *.uasset |
  Group-Object Directory | Select-Object Count,Name
#   Asphalt033 6 | Asphalt031 6 | PavingStones036 6 | PavingStones046 6
#   PavingStones151 6 | Gravel043 6 | Ground109 6 | CorrugatedSteel009 7
#   MetalWalkway014 8 | Rust004 6 | Bricks075A 6 | Bricks097 6
#   Plaster007 6 | PaintedPlaster017 5 | Planks021 6
#   Rust004 and PaintedPlaster017 being 6 and 5 is CORRECT (no AmbientOcclusion).

# b) no Godot/Blender contaminant ever landed in Content
Get-ChildItem E:\GNight\Content -Recurse -Include *.usdc,*.mtlx,*.tres -File | Measure-Object

# c) import errors
Select-String -Path $L -Pattern "Failed to import","ImportFactory","LogTexture: Error"

# d) sRGB correctness, in the editor, on ONE grayscale texture (the §4.1 trap)
#    select T_Asphalt033_Roughness -> sRGB must be UNCHECKED
```

### 7.3 Job B — glTF models

```powershell
# a) AUTHORITATIVE: new static meshes
Get-ChildItem E:\GNight\Content\Art\PH_Props,E:\GNight\Content\Art\PH_Industrial -Filter *.uasset |
  Where-Object { $_.Name -like "SM_*" } | Select-Object Name,Length
#   expect 20 EXISTING (already imported from FBX) + 22 NEW = 42
#   if you see 30+8 duplicated names, the skip list failed -- investigate

# b) the 8 must NOT have been re-imported under a new name
#    (concrete_road_barrier, dry_branches_medium_01, industrial_caged_sconce,
#     large_iron_gate, modular_airduct_rectangular_01,
#     modular_industrial_pipes_01, rollershutter_door, wooden_ladder)

# c) Interchange accepted the file
Select-String -Path $L -Pattern "LogInterchange","gltf","GLTF"
#   a materials warning here is EXPECTED and benign:
#   "UInterchangeGLTFPipeline: Some required packages are missing. Material
#    import might be wrong." -- InterchangeGltfTranslator.cpp:484

# d) slot mismatches were reported, not crashed
#    -> ingest_report.txt, section "slot mismatches"

# e) per-model report
Get-Content E:\GNight\_staging\build\ingest_report.txt | Select-String "slots="
```

### 7.4 Both jobs — the report

`ingest_report.txt` ends with a `CAPABILITY REPORT` table, the warning/note
lists, and the manual remainders. **`ingest_report.json`** carries the same
machine-readably. If any required capability shows `MISSING`, the script aborts
before importing anything — that abort is the loud failure the brief asked for,
and it means an engine/plugin problem, not something to code around.

### 7.5 Not verified by any of this

Per the project's eyes-after-every-iteration rule, **nothing here is
visually verified.** This runbook proves bytes, settings, slot counts, file
counts and API contracts. Whether `Asphalt033` actually reads correctly against
the park ground at night, whether the normals are the right way round, and
whether the factory meshes shade properly all still need a PIE screenshot.
`§5.1` in particular is a *code-path* argument, not an observed import: the
brief correctly notes the `s 1` fix has never been verified by an actual import,
and after this run it still will not have been — because the OBJ path never
calls the code that would warn.
