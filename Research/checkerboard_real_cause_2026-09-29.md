# Checkerboard real cause — `L_TowerNight` walls

**Date:** 2026-09-29 · **Lane:** read-only forensic · **Verdict: SOLVED from binaries.**
**No editor, no UBT, no git, no `Config\`, no `.uasset` written.** One file created: this one.

---

## 0. Answer in one line

The checkered walls are **not** an authored material. `SM_Tower_Ground` and `SM_Tower_ShaftShell`
still have **`/Engine/EngineMaterials/WorldGridMaterial`** baked into
`FStaticMesh::StaticMaterials[0].MaterialInterface` **inside the mesh assets**. That engine
material *is* a checkerboard. The generator's stage 5 never wrote those two slots because at the
time it ran the two `.uasset` meshes **did not exist yet**, and no re-run happened after they were
imported.

---

## 1. The fault is in the SLOT, not in the graph

Byte-scan of every Tower mesh (UTF8→Latin1, `.Contains()` on the raw bytes):

| Mesh `.uasset` | Material string found in the asset |
|---|---|
| `SM_Tower_Ground.uasset` | **`WorldGridMaterial`, `EngineMaterials`** |
| `SM_Tower_ShaftShell.uasset` | **`WorldGridMaterial`, `EngineMaterials`** |
| `SM_TowerShaft` / `SM_TowerDecks` / `SM_TowerLadder` / `SM_Tower_Tank` / `SM_TowerRoofDeck` / `SM_TowerFinial` / `SM_TowerBridge` / `SM_TowerWindow` / `SM_TowerServiceSlot` | `M_Tower_Metal`, `LevelMats` |
| `SM_TowerPumpHall.uasset` | `M_Tower_Concrete`, `LevelMats` |
| `SM_TowerLampRoom_Glass` / `SM_TowerWindow_Glass` / `SM_WindowGlowPlane` | `LevelMats` |

`WorldGridMaterial` appears in **zero** of the 26 assets under `Content/Art/LevelMats/`.

The override is on the **mesh**, not the level instance. Dump of
`SM_Tower_ShaftShell.uasset` (80 383 B), byte offset 4185, `StaticMaterials` property:

```
...SrcLightmapIndex.@D......StaticMaterial..:}.....StaticMaterials...@.....
StaticMeshDescriptionBulkData...l.....StaticMeshSourceModel..3......StrProperty.;.
r$....StructProperty.0.......TerminationCriterion.B.......TextureImportance.c[......
.../Engine/EngineMaterials/WorldGridMaterial...1.$.../Game/Art/Tower/SM_Tower_ShaftShell...
|v..../Script/InterchangeEngine.../Script/NavigationSystem...$/....BodySetup....
```

(`SM_Tower_Ground.uasset` identical in kind.) The presence of
`/Script/InterchangeEngine` + `InterchangeAssetImportData` shows this mesh came in through
**Interchange import**, which is what puts the engine default into slot 0.

The capture sidecar independently agrees, per-actor and resolved via `unreal` rather than the
object bridge (`gate_towernight_02_close_texture.txt`, MATERIAL CENSUS block):

```
  SM_Tower_Ground                    mesh=/Game/Art/Tower/SM_Tower_Ground      slots=1
      -> /Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial
  SM_Tower_ShaftShell                mesh=/Game/Art/Tower/SM_Tower_ShaftShell  slots=1
      -> /Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial
```

Every other row in that census resolves to `/Game/Art/LevelMats/…`. So the checkered
surfaces are exactly the two actors, and the clean railing / decks / ladder are
`M_Tower_Metal`.

---

## 2. `WorldGridMaterial` really is a two-scale checker

String extraction from
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Content\EngineMaterials\WorldGridMaterial.uasset` (30 169 B).
`MaterialExpressionComment` payloads are the giveaway — they are authored labels that ship inside
the asset:

| String found | Count |
|---|---|
| `Create Checkerboard` | 1 |
| `Checkerboard Subdivisions` | 1 |
| `Master Grid Scale` | 1 |
| `TextureSample` | 1 |
| `Checker` (total) | 2 |
| `MaterialFunction` | 3 |

Sampled texture imports inside it:

```
/Engine/EngineMaterials/T_Default_Material_Grid_M
/Engine/EngineMaterials/T_Default_Material_Grid_N
```

Graph node classes present: `MaterialExpressionTextureSample`, `TextureCoordinate`, `Multiply`,
`Add`, `Divide`, `OneMinus`, `ComponentMask`, `LinearInterpolate`, `Clamp`,
`Constant`, `Constant3Vector`, `MaterialFunctionCall`, plus a `CameraDepthFade` function call.

`T_Default_Material_Grid_M.uasset` (134 708 B) is a real `Texture2D` whose `Source` is
`T_Default_Material_Grid_M.TGA` (`ETextureSourceFormat`/`CompressionFormat`/`SizeX`/`SizeY`/
`NumMips`/`ImportedSize` all serialised, JFIF payload embedded). Its `SizeX`/`SizeY` values are
**UNVERIFIED** — I did not parse the property table.

**Reading:** a master-scale world-space grid, a checkerboard laid into it, subdivided, sampled
from a grid texture plus its normal map, depth-faded. That accounts for both observed scales and
for seam lines, and it explains the brief's "two-scale checker with seams" without needing UVs
to be wrong. The comment strings and the sampled texture are **VERIFIED**; that this specific
graph produces the *exact* pixel pattern in `gate_towernight_02_close_texture.png` is a **strong
inference**, not a render I performed.

---

## 3. Root cause: stage 5 hard-failed on these two, then nothing re-ran

The recipe was never wrong.

- `ingest_level_materials.py:637` — `"SM_Tower_ShaftShell": ("M_Tower_Metal", "GN_Tower_Metal", 1)`
- `ingest_level_materials.py:634` — `"SM_Tower_Ground": ("M_Concrete002_Ground", "GN_Ground_Concrete002", 1)`
- `ingest_level_materials.py:726` — `SM_Tower_Ground` is a `BORROW` of `/Game/Art/AC_Concrete002`
- `ingest_level_materials.py:2772-2775` — stage 5's own header: *"The fix is on the MESH, not the
  actor. Each mesh's `FStaticMaterial::MaterialInterface` is
  `/Engine/EngineMaterials/WorldGridMaterial`; writing slot 0 repairs the asset."*

The generator **predicted this exact failure in advance** and said what to do about it
(`_staging/build/level_materials_report.txt:164-165`):

```
NOTE  SM_Tower_Ground has a .obj in E:\GNight\_staging\geo\out and a row above, but no .uasset
      in /Game/Art/Tower or /Game/Art/Home yet. Stage 5 hard-fails on a missing mesh, so this
      must be imported and saved before the --real run reaches stage 5.
NOTE  SM_Tower_ShaftShell has a .obj in E:\GNight\_staging\geo\out and a row above, but no
      .uasset in /Game/Art/Tower or /Game/Art/Home yet. ...
```

The mesh-missing branch is `ingest_level_materials.py:2821-2824` — `fail(...)`, `bad += 1`,
`continue`. And the run **did** hard-fail on exactly those two
(`level_materials_report.txt:893` and `:896`):

```
FAIL  SM_Tower_Ground: no .uasset found in /Game/Art/Tower or /Game/Art/Home
FAIL  SM_Tower_ShaftShell: no .uasset found in /Game/Art/Tower or /Game/Art/Home
```

**Timestamps close the loop** (asset mtimes):

| Time (local) | Written |
|---|---|
| 07:53:38 | `M_Tower_Metal.uasset`, `M_Tower_Concrete.uasset` |
| 07:53:39–40 | the 13 other Tower meshes — **all correctly carrying `M_Tower_Metal`** |
| **09:31:10** | `SM_Tower_Ground.uasset` + `_W3`, `SM_Tower_ShaftShell.uasset` + `_W3` |

So the ordering is: generator ran at 07:53, hard-failed the two meshes that didn't exist; the two
meshes were then imported and saved at 09:31:10, landing on the engine default; the generator was
never re-run afterwards. The 09:31:10 write is also the *only* Tower batch that produced `_W3`
lightmap-UV companions, consistent with a first-time import rather than a slot edit.

The 07:53 run also **crashed on shutdown** after doing its work —
`_staging/build_round4_materials_stdout.log`, tail,
`2026.09.29-02.53.45:220` `LogWindows: Error: Fatal error! Unhandled Exception:
EXCEPTION_ACCESS_VIOLATION … UnrealEditor-SemanticSearch.dll`. (Log clock is UTC; local 07:53:45
= UTC+5, consistent with the sidecar's `captured_utc 04:55:48Z` against a 09:55:36 mtime.)
`REAL RUN COMPLETE` never printed, so nobody read the two `FAIL` lines out of that run.

---

## 4. Why the three prior hypotheses came back wrong (and one was worse than wrong)

**H1 — "the albedo samples a non-existent texture."** I reproduced the scan: literal `T_T_`
across every file under `Content/` returns **0 hits**. That result is **true and vacuous**.
No texture set in this project is named `T`, so `T_T_` is a name that cannot exist. The real
assets are `T_Rust004_Color`, `T_Plaster007_Color`, … and they are all present and referenced —
`Content/Art/LevelMats/T/` holds **27** `.uasset` across 7 set folders (`Asphalt033`,
`Bricks097`, `CorrugatedSteel009`, `PaintedPlaster017`, `Planks021`, `Plaster007`, `Rust004`).
`M_Tower_Metal.uasset` serialises all four full paths plus `T_Rust004_Color` /
`_Metalness` / `_NormalDX` / `_Roughness`, on a `MaterialExpressionTextureSampleParameter2D`
driven by a `MaterialExpressionTextureCoordinate`.

The `T_T_` incident was real once and is **already fixed** — the script documents it at
`ingest_level_materials.py:155-166` and `:201-213`: `tex.get_name()` already returned
`T_Rust004_Color`, a literal `"T_"` doubled the prefix into `<T_><T_>Rust004_Color`, and it
"shipped into 13 materials". `texture_object_name()` (`:210-213`) now uses the name verbatim and
**raises** on a doubled prefix. So the correct reading of the byte-scan was "the bug is fixed and
the textures are wired", not "the albedo samples nothing".

**H2 — generator history / dirty graph.** Same scan. Refuted for the same reason, and now
positively: the run log *is* the history, and it names the two meshes in plain text.

**H3 — DLSS/TSR lattice.** Correctly refuted by the sidecar (`r.AntiAliasingMethod=1`,
`r.NGX.DLSS.Enable=0`). Confirmed non-temporal.

**The one step the previous lane took too far:** from "per-material, has UVs and seams, so not a
filter lattice" it concluded the cause was *inside the material graph*. It is inside the material
**slot** — a completely different material, the engine default. Scanning the 18 authored
`LevelMats` graphs can never find it, because none of them is on those surfaces. That is the same
blind spot as H1, one level up: the search was scoped to the authored assets when the surface is
not using one.

---

## 5. Ranked candidates, each with its decisive test

| # | Candidate | Status | Decisive test | Result |
|---|---|---|---|---|
| 1 | Engine-default `WorldGridMaterial` in slot 0 of two meshes | **CONFIRMED** | Byte-scan the mesh `.uasset` for `WorldGridMaterial`; independently, read the engine asset for checker nodes | **Hit.** Mesh carries it; engine asset carries `Create Checkerboard` + `T_Default_Material_Grid_M` |
| 2 | Procedural checker inside an authored material graph | ELIMINATED | Byte-scan all 26 `LevelMats` assets for `WorldGridMaterial` / checker node names | **0 hits.** Authored materials sample real `T_*` textures on `TextureSampleParameter2D` |
| 3 | `UTiling`/`VTiling` off by orders of magnitude | ELIMINATED | Read the generator's computed tiling plan | `M_Tower_Metal` **0.4000 / 0.4000**, `M_Tower_Concrete` **0.5000 / 0.5000** repeat/m (`level_materials_report.txt:278-279`, `:263-264`) = one repeat per 2.5 m / 2 m. Formula at `ingest_level_materials.py:44` |
| 4 | Mesh tangent/UV setup | ELIMINATED as primary | Does the guilty material read UVs at all? | `WorldGridMaterial` drives from world position / `TextureCoordinate` of world space, and the sibling meshes with identical import settings are clean. Also cannot explain why the pattern is per-material in one frame |

**The single inspection that settles it** — and it has already been performed here: open
`Content/Art/Tower/SM_Tower_ShaftShell.uasset` and read `StaticMaterials[0].MaterialInterface`.
It is `/Engine/EngineMaterials/WorldGridMaterial`. No editor is needed; the import string is in
the bytes at offset 4185.

---

## 6. The fix

**Minimal fix (write action — editor lane, NOT performed here):** re-run stage 5 so it writes
slot 0 on the two meshes. The recipe is already correct and already in `ASSIGN`; only the write
was missed. `SM_Tower_ShaftShell` → `M_Tower_Metal`; `SM_Tower_Ground` → the borrowed
`/Game/Art/AC_Concrete002/M_Concrete002_Ground`.

```powershell
# editor lane.  --skip-textures only: stage 1 is already done and is the slow part.
UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject `
  -ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py --real --skip-textures
```

**`--skip-materials` must NOT be used.** `stage5_slots()` is nested inside
`if not args.skip_materials:` at `ingest_level_materials.py:3009-3016` — that flag skips the fix,
not just the redundant work. `--skip-slots` (`:2939`, gate at `:3017`) would also skip
`stage6_save()`. Dry-run is the default mode (`:2973`), and the canonical `--real` command is
printed by the script at `:2991-2992`.

Acceptance: re-scan both meshes for `WorldGridMaterial` → must be 0 hits, and
`M_Tower_Metal` / `M_Concrete002_Ground` must appear. Then re-capture
`gate_towernight_02_close_texture.png` and confirm the wall envelope matches the railing.

**Two follow-ups worth fixing, both verified in the source:**

1. **The script's own closing self-check is a false green.**
   `ingest_level_materials.py:3026-3027` prints *"No slot was left on WorldGridMaterial. Nothing
   was defaulted silently."* whenever `RESULT["unfilled"]` is empty — but the mesh-missing branch
   at `:2821-2824` only calls `fail()` and increments `bad`; it never records into
   `RESULT["unfilled"]`. The 07:53 run printed both `FAIL` lines (report `:893`, `:896`) **and**
   that reassurance (report `:968`) in the same pass. Gate the line on `bad`/`FAILS` instead.
2. **A crash swallowed the failure report.** The run died in `UnrealEditor-SemanticSearch.dll`
   on exit, so `REAL RUN COMPLETE` never printed and the two `FAIL` lines were never surfaced.
   Any post-mortem sweep of `_staging/build_round4_materials_stdout.log` should be treated as
   authoritative even when the run "looks" complete.

---

## 7. Honest limits

- I did not open the editor, render, or launch UBT. Every claim above is from a byte scan, a
  file read, or a file timestamp.
- `T_Default_Material_Grid_M`'s `SizeX`/`SizeY` are **UNVERIFIED**; I did not parse the
  property table. The checker semantics rest on the two authored comments and the asset's own
  name, both read from the binary.
- The pixel-level correspondence between that graph and the exact checker in
  `gate_towernight_02_close_texture.png` is a **strong inference**, not a render.
- `SM_Tower_Ground` sits on the same engine material, but whether the *specific* checkered
  surface in shot 02 is the ground, the shell, or both is **UNVERIFIED** — the fix is identical
  for both, so it does not gate the repair.
- I did not confirm *which* tool or lane created the two meshes at 09:31:10, only that it
  happened after the last generator run and that it is an Interchange import.
