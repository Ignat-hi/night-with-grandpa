# Levels and art

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`licensing-and-provenance.md`](licensing-and-provenance.md)

## 1. 📏 The mesh scale defect, and the rule written because of it

**This was the most expensive finding of its day, and it is recorded here as a rule, not as a
fix: the fix is already in the level, the cause is not in the mesh.**

One authoring convention drifted **in two directions at once**:

| | Meshes authored in | Correct actor scale | What the wrong scale gave |
|---|---|---|---|
| **Park** — `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`, `SM_Ground_Park_Geo` | **METRES** | **100** | at scale 1: wall **2.2 cm**, gazebo **5.06 cm**, carousel **5.40 cm** |
| **Factory** — `SM_FactoryColumn`, `SM_FactoryShelf` and the rest | **CENTIMETRES** | **1** | at scale 100: column **160 m**, shelf **36 m** inside a **9-metre** building |
| **Tower / house** — all 31 `.obj` | **CENTIMETRES** | **1** | — (already correct) |

Authored sizes are checkable from disk, and that is what turns the defect into arithmetic rather
than a guess: `Research/ground_checkerboard_root_cause.md:99` — *"`SM_ParkWall` ×17 … **8.1 m**
run, **2.2 m** tall"*; `Research/park_art_pass_2026-09-26.md:95-96` — *"`SM_Gazebo` | **5.06 m**"*,
*"`SM_Carousel` | **5.40 m**"*, both read from **mesh bounds**; `DAWN_LIGHTING.md:392` — the house
table already warns *"cm confirmed — do not reintroduce a scale 100 bug"*;
`BUILD_TOWER_HOME.md:30` — *"Bounds are **local-space, centimetres**"*, and `:57`/`:113` — the
tower's and house's actor transforms must be **identity, scale 1.0**.

**Why mesh-local bounds do not catch it, and that is the whole danger:** the defect is not in
the mesh. The mesh is exactly what its author intended. A bounds query returns the authored
size in the authored unit and looks correct in isolation; the error exists only **relative to
actor scale** and becomes visible only **relative to a known size in the same world**. A wall
2.2 units tall passes any mesh-level check.

> ### 📏 THE PROJECT RULE — UNITS AND ACTOR SCALE
>
> 1. **1 UE unit = 1 cm. Always.** `2.2 m` becomes `220`, not `2.2`.
> 2. **Park meshes are authored in METRES and must sit at actor scale 100** — `SM_Ground_Park_Geo`,
>    `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`. Do not "normalise" them to 1.
> 3. **Everything else — factory, tower, house, all `gap_props`, all imported Poly Haven and
>    ambientCG meshes — is authored in CENTIMETRES at scale 1.**
> 4. **A generator writes metres only if it multiplies by 100 in the same breath, and the
>    multiplier lives next to the emit call.** Reference contract: `_staging/geo/gen_factory.py:127-137`.
> 5. **Before accepting a mesh, place it beside something whose size you know** — the player
>    capsule 164 cm, the factory wall 9 m, the park 36 × 32 m — and look. **Bounds is not a
>    scale check.**
> 6. **Never fix scale by reading bounds and dividing by them.** That is exactly the error at
>    `ground_checkerboard_root_cause.md:9-12`: ground read as 120 was taken as 120 m, "fixed" to
>    1, and collapsed to 1.2 m. The bug was in the **units**, not the scale, and the "fix" made
>    the park worse for a long pass.

✅ **The fix was applied 27.09 and confirmed by screenshot** — `E:\GNight\_staging\shots\park_scale100.png`.
⚠ **The actor counts could not be confirmed:** 27 factory at scale 1 and 19 park at scale 100.
The current boot log contains **no `set_actor_transform` dispatch at all**, because every MCP
call went through `ProgrammaticToolset.execute_tool_script`, whose arguments are not logged
(`log:3196`, `:3214`, `:3255`, `:3289` … `:4214`). Close it by enumerating `get_actor_scale3d()`
over the actors in the editor — the command is `BUILD_REPORT.md` §0.13.2.

