# Levels and art

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`licensing-and-provenance.md`](licensing-and-provenance.md)
>
> 🗓 **Truth pass 2026-12-09.** Every current-state number below was re-measured this session:
> the `.uasset` count and per-folder split from `Get-ChildItem`, the four `.umap` sizes from
> `Get-Item`, the tree census from `_staging/park_census.json`, the materials verdict from
> `_staging/roadmap/w17_materials_receipt.md`, and the carousel anchor from
> `_staging/roadmap/w18/w18_e9_carousel_tag.json`. `docs/ROADMAP.md` is the status of record;
> where this file and the ROADMAP disagree, the ROADMAP wins.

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

*The paragraph above is the 27.09 receipt, not a current measurement. What is current is the
rule: the retraction it cites was re-read this session at
`Research/ground_checkerboard_root_cause.md:9-12` — `get_actor_bounds` returns X/Y in
centimetres but Z in metres, the ground read "120" was taken as 120 m, and the "fix" to scale 1
shrank it to 1.2 m.*

## 2. `Content/` inventory — **684 `.uasset` measured 2026-12-09**

**Measured this session** (`Get-ChildItem E:\GNight\Content -Recurse -Filter *.uasset`):
**684 `.uasset` + 4 `.umap` = 688 packages.** Top-level / second-level counts:

| Folder | `.uasset` (2026-12-09) | Composition measured this session |
|---|---:|---|
| `Art/` | **482** | `Park` 260 · `LevelMats` 76 · `PH_Props` 61 · `Tower` 29 · `Home` 19 · `Factory` 11 · `PH_Industrial` 10 · `AC_{Asphalt002,Concrete002,MetalPlates006}` 5+5+5 · `Foliage` 1 |
| `Audio/` | **85** | `SFX` 52 · `Music` 12 · `Reverb` 9 · `MetaSound` 8 · `Attenuation` 4 |
| `Audio_Lossy/` | **64** | `SFX` 52 + `Music` 12 (lossy mirror) |
| `GN_Character/` | **29** | |
| `GN_Debug/` | **6** | |
| `GrandpaNight/` | **7** | `Cutscenes` 3 · `PhysicalMaterials` 4 |
| `TempW35{k,m,n,p,q}/` | **11** | 2+1+1+1+6 temporary packages, counted |
| **Total** | **684** | |

**Reconciled against the previous readings.** The 2026-12-08 w17-licences reading was
**672** — `Art` 482 · `Audio` 78 · `Audio_Lossy` 61 · `GN_Character` 27 · `GrandpaNight` 7 ·
`GN_Debug` 6 · `TempW35*` 11. The **+12 measured delta** is fully accounted for:

- **`Audio` 78 → 85**: `SFX` 49 → **52** (`Carousel_SpinUp`, `Carousel_Running`,
  `Carousel_Stop`, mtime 2026-12-09 16:00) and `MetaSound` 4 → **8**
  (`MS_GN_Stinger_{Approach,Whisper,Jumpscare,Death}`, 14:55).
- **`Audio_Lossy` 61 → 64**: the three carousel SFX mirrors.
- **`GN_Character` 27 → 29**: `GN_TurnHeadBack` (2026-12-09 13:31) and
  `GN_Grandpa_v43_PhysicsAsset` (14:48) — the w18 E3/E4 deliverables.
- **`Art` unchanged at 482.**

⛔ **The figure of 306 is RETRACTED — it was inherited, not measured.** So are the older
**643 (10-05)** and **669 (12-07)** totals: the 5.9 migration and the w17/w18 waves moved the
content set, and only the count measured today certifies today. The two historical breakdowns
that used to fill this section are kept below for provenance, with their counts explicitly dead.

| Folder | Count (10-05, dead) |
|---|---:|
| `Art/` | 479 |
| `Audio/` | 78 |
| `Audio_Lossy/` | 61 |
| `GN_Character/` | 22 |
| `GrandpaNight/Cutscenes/` | 3 |
| **Total** | **643** |

| Folder | Count (27.09, dead) |
|---|---:|
| `GN_Character/` | 21 |
| `Content/Art/Factory/` | 10 + `defaultMat` |
| `Art/PH_Props/` | 10 |
| `Art/PH_Industrial/` | 10 |
| `Art/Park/` | 5 |
| `Art/AC_MetalPlates006/` | 5 |
| `Art/AC_Concrete002/` | 5 |
| `Art/AC_Asphalt002/` | 5 |
| **Total** | **72** ⛔ |

