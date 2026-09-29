# M_Tower_Metal — root cause of the EYES GATE failure

**Lane:** read-only forensic. **Date:** 2026-09-29.
**Artefacts read:** `Content\Art\LevelMats\M_Tower_Metal.uasset` (26 515 B, mtime 2026-09-29 04:53:11),
all 27 `.uasset` in that folder, `_staging\build\ingest_level_materials.py` (165 524 B, mtime
2026-09-29 06:45:36), and the engine tree at `C:\Users\Ignat\UE5.8\UE_5.8`.
**Not touched:** no editor, no UBT, no git, no `Config\`, no `.uasset` written. This file is the only
artefact created.

Everything below is either cited to a byte offset in a named file, cited to `file:line`, or marked
`UNVERIFIED`. Nothing is inferred and presented as fact.

---

## 0. The two facts that dominate everything else

**F1 — the shipped materials are older than the script that is supposed to fix them.**

| Artefact | mtime |
|---|---|
| newest of all 27 `.uasset` in `Content\Art\LevelMats\` | 2026-09-29 **04:53:12** |
| `ingest_level_materials.py` | 2026-09-29 **06:45:36** |

**112.4 minutes.** Every material, the MPC and all seven `MI_*` were written in a single burst at
04:53:11–12. The script has not been run since its last edit. **Whatever the current source does,
none of it is in these bytes.** Any statement about the current script's behaviour is a statement
about the *next* run, not about the shipped asset.

**F2 — a name is in the name table only if it was serialized in this package.** UE builds
`Linker->NameMap` from names actually written (`SavePackage2.cpp:2398-2406`, and the assertion at
`:2401` that `NameCount == Linker->NameMap.Num()`). So a string I recovered from the name-table
region is a string this package serialized. That is what makes the next section load-bearing.

---

## 1. Finding 1 — `/Engine/EngineResources/DefaultTexture`

### 1a. The asset is real, and it is in 6 of 18 materials

Exhaustive length-prefixed-ASCII enumeration of the name/import region (byte-independent scan, no
greedy skipping) gives, for `M_Tower_Metal.uasset`:

| byte offset | string |
|---|---|
| 551 | `/Engine/EngineResources/DefaultTexture` (39 B) |
| 1669 | `DefaultTexture` (15 B) — the import's object name |
| 639 / 693 / 751 / 808 | `/Game/Art/LevelMats/T/Rust004/T_Rust004_{Color,Metalness,NormalDX,Roughness}` |
| 2691 | `MPC_TowerWet` |
| 4378 | `MaterialExpressionTextureSampleParameter2D` |

All four Rust004 maps **are** imported. Across the folder, `/Engine/EngineResources/DefaultTexture`
appears in exactly these six materials and no others — 6 of the 18, and all six are `build_pbr`:

`M_Tower_Metal`, `M_Home_Metal`, `M_Home_Metal_Brass`, `M_Home_Metal_Painted`, `M_Home_Walls`,
`M_Home_Ceiling`.

**That split is not random — it is exactly the `AmbientOcclusion` split.** Restricting to the
thirteen `kind="pbr"` recipes:

| `maps` contains `AmbientOcclusion`? | recipes (line) | carry the DefaultTexture import? |
|---|---|---|
| **no** | `M_Tower_Metal` (`:417`), `M_Home_Walls` (`:435`), `M_Home_Ceiling` (`:442`), `M_Home_Metal` (`:510`), `M_Home_Metal_Painted` (`:519`), `M_Home_Metal_Brass` (`:529`) | **6 of 6 — yes** |
| **yes** | `M_Tower_Concrete` (`:407`), `M_Home_Courtyard` (`:449`), `M_Home_Well` (`:456`), `M_Home_Roof` (`:463`), `M_Home_Floor` (`:479`), `M_Home_Floor_Wet`, `M_Home_Wood` (`:497`) | **7 of 7 — no** |

13/13 with no exceptions. The one material outside this table that also has no `AmbientOcclusion`,
`M_Home_Curtain_PLACEHOLDER` (`:582`, `kind="fabric_ph"`), is built by a different function
(`build_fabric_placeholder`, `:2541`) which creates only two samples and carries **no** DefaultTexture
reference — so the rule is about `build_pbr`, not about the flag in isolation.

### 1b. Why the engine default can end up on a sample — engine source

`Engine\Source\Runtime\Engine\Private\Materials\MaterialExpressions.cpp:4353-4370`:

```cpp
UMaterialExpressionTextureSampleParameter2D::UMaterialExpressionTextureSampleParameter2D(...)
    : Super(ObjectInitializer)
{
    struct FConstructorStatics
    {
        ConstructorHelpers::FObjectFinder<UTexture2D> DefaultTexture;
        FConstructorStatics()
            : DefaultTexture(TEXT("/Engine/EngineResources/DefaultTexture"))   // :4362
        { }
    };
    static FConstructorStatics ConstructorStatics;
    Texture = ConstructorStatics.DefaultTexture.Object;                        // :4368
}
```

The base class does **not** do this — `MaterialExpressionTextureBase.h:28` declares
`TObjectPtr<UTexture> Texture;` with no initializer, and
`UMaterialExpressionTextureSample`'s own constructor (`MaterialExpressions.cpp:2570+`) never assigns
it. The default is specific to `...SampleParameter2D` (also `...SampleParameterCube` at `:4443`,
`...Volume` at `:4648`, `...AntialiasedTextureMask` at `:19548`, and `...SampleParameter` at `:4079`).

**Consequence: every node the script creates at `ingest_level_materials.py:2080` is born already
holding `/Engine/EngineResources/DefaultTexture`, and it keeps it unless `setp(n, "texture", tex)`
at `:2090` succeeds.**

### 1c. The script has two paths that leave it that way

```python
2079  def sample(self, tex, tc, x=-1200, y=0, group="PBR", name=""):
2080      n = self._mk("TextureSampleParameter2D", x, y)      # node created, Texture = DefaultTexture
2081      if n is None:
2082          return None
2083      if tex is None:
2087          self.errors.append("TextureSampleParameter2D %r has no texture: ...")
2089          return None                                     # <-- node LEFT IN THE GRAPH, never assigned
2090      setp(n, "texture", tex, "TextureSampleParameter2D")  # <-- return value not checked
...
2114      return n
```

The comment at `:2084-2085` already names this exact hazard: *"Creating a sample with a null texture
gives a node that samples the engine default, which looks like a real material and hides the fault."*
Two independent gaps remain:

- `:2083-2089` returns with the node already created and never assigned. `build_pbr:2669-2671`
  populates `tex[k]` from `U.load_asset(...)` and a `None` there lands exactly here.
- `:2090` ignores `setp`'s result. `setp` (`:1629`) records a failure in `self.errors` but `sample`
  returns the node anyway at `:2114`, so a texture that failed to be written leaves the default in
  place with a real-looking node.

**Which of these actually fired for these six materials is `UNVERIFIED`.** All four Rust004 textures
exist on disk with mtime 04:53:01, ten seconds before the materials were written, so for
`M_Tower_Metal` a missing-file explanation does not fit. The `setp`-failed path, or a run of a
script version that had a different map list, both remain open.

### 1d. What `/Engine/EngineResources/DefaultTexture` actually is — MEASURED, and it is not a checkerboard

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Content\EngineResources\DefaultTexture.uasset` is 33 926 B and
carries an embedded PNG at byte offset 5812. I decoded it (IHDR + 4 IDAT chunks, zlib, un-filtered):