## 2. `Content/` inventory — 669 `.uasset` at HEAD (643 on 10-05)

**Recounted 2026-10-05: `Content/` holds 643 `.uasset`** (`Get-ChildItem -Recurse -Filter *.uasset`).
⛔ **Re-measured 2026-12-07 at HEAD: 669 `.uasset` + 4 `.umap` = 673 packages** — the 5.9
migration re-saved the whole content set, so the 643 total (and the per-folder counts below)
are a 10-05 snapshot. The provenance facts in the table still hold; the counts do not.
⛔ **The previous figure of 306 is RETRACTED — it was inherited, not measured.** The figures below
are the 27.09/30.09 breakdown and are kept only because the *provenance* facts in it (which
folders exist, which meshes were imported) still hold — the **total and every per-folder count are
both dead.**

Breakdown as measured on 10-05 (top-level / second-level):

| Folder | Count (10-05) |
|---|---:|
| `Art/` | **479** |
| `Art/Park` | 260 |
| `Art/LevelMats` | 73 |
| `Art/PH_Props` | 61 |
| `Art/Tower` | 29 |
| `Art/Home` | 19 |
| `Art/Factory` | 11 |
| `Art/PH_Industrial` | 10 |
| `Art/AC_{Concrete002,MetalPlates006,Asphalt002}` | 5 + 5 + 5 |
| `Art/Foliage` | 1 |
| `Audio/` | **78** — `SFX` 49 · `Music` 12 · `Reverb` 9 · `MetaSound` 4 · `Attenuation` 4 |
| `Audio_Lossy/` | **61** — `SFX` 49 + `Music` 12 (lossy mirror) |
| `GN_Character/` | **22** |
| `GrandpaNight/Cutscenes/` | **3** |
| **Total** | **643** |