⛔ **"72 `.uasset`" and "Zero audio assets" are both RETRACTED, twice over.** The 72 was true on
27.09. Audio was imported on 29.09: `Content\Audio\SFX\` (49 then) + `Content\Audio\Music\` (12)
= **61 imported clips**, mirrored under `Content\Audio_Lossy\`. The current counts are 52 + 12
after the later import waves (§ above), not 61.

**`Content/Art/Factory/` EXISTS** and holds **11** assets — **10** factory meshes
(`SM_Factory{Wall,Shelf,Machine,Floor,Column}` in base and `_v2` form) plus `defaultMat`. **This
closes the top blocker from §0.11.5**, which had said the meshes existed only in
`Saved/Autosaves/Game/Art/Factory/`.

✅ **The base-vs-`_v2` slot question is now measured, not open.** The 2026-12-08 read-only slot
dump read `mesh_assets=48 pipeline=47/47 actor_slots=762 mismatch=0 unreadable=0 problems=0`,
with one extra mesh outside the pipeline identified as `SM_Tower_ShaftShell_V2`
(`_staging/roadmap/w17_materials_receipt.md` §5, `:4525`). The 2026-09-29 raw-string count
(11 `SM_Factory*` + 10 `_v2` occurrences, `INGEST.md:428-436`) remains only an upper bound and
is no longer the live question.

## 3. Which levels exist — 4 of 4

**Measured 2026-12-09 from disk** (`Get-ChildItem E:\GNight\Content -Recurse -Filter *.umap -File`
— all four live at `Content\GrandpaNight\Maps\`), replacing every earlier size:

| File | On disk 2026-12-09 | mtime (+05:00) | 12-07 ROADMAP | 30.09 | 27.09 retired |
|---|---:|---|---:|---:|---:|
| `L_ParkNight.umap` | **597 245 B** | **2026-12-09 16:32:11** | 674 835 B | 216 250 B | 103 678 B ⛔ |
| `L_FactoryNight.umap` | **449 064 B** | 2026-12-06 19:58:14 | 449 064 B | 263 119 B | 75 180 B ⛔ |
| `L_TowerNight.umap` | **246 340 B** | 2026-12-06 19:58:16 | 246 340 B | 156 333 B | did not exist ⛔ |
| `L_HomeDawn.umap` | **201 263 B** | 2026-12-06 19:58:15 | 201 263 B | 145 245 B | did not exist ⛔ |

All four are committed at HEAD; `git status --short -- Content/GrandpaNight/Maps/` is empty.
The park's last change is **`6950778`** (2026-12-09 16:39:37 +0500), whose own stat reads
`Content/GrandpaNight/Maps/L_ParkNight.umap | Bin 674835 -> 597245 bytes` — the w18 E9
carousel-anchor save re-serialised the map. **The byte delta is measured; no content change is
claimed from it.** `git cat-file -s HEAD:` returns exactly the four on-disk sizes above.

> ⚠ **The 27.09 sizes were marked `UNVERIFIED` — "self-reported, no filesystem-metadata tool" —
> and they were also simply wrong**, by 2× on the park. A figure you could not measure is not a
> figure you may quote.

**What "exists" does not mean.** `L_TowerNight` and `L_HomeDawn` were written from the
`_staging/geo/out/` OBJ set — **13** `.obj` for the tower + **18** for the house = **31 files** —
and both still **lack an enclosing shell** (see §6). Navmesh state, corrected:

- **`L_TowerNight`** — a Recast bake line exists (`_staging/pie_L_TowerNight.log:3218`
  `RebuildAll building NavData … agent radius 44.0`), and **two real surveys disagree because
  they sample different z bands. Record it as a conflict, not a closure:**
  - 2026-12-09 w18 E7: `nav grid tested=441 on_mesh=0 box={… 'z': 1050.0}` with an explicit
    `query_extent=300` (`_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843`,
    `:2889` `tower_grid=0/441`), measured twice.
  - 2026-12-07/08 w10a survey: `bounds on_mesh=441/441 islands(one_step)=1->441
    z=[-20.0..-20.0]` (`_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:4199`), with
    `adjacency=840 agent=[44.0, 196.0]` in the summary (`:4236`). Note the band is a **single
    plane at the level-bounds bottom**, not the tower body.
  **Both measurements stand.** The honest statement is z-dependent and unresolved: full
  on-mesh at z=-20, empty at z=1050. **Do not write "the tower bakes a usable navmesh" and do
  not write "coverage is zero" without the band** — a w19 nav probe has to reconcile the two.
- **`L_HomeDawn`** — **418/441 on-mesh over `z=[0.0..260.0]`, islands(one_step)=1->418,
  adjacency=792**, re-measured on 5.9 by the w10a survey
  (`_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:4231`, summary `:4237`). The
  original 418/441 at z=0.0 is `_staging/homecol_final4.json:10` (5.8-era); the two agree on the
  count and differ only in band. ⚠ Island count remains `UNVERIFIED` in the older register
  (`known-false-claims.md` §40) because the pathfinder it used was broken; the one-step survey
  above is stronger but still not a full path test. The stairwell/corridor reality is settled
  separately in §6.
- **`L_ParkNight` control** — `on_mesh=441/441`, `islands(one_step)=1->441`,
  `adjacency=840/840`, `z=[20.0..290.0]`, same w10a survey
  (`_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:3696`, summary `:4235`). This is
  the positive control that licenses the other two surveys' instruments.

**Geometry is measured, not self-reported** (`_staging/build/GEOMETRY_GAPS.md:33-51`, 30.09
measurement): tower **12 186 → 13 110** triangles after regeneration, house **1 672 → 4 752**
quads. The import contract holds across all 31 files: exactly **1 `usemtl` per file**, **3 real
`vt` per face** (4 for the house), **0** degenerate triangles, **0** duplicate vertices
(`:24-30`). ⚠ An earlier pass wrote "12 tower files, not 13" — that was wrong; 13 is correct,
and the thirteenth is `SM_WindowGlowPlane`, which has no `SM_Tower*` prefix, so the glob never
saw it. ⚠ `BUILD_TOWER_HOME.md` §2 **contradicts itself** (the table reconciles to 36 558 verts /
12 186 tris; the summary line says 15 668 / 8 656 — and 8 656 is the house). For the tower
total, take `GEOMETRY_GAPS.md:51`.

### 3.1 "Greybox or not" is `UNVERIFIED` in both directions

> **Do not cite either verdict as fact.** `docs/ROADMAP.md` §6.4 still carries the **park art
> verdict (both directions)** as `UNVERIFIED` on 2026-12-09. The supporting evidence has decayed:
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
all" is REFUTED.** The 2026-10-01 census records **314 actors, 153 vegetation actors and 70 tree
actors over 9 mesh names** — the evidence file counts **67 "tree actors alone"** over the eight
non-`Broad2` names, with the 3 `SM_ParkTree_Broad2` as the ninth — and **zero birch**:
`_staging/park_census.json` (`vegetation_count: 153`, `anything_named_birch: []`) and
`Research/evidence/park_census_2026-10-01.md:36-51`.

Measured tree breakdown: `SM_ParkTree_Decid` **15** · `SM_ParkTree_Broad` **14** ·
`SM_ParkFir` **14** · `SM_ParkSpruce_Trunk`/`_Canopy` **7+7** · `PH_dead_tree_trunk` **4** ·
`SM_ParkTree_Broad2` **3** · `SM_ParkPine_Trunk`/`_Canopy` **3+3** = **70 actors** (67 without
`Broad2`). Tree assets exist on disk; `Content/Art/Park/SM_ParkTree_Decid.uasset` measures
**32 557 163 B** (re-measured 2026-12-09). Placement and art quality remain open; existence
does not. The factory has **no closed floor gap**: walls sit at `x/y = ±6000` while the ground
plane covers only `±3000`, a **~30 m uncovered perimeter** (`BUILD_REPORT.md` §0.8).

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

### 3.2 Carousel audio anchor — level data, measured 2026-12-09

**One actor in `L_ParkNight` carries the `GNAudioCarousel` tag: `StaticMeshActor_9`, the only
`SM_Carousel` among 314 actors.** The w18 E9 receipt
`_staging/roadmap/w18/w18_e9_carousel_tag.json` records `actor_count=314`, `carousel_count=1`,
`tag_present_after=true`, `tag_holders=["StaticMeshActor_9"]`; the fresh-process re-read at
16:33:21 +05:00 returned `save_returned="not needed (tag already present)"`, so the earlier save
persisted. The park map's 16:32:11 mtime and the `6950778` size delta are that save.

⚠ **Two scope limits, both intentional:** the tag was written to **`L_ParkNight` only** — whether
`L_FactoryNight` / `L_TowerNight` / `L_HomeDawn` carry a carousel prop or the tag is
`UNVERIFIED` (`docs/ROADMAP.md` §6.4) — and **no PIE night has yet played `Carousel_Running`
with the anchor resolved**; the level-data refusal is closed, the runtime cue is the next PIE
run's receipt (`docs/ROADMAP.md` P1-12).

## 4. Sky and interior brightness — do not measure in one frame

`r.DefaultFeature.AutoExposure` is **ON**. Measured again 2026-12-09:
`Config/DefaultEngine.ini:276` `r.DefaultFeature.AutoExposure=True` (with
`Method=0`, `Bias=1.000000`, `ExtendDefaultLuminanceRange=False` at `:277-279`), so the
follow-up queued at the end of this section is **still not applied**. Both levels'
`PostProcessVolume_0` is `bUnbound: true` but overrides nothing tonal — every `bOverride_*` in
its `Settings` is `false`. The eye therefore adapts at runtime, and `CaptureViewport` renders
**one instantaneous frame** before it converges.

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
deterministic. **Still queued** — the config measured today still reads `True` at `:276`.

## 5. Art pipeline and asset ingest

### 5.1 What was imported (27.09 provenance snapshot — not re-measured 2026-12-09)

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
them**. ambientCG serves `https://ambientcg.com/get?file=<ID>_1K-JPG.zip` anonymously; sizes and
md5 come from `api/v3/assets`. First batch ≈ 274 MB on disk, ≈ 133 MB VRAM at 1K. Full byte-exact
plan: `Research/scan_props_shortlist_2026-09-27.md` §5.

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