```
128 x 128, 8-bit RGBA, 28 017 bytes of IDAT
distinct colours : 255
luma min/max/mean: 83.7 / 200.0 / 136.0
top colours      : rgb(135,155,146) rgb(134,153,142) rgb(123,143,135) rgb(134,150,139) ...
luminance map    : a uniform field of '+' and '=' with isolated '*' and '#'
                   -- no lattice, no grid, no periodic structure at any scale
```

It is a **desaturated grey-green noise/cloud field, mean ≈ rgb(128,148,139)**.

**The editor lane's characterisation is REFUTED.** It is not a checkerboard, and it is not a grid.
The previous lane's own decode ("128x128, 255 colours, soft grey-green cloud, no lattice") is
**CONFIRMED** — I reproduced every figure.

I also searched the engine shaders for a material-sampler checkerboard fallback and there is none.
The only `Checker*` hits under `Engine\Shaders\` are SSS override (`BasePassPixelShader.usf:1248`,
`Substrate.ush:4906`), motion-vector visualisation (`VisualizeMotionVectors.usf:89`), shader-print
(`ShaderPrintDrawPattern.usf:8`), post-process test image (`PostProcessTestImage.usf:43`) and
geometric AA (`GBufferHelpers.ush:292`). **None of these fires for an ordinary opaque PBR material
in PIE.** A null texture in UE samples a real texture object, not a procedural checker.

### 1e. So what would a DefaultTexture-bound surface look like?

Not a checkerboard — a **flat, detail-free, slightly green-grey surface**, mean luma 0.53, no
albedo variation and no normal-map relief. Under this material's own wetness chain
(`ingest_level_materials.py:2442-2446`, dark ×0.55 and a cold tint toward `(0.06,0.055,0.045)` at
wetness 0.85) it would read as a nearly uniform dark grey-green. **That is a much better fit for
"some surfaces look right and others do not" than a checkerboard is**, and it is a different fix.

**`UNVERIFIED`:** whether the reference sits on a sample that is *live* (reachable from
`MP_BaseColor`/`MP_Normal`/`MP_Roughness`) or on an *orphan*. The name table cannot distinguish them
and the orchestrator's own forward walk — which found every live sample resolving to a correct
asset — is evidence that any such sample is an **orphan**, not a live one. If it is an orphan it
contributes **nothing** to the render.

---

## 2. Finding 2 — duplicate parameter names

### 2a. The name table cannot show this, and the premise is wrong

FNames are interned. Two different `TextureSampleParameter2D` nodes with `ParameterName = Metalness`
**share one FName and therefore one name-table entry**. The name table has exactly one `Metalness`
(2673), one `Normal` (2783), one `Roughness` (3231), one `Albedo` (927) — as it must whether there is
one such node or nine. *Enumerating the name table cannot detect duplicate parameter names.* (The
same applies to the two `++UE5+Release-5.8` entries at 437 and 469, which are two distinct FName
entries for one string — visibly not a "duplicate parameter".)

**Verdict: UNVERIFIABLE from the bytes, and the orchestrator's suggested method cannot verify it.**

### 2b. The current source cannot produce a duplicate

`build_pbr` calls `sample()` exactly once per map, with four distinct literal names, and only when
the recipe declares the map (`:2424-2427`, AO guarded at `:2429-2430`):

```
2424  col = m.sample(tex.get("Color"),   tc, -1200, -200, "PBR", name="Albedo")
2425  nrm = m.sample(tex.get("NormalDX"), tc, -1200,    0, "PBR", name="Normal")
2426  rgh = m.sample(tex.get("Roughness"),tc, -1200,  200, "PBR", name="Roughness")
2427  met = m.sample(tex.get("Metalness"),tc,-1200,  400, "PBR", name="Metalness")
```

One clean call each. **A duplicate therefore requires a second build over a non-empty graph.**

### 2c. Two leftover names in `M_Tower_Metal` prove a second build happened

Both are in the name table, so both were serialized (F2), and **neither is producible by the current
source for this recipe**:

1. **`T_T_Rust004_Color`** at byte 3650. `sample():2096` sets
   `parameter_name` to `name or texture_object_name(tex)`, and `build_pbr` always supplies a `name`,
   so `texture_object_name` is unreachable from `build_pbr` — and it **raises `ValueError`** on a
   doubled `T_` prefix anyway (`:211-215`). No texture by that name is imported, so this is not an
   import object name. **It is a `ParameterName` FName left by a pre-fix run. VERIFIED.**

2. **`Metallic`** at byte 2656. This recipe has `metallic="map"`, so `build_pbr:2470-2471` takes
   `m.to_prop(met, MP_METALLIC)` and creates **no** `ScalarParameter`. The name cannot come from this
   recipe. (Control: `Metallic` *is* legitimately present in `M_Home_Roof` (`metallic=0.10`),
   `M_Home_Metal_Painted` (`0.15`), `M_Home_Metal_Brass` (`1.00`), the two glass materials
   (`build_glass:2524`) and `M_Home_Curtain_PLACEHOLDER` (`build_fabric_placeholder:2550`) — and in
   `M_Home_Metal`, which also has `metallic="map"` and should not have it either.)
   **VERIFIED** as a leftover for `M_Tower_Metal` and `M_Home_Metal`.

The folder-wide pattern is consistent: every PBR material carries `T_T_<set>_Color`; the eight that
declare `AmbientOcclusion` additionally carry `T_T_<set>_AmbientOcclusion`. **Why the pre-fix run
labelled Color and AO but not NormalDX/Roughness/Metalness is `UNVERIFIED`** — it needs the old
script revision, which is not on disk.

### 2d. "36 expressions" does not survive a size check

`GetNumMaterialExpressions` is `Material->GetExpressions().Num()`
(`MaterialEditingLibrary.cpp:549-557`), and `UMaterial::GetExpressions()` returns
`GetEditorOnlyData()->ExpressionCollection.Expressions` (`Material.cpp:1609-1612`). It is the real
export count, not an inflated one.

A clean `build_pbr` for `M_Tower_Metal`'s recipe creates exactly **20** nodes:

```
 1 TextureCoordinate        :2067/:2419          11 LinearInterpolate (dark)      :2442
 2 Sample Albedo            :2424                12 Multiply (base_dark)          :2444
 3 Sample Normal            :2425                13 Constant3Vector (wet_tint)    :2445
 4 Sample Roughness         :2426                14 LinearInterpolate (base)     :2446
 5 Sample Metalness         :2427                15 Constant3Vector (flat n)     :2451
 6 ScalarParameter Wetness  :2433                16 Constant (norm_dry 1.00)     :2452
 7 CollectionParameter      :2434                17 Constant (norm_wet 0.40)     :2452
 8 Multiply (wet)           :2435                18 LinearInterpolate (nstr)      :2452
 9  Constant3Vector (1,1,1) :2442                19 LinearInterpolate (n_final)   :2454