⛔ **"72 `.uasset`" and "Zero audio assets" are both RETRACTED, twice over.** The 72 was true on
27.09. Audio was imported on 29.09: `Content\Audio\SFX\` 49 + `Content\Audio\Music\` 12 = **61
imported clips**, mirrored under `Content\Audio_Lossy\`, which brings the Audio line to **78** once
`Reverb`, `Attenuation` and the 4 MetaSounds are counted.

Folder breakdown **as of 27.09** (`BUILD_REPORT.md` §0.13.1), retained for provenance only — the
counts are superseded, the *existence* of the folders is not:

| Folder | Count (27.09) |
|---|---|
| `GN_Character/` | 21 |
| `Content/Art/Factory/` | 10 + `defaultMat` |
| `Art/PH_Props/` | 10 |
| `Art/PH_Industrial/` | 10 |
| `Art/Park/` | 5 |
| `Art/AC_MetalPlates006/` | 5 |
| `Art/AC_Concrete002/` | 5 |
| `Art/AC_Asphalt002/` | 5 |
| **Total** | **72** ⛔ superseded by **643** |

**`Content/Art/Factory/` EXISTS** and holds **10** factory meshes
(`SM_Factory{Wall,Shelf,Machine,Floor,Column}` in base and `_v2` form). **This closes the
top blocker from §0.11.5**, which had said the meshes existed only in
`Saved/Autosaves/Game/Art/Factory/`.

⚠ **Still open:** which form the map's actors point at (base or `_v2`), and whether any
missing-package references remain — `UNVERIFIED`, command in `BUILD_REPORT.md` §0.13.9 item 2.
A raw string scan of the `.umap` is only an upper bound: `INGEST.md:428-436` found 11 raw
`SM_Factory*` and 10 `_v2` occurrences.

## 3. Which levels exist — 4 of 4

⛔ **"2 of 4" is RETRACTED. All four `.umap` files exist.** Re-measured 2026-09-30 from disk
(full paths under `Content\GrandpaNight\Maps\`), replacing the self-reported 27.09 figures:

| File | Size (30.09) | Size (27.09, retired) | Status |
|---|---:|---:|---|
| `L_ParkNight.umap` | **216 250 B** | 103 678 B ⛔ | working map, target of `GameDefaultMap` |
| `L_FactoryNight.umap` | **263 119 B** | 75 180 B ⛔ | working map |
| `L_TowerNight.umap` | **156 333 B** | did not exist ⛔ | **bakes** (`_staging/pie_L_TowerNight.log:3218`; coverage `UNVERIFIED`) |
| `L_HomeDawn.umap` | **145 245 B** | did not exist ⛔ | **bakes** (418/441 on-mesh, `homecol_final4.json:10`; 5.8-era) |

> ⚠ **The 27.09 sizes were marked `UNVERIFIED` — "self-reported, no filesystem-metadata tool" —
> and they were also simply wrong**, by 2× on the park. A figure you could not measure is not a
> figure you may quote. The 30.09 column above is real.

**What "exists" does not mean.** `L_TowerNight` and `L_HomeDawn` were written from the
`_staging/geo/out/` OBJ set — **13** `.obj` for the tower + **18** for the house = **31 files** —
and both still **lack an enclosing shell** (see §6). ⛔ **"Neither bakes a navmesh" is
RETRACTED at HEAD:** the tower's bake line is `_staging/pie_L_TowerNight.log:3218` (⚠ `:2907`
is the park's, logged for world `L_ParkNight`), and Home measures 418/441 on-mesh with a 441/441
park control (`known-false-claims.md` §40). Coverage fraction and island count remain
`UNVERIFIED` for both. Close future sizes with
`Get-Item E:\GNight\Content\GrandpaNight\Maps\*.umap | Select Name,Length,LastWriteTime`.

**Geometry is measured, not self-reported** (`_staging/build/GEOMETRY_GAPS.md:33-51`): tower
**12 186 → 13 110** triangles after regeneration, house **1 672 → 4 752** quads. The import
contract holds across all 31 files: exactly **1 `usemtl` per file**, **3 real `vt` per face**
(4 for the house), **0** degenerate triangles, **0** duplicate vertices (`:24-30`).
⚠ An earlier pass wrote "12 tower files, not 13" — that was wrong; 13 is correct, and the
thirteenth is `SM_WindowGlowPlane`, which has no `SM_Tower*` prefix, so the glob never saw it.
⚠ `BUILD_TOWER_HOME.md` §2 **contradicts itself** (the table reconciles to 36 558 verts /
12 186 tris; the summary line says 15 668 / 8 656 — and 8 656 is the house). For the tower
total, take `GEOMETRY_GAPS.md:51`.

### 3.1 "Greybox or not" is `UNVERIFIED` in both directions

> **Do not cite either verdict as fact.** The supporting evidence has decayed:
>
> - `Research/.actors_raw.txt` is dated **15.09** — twelve days older than the last map save.
>   `Research/RESEARCH_INDEX.md:120` independently marks it "Wrong".
> - `_staging/shots/park_native.png` (26.09, via MCP `CaptureViewport`) is **20 hours older**
>   than every subsequent change: 5 park meshes, 20 Poly Haven props, 3 ambientCG material sets,
>   the ground material applied, and the scale fix. It remains true **for 26.09** and says
>   nothing about the current state. It exists on disk (verified 27.09) but **has not been
>   opened**, so the checkerboard floor and the engine placeholder list in it are neither
>   confirmed nor refuted.
>
> **The old claim is retracted, not quietly replaced.** "The whole level is a greybox, proven by
> screenshot" was stated as fact; "the levels are built, not greybox" was stated as fact later.
> Both were unearned at the time they were made. See
> [`known-false-claims.md`](known-false-claims.md).
>
> ✅ **The factory half of this question IS now settled (30.09), and the answer is "not a
> greybox":** **0** references to `/Engine/BasicShapes`, **15** real meshes and **82** `SM_`
> tokens in `L_FactoryNight`. The unresolved half is the **park** — keep citing nothing there.
> Note the factory still has **no `M_Factory_*` material family and its floor is untextured**,
> which is a *material* gap, not a greybox claim.
>
> **Close it in two cheap steps:** (1) open `_staging/shots/park_scale100.png` and
> `park_D_sky.png` with your eyes; (2) take a fresh actor roster with `list_actors` via MCP
> `:8000` **after** a fresh save of `L_ParkNight`.
>
> **The art pass is needed regardless of this verdict.**

**What is definitely not done and will not happen by itself:** ⛔ **"the park has no tree at
all" is REFUTED (measured 2026-10-01):** the census records **153 vegetation actors, 67 trees**
over 8 mesh names (+3 for `SM_ParkTree_Broad2` = 70) and **no birch** —
`_staging/park_census.json`, `anything_named_birch: []`. Tree assets exist on disk, e.g.
`Content/Art/Park/SM_ParkTree_Decid.uasset` **32 557 163 B**. Placement and art quality remain
open; existence does not. The factory has **no closed floor gap**:
walls sit at `x/y = ±6000` while the ground plane covers only `±3000`, a **~30 m uncovered
perimeter** (`BUILD_REPORT.md` §0.8).

> ⚠ **⚠ A "defect" that is not a defect, recorded because acting on it would create one.**
> A level-hygiene agent reported a "roughly 30 m missing perimeter band" in `L_FactoryNight`.
> **That report was false.** Measured: floor = `StaticMeshActor_10`, mesh
> `/Engine/BasicShapes/Plane`, actor scale `(120, 120, 1)`; `get_bounds` on `Plane` returns
> `min(-50,-50,0) / max(50,50,0)` — the base mesh is **100 × 100 cm, i.e. ±50**, not ±100;
> 100 cm × 120 = **12 000 cm, so the floor spans ±6 000** — exactly meeting the four walls
> (`StaticMeshActor_11..14`, Cubes at ±6 000). The error was reading the wall positions
> correctly but forgetting the actor scale. **Lesson: an inherited claim about geometry is a
> hypothesis, not a fact — read the bounds before editing the level.**
> (`Research/CLAIMS_LEDGER.md:1891-1906`. Note this is a *different* §0.8 item from the
> `BUILD_REPORT.md` §0.8 gap cited above — the two entries were never reconciled, and that
> contradiction is reported, not resolved.)

## 4. Sky and interior brightness — do not measure in one frame

`r.DefaultFeature.AutoExposure` is **ON** by default. Both levels' `PostProcessVolume_0` is
`bUnbound: true` but overrides nothing tonal — every `bOverride_*` in its `Settings` is `false`.
The eye therefore adapts at runtime, and `CaptureViewport` renders **one instantaneous frame**
before it converges.

**Consequence: a dark scene captures as pure black and a dim scene as if floodlit. The reading
reflects the eye's history, not the scene.**

Measured proof (L_ParkNight, identical camera pose, eye level):

| State | Directional | Skylight | Points | Captures | PNG size | Verdict it suggests |
|---|---|---|---|---|---|---|
| Unadapted (authored 7 lux) | 7 | 2.2 | 700 | 1 | 934 004 B | "black void" |
| Authored, settled | 7 | 2.2 | 700 | 3 after 12 s | 2 336 564 B | readable night |
| Boosted, settled | 15 | 3.0 | 900 | 3 after 12 s | 2 393 672 B | near-identical |
| Boosted, unadapted | 45 | 8.0 | 2200 | 1 | 2 359 016 B | "blown out" |

Authored at 7 lux settled and boosted at 15 lux settled are **visually indistinguishable** —
**the park lighting was never broken.** A 6.4× intensity change was needed to make the
unadapted frame look blown out, which is the eye sitting at the old adaptation point.

### ⛔ What this invalidates — do not cite these as evidence of a defect

- "Park sky is **86.7-89.0% pure black** looking up"
- "Park centre luminance 0.17-0.19, ~40% pure-black pixels"
- "Factory interior **~95% black** at eye level"
- A 45/15 lux boost applied while chasing those numbers, and later reverted.

**All four are measurement artifacts.** The rule, the full table and the A/B are in
[`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](../../Research/CAPTURE_EXPOSURE_ARTIFACT.md).
Any brightness or "is it too dark" judgement requires: hold the camera still → let the editor
tick (sleep ≥10 s, or take 3+ successive captures) → **use the last capture** → only then read.
Cheap programmatic settle check: capture the same pose three times and compare byte sizes; if
they differ materially, exposure is still moving.