### 5.4 Trees — closed on existence, and the retrieval story is moot

> ⛔ **SUPERSEDED 2026-10-01, re-verified 2026-12-09 — there is no birch in the game, and the
> park does not depend on one.** The census records **153 vegetation actors and 70 tree actors
> over 9 mesh names, zero birch** (`_staging/park_census.json`,
> `anything_named_birch: []`; `Research/evidence/park_census_2026-10-01.md:36-51`), and the
> tree assets are Poly Haven + ambientCG. **No asset, no actor, no missing dependency** — so
> the Sketchfab `HTTP 401` below never gated anything and the login decision is moot. The
> search history is kept because the licences it refused are still refused.

> **Do not search Zenodo or Objaverse for birch again.** `betula` = 0, `береза` = 0 **with a
> working Cyrillic control** (`дерево` = 5), and **0 birch in 30 000 sampled** Objaverse entries.
> Previous rounds searched the wrong term in the wrong corpus: Objaverse is a **frozen 2021
> snapshot of Sketchfab CC content**, and the good scanned birches were published later.

On Sketchfab there are five CC BY birches, and **anonymous download returns `HTTP 401`** — it
needs a token, i.e. an account. **One free account would unblock this, and that is LO's
decision, not an agent's.** *(Moot for this project: there is no birch to retrieve.)*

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
- **ambientCG zip members are named `<Set>_1K-JPG_<Map>.jpg` — the separator before the
  resolution block is an UNDERSCORE, not a hyphen.** Matching `-1K-JPG_` finds nothing in any
  archive; the ingest now matches `_1k-jpg_<map>.` explicitly
  (`_staging/build/ingest_level_materials.py:2141-2146`). Re-read this session.