10 Constant3Vector (.55)    :2442                20 LinearInterpolate (r_final)   :2465
```

(AO skipped — `:2429`; `tint=None` — `:2439`; no `roughness_bias`/`roughness` keys; `metallic="map"`
— `:2471` adds no node.)

`M_Home_Walls` (3 maps, no AO, no tint) is the same shape minus one sample = **19 nodes**, and it is
**25 617 B**. `M_Tower_Metal` is **26 515 B**. Δ = **1 node / +898 B**. Cross-checks on the same
model: `M_Home_Ceiling` predicts 25 617 + 2×898 = 27 413 vs 27 460 actual (**+0.2 %**);
`M_Tower_Concrete` predicts 28 311 vs 27 891 actual (−1.5 %).

**36 exported expressions would require ≈ 25 617 + 17×898 ≈ 40 900 B. The file is 26 515 B.**

So the 36 figure and the file size are mutually inconsistent. One of them is wrong. **Which one is
`UNVERIFIED`** — I can measure bytes but not exports without the editor. Note that both are
consistent with **at least one** leftover node (2c) and neither requires a full second stack.

---

## 3. Finding 3 — `MP_*` driven by `LinearInterpolate`

**INTENT. Not a defect. VERIFIED.**

`build_pbr`'s docstring (`:2411-2418`) states it: `r.Substrate.EnableLayerSupport=False`
(`DefaultEngine.ini:204`) is non-negotiable, so the wetness blend is explicit Lerp/Multiply nodes
rather than a `SubstrateLayerBlend`. The four targets are `WET_DEFAULTS` (`:393-404`).

```
2442-2443  dark       = Lerp((1,1,1), (0.55,0.55,0.55), wet)   -- base colour x1.0 -> x0.55
2446       base_final = Lerp(base_dark, (0.06,0.055,0.045), wet)   -> MP_BaseColor   :2447
2452-2453  nstr       = Lerp(1.00, 0.40, wet)                 -- normal strength x1.0 -> x0.40
2454       n_final    = Lerp((0.5,0.5,1.0), nrm, nstr)        -> MP_Normal      :2455
2465       r_final    = Lerp(r_out, 0.18, wet)                 -- roughness 0.72 -> 0.18
2466                                                        -> MP_Roughness   :2466
```

`MP_BaseColor`, `MP_Normal` and `MP_Roughness` are **all three** driven by a `LinearInterpolate` by
design — there is no line to fix. `MaterialExpressionLinearInterpolate` is present in the name table
of **all 16 PBR and glass materials**, which is what a correct build looks like.

It explains no checkerboard, and per §1d no checkerboard exists to explain. It is also **not** the
reason some actors look wrong: 17 actors sharing one correctly-built material all render identically.

---

## 4. Can the generator leave a dirty graph? — YES, and here is the line

The previous lane claimed this was fixed: that the old `"(graph emptied)"` print was outside the
`if deleter is not None` block, and that the current file now reads the count back and raises
`GraphError`.

**The `GraphError` is real. The verification is not unconditional. The claim is PARTIALLY true.**

```python
2319  before = None
2320  counter = probe("MaterialEditingLibrary.get_num_material_expressions", ...)
2322  if counter is not None:
2323      try:
2324          before = int(counter(asset))
2325      except Exception:
2326          before = None                                        # <-- silently None
2327  deleter = probe("MaterialEditingLibrary.delete_all_material_expressions", ...)
2329  if deleter is not None:
2331      deleter(asset)
2335  if before:                                                    # <-- THE HOLE
2336      after = int(counter(asset)) ...
2339      if after: ... per-node fallback ... raise GraphError
2374  else:
2375      say("     graph emptied: no expression count available on this build; the bulk "
2376          "deleter was %s" % ("called" if deleter is not None else "NOT BOUND"))
        # <-- NO GraphError. Build proceeds on whatever the graph contains.