**Follow-up not done:** for a night-survival horror game, auto-exposure is arguably the wrong
default anyway — the player's view brightening as they walk into a dark corner is both a
genre and a gameplay defect. `r.DefaultFeature.AutoExposure=False` in `DefaultEngine.ini`
(applied at startup, so it needs a restart window) would make every future capture
deterministic. Queued for the next build/restart window.

## 5. Art pipeline and asset ingest

### 5.1 What was imported

| Family | Files | Bytes | Where |
|---|---:|---:|---|
| ambientCG materials, 15 × 1K-JPG | 15 | 115 554 935 | `_staging\downloads\ambientcg\materials\` |
| ambientCG HDRI, 2 × 1K | 2 | 7 122 450 | `…\ambientcg\hdri\` |
| Poly Haven models, glTF | 171 | 86 141 142 | `…\polyhaven\models\<id>\` |
| Poly Haven HDRIs, 8 × 1K `.hdr` | 8 | 13 161 082 | `…\polyhaven\hdri\` |
| **Total** | **196 / 196 PASS** | **221 979 609** | delta 0 |

⚠ **"1K" is a lie for Poly Haven geometry** — it ships in `4k` or `8k` folders: measured
**23 models at `8k`, 7 at `4k`, 0 at `1k`**. Budget accordingly. And **8 model IDs now exist
twice** — FBX 2K in `_staging\ph\` and glTF 1K in `…\downloads\polyhaven\models\`; one per
prop, delete the second.

### 5.2 ⛔ Do not download the 2K set

`Asphalt033` + `PaintedPlaster017` + `Bricks075A`, 2K-JPG, **67 803 728 B**. Not because of
space (0.15% of 43.83 GB free) — because **the evidence says resolution is not the bottleneck.**
1K already reads cleanly; the real defects are magenta grading, an **unmaterialised wall**
(renders flat magenta), UV tiling, and AF-mip smearing. All four are free settings, zero bytes.
`birch_and_final_manifest_2026-09-27.md` §5.3. ⚠ 2K sizes were not re-verified (the CDN gave no
`content-length` on HEAD).

### 5.3 The asymmetric scheme that works

Real **scanned surfaces** for anything a camera suits (cobblestone, asphalt, rusted metal, wet
ground) → **ambientCG CC0**. CC0 **prop meshes** → **Poly Haven**. Soviet silhouettes → **author
them**. ambientCG serves
`https://ambientcg.com/get?file=<ID>_1K-JPG.zip` anonymously; sizes and md5 come from
`api/v3/assets`. First batch ≈ 274 MB on disk, ≈ 133 MB VRAM at 1K. Full byte-exact plan:
`Research/scan_props_shortlist_2026-09-27.md` §5.