- **`TextureSampleParameter2D`'s coordinate input is `UVs` on this build, not the 4.x/5.0
  `Coordinates`.** Measured, not assumed: `connect(out='', in='Coordinates')` returns `False`
  and `in='UVs'` returns `True` (`ingest_level_materials.py:1928-1932`). The script reads the
  node's pin list once and tries `Coordinates`, `UVs`, `coords`, `Tex`, keeping `UVs` as the
  measured default (`:1858`, `:1932`, `:2257`). A bare `False` from
  `connect_material_expressions` names no pin — probe the names, print them, then use them.
- **`AssetTools.create_asset` wants a factory INSTANCE, not the class.** Passing
  `unreal.MaterialFactoryNew` raises `Cannot nativize 'MaterialFactoryNew' as 'Factory'
  (ObjectProperty)`; passing `unreal.MaterialFactoryNew()` works
  (`ingest_level_materials.py:2538-2539`). Re-read this session.

### 5.7 Level materials — the real ingest ran PASS, with two open look decisions

**Measured 2026-12-08 (w17 materials lane; receipt
`_staging/roadmap/w17_materials_receipt.md` §4-§7).** The 13 previously untabled
`SM_Tower_*` service props were added to the ASSIGN tables, taking the pipeline to
**47 meshes / 69 actor-slots** with the denominators derived, not hard-coded. Then:

| Gate | Result |
|---|---|
| Dry preflight | `47 SM_*.obj on disk, 47 in the tables above`; `actor-slots covered: 69 of 69`; `VERDICT: PASS mode=DRY exit=0 failures=0` (`dry_preflight_20261208-091213Z.log:168`/`:715`) |
| Real ingest | `stage 5: 47/47 meshes repointed, 0 left unfilled`; `slots on a /Engine/ material : 0 (none)`; `VERDICT: PASS mode=REAL exit=0 failures=0 unfilled=0 engine_slots=0` (`ingest_real_20261208-091211Z.log.copy:6483`/`:6597`/`:7232`) |
| Fresh-process slot dump | `SLOT_DUMP VERDICT: PASS levels=4/4 mesh_assets=48 pipeline=47/47 actor_slots=762 mismatch=0 unreadable=0 problems=0` (`slot_dump_20261208-091211Z.log.copy:4525`) |
| Physmat half (w18 E6, 2026-12-09) | `PHYSMAT_TOTAL targets=4/4 ok=4 fail=0 unreadable=0`; full dump `physmat=4/4 problems=0` — every floor slot 0 resolving `PM_GN_WetConcrete` (`ordinal=1`), Home curtain `OK` on mesh and actor (`docs/ROADMAP.md` P1-7, w18 E6) |

⚠ **`CONFORMANCE: NOT-YET`, and both residuals are look decisions reserved to the owner:**

- **`affected_mismatch=3`** — three **actor-level** overrides that predate the run and are the
  shipped look, not mesh-slot defects: `StaticMeshActor_37` (Tower_Plinth, override
  `M_Tower_Metal` vs table `M_Tower_Concrete`) and `StaticMeshActor_55/56`
  (Tower_Drum_Z2/Z3, override `M_Tower_Concrete` vs table `M_Tower_Metal`). The run itself
  reduced this from 9 to 3.
- **`affected_engine=6`** — six Tower kit-prop slots on Poly Haven meshes **not in the ingest
  inventory**, still reading `WorldGridMaterial` before and after:
  `SM_FacAAA_old_military_compressor` (glass), `SM_FacAAA_modular_electric_cables` ×2 (boxes),
  `SM_FacAAA_modular_fire_escape`, `SM_FacAAA_industrial_pipe_lamp` (glass),
  `SM_FacAAA_hanging_industrial_lamp` (glass).

Consequently `run_real.ps1` exits 1 with `ingest=PASS dump=PASS conformance=NOT-YET` while both
measured gates are green. **The V5.5 eyes gate was not run** — no pre/post captures of Tower.
(`w17_materials_receipt.md` §5, §7.)

### 5.8 AAA art detail — 1 of 27, and two gates are structurally unreachable

Measured status carried by `docs/ROADMAP.md` P1-5 (2026-12-09): **1 of 27 checklist items;
0 of 4 acceptance gates have ever run.** Two of the four are **not merely undone but impossible
in the current assets**:

- **`GN_Face` has no Normal input** and is `MSM_DefaultLit`, so the pore and subsurface gates
  cannot run.
- **`GN_Cloth` is `BLEND_Opaque`**, so the masked tatter pass is impossible by blend mode.

Either change the materials or rewrite those two gates. **Do not read the checklist as a
progress bar** — one item landed and not one of the four gates has run.

## 6. House and tower — not "dodge this up", design this

- `Content/Art/Factory/` — **11** assets exist (10 meshes + `defaultMat`; §2). ✅ Their live
  slots are verified: the 2026-12-08 slot dump reads `pipeline=47/47 mismatch=0`
  (`docs/ROADMAP.md` P1-7).