```

`ingest_level_materials.py:2335` is the line. If `counter` is unbound (`:2322` false) or raises
(`:2326`), `before` is `None`, `if before:` is false, and control falls to the `else` at `:2374`
which **prints a receipt and continues with no verification and no exception**. The two APIs it
needs are real `UFUNCTION`s (`MaterialEditingLibrary.h:141` `GetMaterialExpressions`, `:145`
`GetNumMaterialExpressions`, `:150` `DeleteAllMaterialExpressions`, `:154`
`DeleteMaterialExpression`), so the happy path does bind — but the failure mode is silent, and
silent is what a receipt is for.

**Two further defects in the same function, both verified:**

- **`:2374-2376` lies when the count *is* available.** A material with `before == 0` also falls
  through to this `else` and logs *"no expression count available on this build"* about a build where
  it very much was. A log that cannot distinguish "nothing to clean" from "cannot see the graph" is
  not a receipt.
- **`DeleteUnusedExpressions` is never called.** It exists precisely for this —
  `MaterialEditingLibrary.h:156-158`, *"Delete all expressions not reachable from any material
  output"* — and `MaterialEditingLibrary.cpp:619-629` implements it via
  `UMaterialGraph::GetUnusedMaterialExpressions`. The script's per-node fallback at `:2347` walks
  `get_material_expressions` and deletes *everything*, which is correct, but it is only reached on
  the `before > 0` path.

**And the delivery mechanism is real:** `stage6_save` (`:2895-2904`) calls
`save_dirty_packages(True, True)` unconditionally. A material whose build raised errors is marked
failed at `:2686-2689` and excluded from stage 5, but **stage 6 saves it anyway.** A dirty graph
reaches disk.

**The cleanest statement of the bug:** the emptiness check is *best-effort and silent on failure*,
whereas the failure it is defending against is precisely the silent kind. It is also gated on a
count that F1 says was never exercised against these assets.

---

## 5. Ranked root cause

| # | Cause | Confidence | Decisive test |
|---|---|---|---|
| **1** | **The generator can leave a dirty graph, and did.** `:2335` skips verification whenever the count is unavailable; `stage6_save` persists the result regardless. Combined with F1, the shipped assets predate every fix in the file. | **VERIFIED** (code + timestamps) | Delete `M_Tower_Metal.uasset` in the editor, re-run the current script, and re-scan the name table. `T_T_Rust004_Color`, `Metallic` and the `DefaultTexture` import must all be **absent** and the size must land near 26 500 B. Any survivor = still dirty. |
| **2** | **`sample()` can leave an orphan sample bound to the engine default texture.** `:2080` creates the node, `:2089` returns without assigning, `:2090` ignores the write result; the CDO supplies `DefaultTexture` (`MaterialExpressions.cpp:4362,4368`). Present in 6/6 no-AO `build_pbr` materials and 0/7 AO ones. | **VERIFIED** as a code path; **UNVERIFIED** whether the six references are live or orphan. Per the orchestrator's own forward walk they are most likely **orphans**, and therefore harmless to the render. | After a clean rebuild, `byte-scan M_Tower_Metal.uasset` for `DefaultTexture` and for `Texture`+`MP_BaseColor` reachability. Or: call `DeleteUnusedExpressions` and re-count. |
| **3** | **The `if before:` gate** (`:2335`), the false receipt at `:2374`, and the unused `DeleteUnusedExpressions`. Same code as #1, but it is the reason #1 cannot be *proven* to have fired. | **VERIFIED** | Change `:2335` to `if before is not None:` and make the `else` at `:2374` raise. Then a dry run over the existing 18 materials: any that pass proves the gate was never the blocker. |
| **4** | **The `T_T_*` doubled labels** — leftovers from a pre-fix script revision, in all 16 PBR materials. | **VERIFIED** as leftovers; the specific prior revision is `UNVERIFIED`. | Compare the current name table against a rebuild — see test #1. |
| **5** | **"36 expressions" is a measurement error, or the file-size model is.** 36 exports would need ≈40.9 KB; the file is 26.5 KB and matches a 20-node model to 0.2 %. | **UNVERIFIED** which side is wrong | `GetNumMaterialExpressions(M_Tower_Metal)` plus `get_editor_property` on `EditorOnlyData.ExpressionCollection.Expressions`, in the same session. |
| **6** | **`LinearInterpolate` on `MP_*`.** Intent (`:2437-2466`). | **VERIFIED — not a cause.** | none; do not "fix" it. |

### The single test that settles it

> **Delete `M_Tower_Metal.uasset` in the editor, re-run the *current* `ingest_level_materials.py`
> unchanged, and byte-scan the result for `T_T_Rust004_Color`, for `Metallic`, and for
> `/Engine/EngineResources/DefaultTexture`.**

It is decisive because all three strings are individually un-producible by the current source for
this recipe, and all three are present in the shipped bytes. If the rebuild is clean, cause #1 is
confirmed and the whole EYES GATE blocker is generator history, not material content — no
per-material patch is needed, and the 17 actors on `M_Tower_Metal` are fine. If any of the three
survives, the graph is still dirty on a *current* run and `:2335` is the line to change.

**Fallback if a full rebuild is not authorised:** make the one-line change at `:2335`
(`if before:` → `if before is not None:`, with the `else` at `:2374` raising `GraphError` instead of
logging) and re-run against the *existing* assets. That is a code change, not a project-file change,
and it converts a silent pass into a hard failure on the next run.

---

## 6. Corrections owed to the record

- **"a sample bound to `/Engine/EngineResources/DefaultTexture` (the checkerboard asset)"** — the
  observation is right, the parenthetical is wrong. The asset is a 128×128 soft grey-green noise
  field (§1d), measured from the engine package. The previous lane's contrary decode is the correct
  one.
- **"a `.uasset` name table retains FName indices, so you can often recover which texture a given
  property points at"** — the name *table* is recoverable; the FName **index→property** mapping is
  not, because the 5.8 `FNameEntrySerialized` layout (`UnrealNames.cpp:4457-4509`: FString then two
  `uint16` hashes, `NameTypes.h:412-413`) does not chain cleanly to the next entry without the
  import/export offsets, and those live in the summary this file's header variant
  (`PackageFileSummary.cpp:110-289`, `-9` legacy with `LegacyUE3Version` written before
  `FileVersionUE4`) did not yield for me. **I could not recover FName indices, and therefore could
  not bind a property to a name.** Any lane claiming it did, on this file, without a validated
  export table, is guessing. Node `EditorX`/`EditorY` are also absent from the property stream in
  5.8 — 5.x moved them into `UMaterialEditorOnlyData`'s debug data — so node counting by position
  does not work either.
- **"the name table can show duplicate parameter names"** — it cannot. FNames are interned (§2a).