**Coverage of 46 prop classes: 22 COVERED · 15 PARTIAL · 9 NONE.** The nine gaps are all
authored work: puddle · bus stop · Soviet kiosk · **birch/poplar foliage** · park sign ·
pallet · cable spool · **cast-iron radiator** · ceiling socket. The shape of the gap reads
honestly: **everything Soviet-domestic and everything living was skipped; industry is fully covered.**

Three caveats that matter more than the table:
- **ambientCG is not a prop source.** Its whole 3D catalogue is **34 items**, all fruit, bread
  and a stick (`3DApple001…3DKiwi001`, `3DBread001…3DBread013`, `3DStick001`).
- **Real photogrammetry is the minority there.** Of 2011 materials, **355** are
  `surface-photogrammetry` and **1360 (68%)** are `surface-fully-procedural`. **All 10** `Rust00x`
  are procedural — i.e. **the most important material for a rusty factory does not exist as a
  scan.** `CorrugatedSteel009` is the only scanned corrugated metal in the catalogue.
- **Nothing has been downloaded and opened.** Coverage is **verified by catalogue, not by eye.**
  The first purchase must go through a screenshot gate in PIE.

### 5.4 Trees — closed on existence, blocked on retrieval

> ⛔ **SUPERSEDED 2026-10-01 — there is no birch in the game, and the park does not depend on
> one.** The census records **153 vegetation actors, 67 trees, `anything_named_birch: []`**
> (`_staging/park_census.json`), and the tree assets are Poly Haven + ambientCG. **No asset, no
> actor, no missing dependency** — so the Sketchfab `HTTP 401` below never gated anything and
> the login decision is moot. The search history is kept because the licences it refused are
> still refused.