- `L_TowerNight` — **`.umap` 246 340 B (2026-12-09)**, but it is still a shell against the
  spec's 82-actor plan. ⛔ **"8 of the spec's meshes do not exist" is stale as written:** 13
  `SM_Tower_*` service props now exist on disk and were tabled on 2026-12-08
  (`w17_materials_receipt.md` §1: AntennaMast, CableDrum, CableTray, ConduitRun, Gauge,
  Insulator, Plinth, ServicesBracket, SignPlate, ValveWheel, VentCap, VentLouvre, Winch). A
  fresh spec-vs-disk reconciliation is still owed — `docs/ROADMAP.md` P1-8, "Art pass with
  fresh census after save".
  ⛔ **Navmesh: the bake line exists, and the coverage surveys disagree by z band — unresolved,
  not closed.** `_staging/pie_L_TowerNight.log:3218` shows `RebuildAll building NavData …
  agent radius 44.0`. Two real measurements then split: w10a read `on_mesh=441/441` at
  `z=[-20.0..-20.0]` with `adjacency=840` (`_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:4199`,
  `:4236`), while w18 E7 read `tested=441 on_mesh=0` at z=1050 with explicit
  `query_extent=300` (`_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843`,
  `:2889`), twice. **Record the z-dependence as a conflict for the w19 nav probe; neither
  "bakes everywhere" nor "coverage is zero" is the honest quote.**
- `L_HomeDawn` — **`.umap` 201 263 B (2026-12-09)**, and it **bakes**: 418/441 on-mesh over
  `z=[0.0..260.0]`, islands(one_step)=1->418, adjacency=792, re-measured on 5.9 by the w10a
  survey (`_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:4231`, `:4237`); the
  original 5.8-era count is `_staging/homecol_final4.json:10`. ⛔ **"One room, no partitions, no
  stairwell at all" is RETRACTED — the stairwell and the eight spec zones are real.** Measured
  from the authored geometry and re-verified this session in source and in the suite:
  - the flight is inside `SM_Home_Floor`, not a separate mesh — **160 vertices** inside the
    shaft footprint x 8..116, y 116..252, spanning **30 distinct Z heights** 105.86–220.0 cm;
    steps are **17.857 cm rise / 20.571 cm going = 40.9°**, inside the 44° `agent_max_slope`,
    so a 44/196 agent can walk it (`GameplayHomeTests.cpp:1465-1473`);
  - the corridor is real too: **593 vertices** of `SM_Home_Walls` inside the H2 rect
    x 320..1020, y 0..180, with soffit and floor (`:1475-1477`);
  - **all eight spec zones are authored** — `gen_home.py:261-274` defines V0 courtyard,
    V1 vestibule, V2 corridor, V3 kitchen, V4 main room, V5 bedroom, V6 alcove, V7 bathroom;
  - **`TP_Stairwell` exists at (140, 200, 0)**, inside the H1 vestibule and clear of the door
    swing; the corridor reverb zone was **never missing** — it is `HZ_H2_Corridor`, named to
    the spec's own zone ids alongside its four siblings (`:1479-1491`);
  - the test is now `NightWithGrandpa.Home.Assets.StairwellSpineIsAuthored` (renamed from
    `StairwellSpineIsNotAuthored`, "which is now false") and it is **Success** in the merged
    w18 suite: `_staging/testrun_w18merged_nullrhi.log.copy:7453`
    `Test Completed. Result={Success} Name={StairwellSpineIsAuthored}`.
  ⚠ What remains unasserted is the **flight's vertex data** in the test itself — that
  measurement came from the authored `.obj` and needs an editor-backed test
  (`GameplayHomeTests.cpp:1502-1508`).
- ⚠ **The tower's service-niche arithmetic is broken:** 190 cm of clearance to the deck below
  needs **an LO decision** (`BUILD_TOWER_HOME.md` §5 T5).
- `DAWN_LIGHTING.md:313` shows that **a genuinely missing `SkyAtmosphere` on the house was itself
  a bug that was found and fixed** — the same class of defect on the park is not excluded.

Specs: `Research/LEVEL_BUILD_MASTER.md` (broadest, read first),
`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` (zone detail; its Phase 1 is already done in source),
`Research/level_tower_spec_2026-09-27.md`, `_staging/build/BUILD_TOWER_HOME.md`.
Status of record: `docs/ROADMAP.md` (P1-5, P1-7, P1-8, P1-12, §6.4).