> **Do not search Zenodo or Objaverse for birch again.** `betula` = 0, `береза` = 0 **with a
> working Cyrillic control** (`дерево` = 5), and **0 birch in 30 000 sampled** Objaverse entries.
> Previous rounds searched the wrong term in the wrong corpus: Objaverse is a **frozen 2021
> snapshot of Sketchfab CC content**, and the good scanned birches were published later.

On Sketchfab there are five CC BY birches, and **anonymous download returns `HTTP 401`** — it
needs a token, i.e. an account. **One free account would unblock this, and that is LO's
decision, not an agent's.**

> **The trap that nearly made this an error:** the best match in existence is
> `e8f076ff115349e5a5bfcecb7d921efd` — *"Swedish Birch Trunk — Scan / PBR / 8k"*, `Betula pendula
> 'Dalecarlica'`, Gothenburg, 8K PBR, 17 153 verts — and its **description confirms the
> species**. But it has **`isDownloadable = False`** and an **empty `license` object** — **no
> Creative Commons grant at all.** View only. Recommending it would have put an unlicensed asset
> at the centre of the hole. **Do not use it.** (Note the field names: `isDownloadable` /
> `isProtected` / `price` / `source` / `pbrType` — **not** `downloadable` / `isFree`; a first
> probe with the wrong names returned nothing.)

Of the six Zenodo "trunks" earlier rounds called candidates: **`10377361` is a pear**
(*"200 jear old trunk of a pear tree in Germany"*, 76 MB), **`10355649` a rabbit sculpture**
(and the author demands credit for a second party — the sculptor), `10235510` bark cut away,
`10230713` a 1.41 m stump, `10329532` a whole 21.9 m tree with crown. **None is a birch.**

The authored fallback `SM_GapBirchClump` (cream-white bark, near-black lenticels) exists and is
correct but plain. Two other wood sources are dead: `10377361` is a **pear**, `10355649` a
**rabbit sculpture**.

### 5.5 The puddle is closed as WON'T-FIX, permanently

`puddle` in `3dbigdataspace` = 0; two freer queries return noise (a clay jug, a statue, a
barricade). But the structural reason is stronger than any search: **a puddle is not a surface,
it is a mirror reflection of the sky and surroundings on a concave patch of ground. It has no
geometry of its own to reconstruct.** A scan would catch one puddle, at one moment, with one
set of baked reflections — **wrong as soon as the sky or the flashlight moves, and a moving
flashlight is the entire mechanic of the game.** A still image of a dynamic optical effect
cannot be shipped. **This is material work, not an asset** — `MATERIAL_SPEC.md:827-829` reached
the same conclusion independently via procedural baking.

### 5.6 Importer gotchas already paid for

- **Degenerate tangents / MikkTSpace:** the authored OBJ had no `vt`, so the importer synthesised
  UV0 filled with constant `(0,0)` and Mikk degenerated on it. Fixed by emitting real
  per-face UVs. **A/B proven:** v1 meshes warned at `log:3406-3570` (26.09 19:54), v2 meshes
  built clean at `log:3899-3939` (27.09 02:59). Mechanism:
  `Research/fbx_tangent_mikktspace_options.md`.
- **Multiple directional lights:** the `ForwardShadingPriority` gate. ⚠ The new light values are
  `UNVERIFIED` (`BUILD_REPORT.md` §0.11.3).
- **The OBJ `s 1` smoothing-group warning is in doubt, not closed.** The message comes from
  `CheckSmoothingInfo`, whose only two callers are FBX-SDK paths
  (`FbxStaticMeshImport.cpp:1737`, `FbxSkeletalMeshImport.cpp:1801`), and
  `Generic_Mesh_NoSmoothingGroup` occurs in exactly one place in the engine,
  `FbxMainImport.cpp:3253`. **UE 5.9 has no `ObjFactory` at all** (0 files in
  `Engine\Source` mention it, with `InterchangeOBJTranslator` as the positive control; 5.8 was
  the same) — OBJ goes through
   `UInterchangeOBJTranslator`, which contains zero smoothing handling. 🚨 **And the log lines
   cited earlier are unverifiable** — they were attributed to
   `NightWithGrandpa-backup-2026.09.27-08.16.32.log`, which **is not in `Saved\Logs\`**, and a
   sweep of all 13 current logs for `сглаживания|NoSmoothingGroup|smoothing` returns **0**. So
   they are not "in the current log", they are simply **gone**; the `FBXImport:` prefix claim
   cannot be reproduced today.
  ⚠ **No OBJ import ran in that session, so this is doubt, not closure.** Write `s 1` anyway as
  insurance; the success criterion is **"5 meshes reimported and actors point at `_v3`"**, not
  "fewer warnings".

### 5.7 Two URL corrections

1. **ambientCG per-asset URL is `https://ambientcg.com/view?id=<ID>`**, not `/a/<ID>` — the
   latter only 301-redirects.
2. **`opendatacommons.org/licenses/odc-by/1-0/` returns 404**, as does `/odc-by/`. Only
   `https://opendatacommons.org/` is live. **Cite the licence id, not a dead deed-URL.** And do
   not confuse `odc-by` with CC BY: `allenai/objaverse` declares `odc-by`, which governs the
   **metadata index**, not the 3D objects; each object has its own CC licence.

## 6. House and tower — not "dodge this up", design this

- `Content/Art/Factory/` — 10 meshes exist. ⚠ Still `UNVERIFIED` which form the actors point at
  and whether a missing-package reference survives (§2).
- `L_TowerNight` — **`.umap` now exists (156 333 B)**, but it is a shell: the spec wants 82
  `StaticMeshActor` from 22 newly authored prop meshes; **13 structural OBJs exist on disk.**
  ⛔ It **does bake a navmesh** — `_staging/pie_L_TowerNight.log:3218` `RebuildAll building
  NavData … agent radius 44.0`; coverage and islands are `UNVERIFIED`.
  8 of the meshes the spec's actor table points at **do not exist on disk** — fix the actor
  table before building.
- `L_HomeDawn` — **`.umap` now exists (145 245 B)**, and it **bakes** too (418/441 on-mesh,
  `known-false-claims.md` §40). The
  spec wants eight zones H0…H7; the geometry is **one room 1560 × 800 cm** plus a yard and a
  well, with no partitions, kitchen, bathroom, bedroom, or stairwell at all.
  `BUILD_TOWER_HOME.md:186` calls it *"**BLOCKER for spec fidelity.**"*
- ⚠ **The tower's service-niche arithmetic is broken:** 190 cm of clearance to the deck below
  needs **an LO decision** (`BUILD_TOWER_HOME.md` §5 T5).
- `DAWN_LIGHTING.md:313` shows that **a genuinely missing `SkyAtmosphere` on the house was itself
  a bug that was found and fixed** — the same class of defect on the park is not excluded.

Specs: `Research/LEVEL_BUILD_MASTER.md` (broadest, read first),
`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` (zone detail; its Phase 1 is already done in source),
`Research/level_tower_spec_2026-09-27.md`, `_staging/build/BUILD_TOWER_HOME.md`.
