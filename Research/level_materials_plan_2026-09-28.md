# Level Materials Plan — `L_TowerNight` + `L_HomeDawn`

**Owner of this file:** material-assets lane, 2026-09-28.
**Engine:** UE 5.8.3 (`++UE5+Release-5.8`, CL 58210709), source at `C:\Users\Ignat\UE5.8\UE_5.8`.
**Companion script:** `_staging/build/ingest_level_materials.py` (owns `/Game/Art/LevelMats/*`).
**Nothing in this document has been applied.** No `.uasset` was created or modified; no editor was
launched; no UBT run. The script's `--dry-run` output is the evidence for every number below.

> **Marking convention** — `[VERIFIED]` read off disk / engine source this session ·
> `[PROPOSED]` a design choice, changeable · `[GAP]` something that cannot be sourced from CC0 and
> is called out rather than defaulted.

---

## 0. Root cause — why all 39 slots render as the editor grid

The brief frames this as "material assignment". It is two **independent** defects, and only the
first one is visible.

### 0.1 The mesh slots are authored correctly and point at nothing `[VERIFIED]`

Every one of the 31 imported mesh `.uasset` files carries exactly **one** `FStaticMaterial` with:

| Field | Value | Source |
|---|---|---|
| `MaterialSlotName` | the OBJ's `usemtl` group — **correct** | `usemtl` line of each `.obj` in `_staging/geo/out/` |
| `MaterialInterface` | `/Engine/EngineMaterials/WorldGridMaterial` | serialized `MaterialInterface` in the `.uasset` |
| `ImportedMaterialSlotName` | same as `MaterialSlotName` | same |
| slot dependency key | `MAT_<slot name>`, e.g. `MAT_GN_Tower_Metal` | `\MaterialInstances\MAT_GN_Tower_Metal` |

The recorded Interchange options in every mesh are
`"bImportMaterials": true`, `"bCreateNewMaterials": true`, `"materialImport": "ImportAsMaterials"` —
**and no such material asset exists.** `Content\Art\Tower\` and `Content\Art\Home\` contain
`SM_*.uasset` and nothing else. The importer created the *slot*, intended to create the *material*,
wrote neither, and UE substituted `WorldGridMaterial` at render time. That is the grid.

### 0.2 The level-side override never landed either `[VERIFIED]`

`build_tower_umap.py:448-454` and `build_home_umap.py:531-536` both assign
`StaticMeshComponent.override_materials` from a four-entry `MATERIALS` table. A raw name-table scan
of the saved maps:

| Map | `OverrideMaterials` | `M_Concrete002` | `WorldGridMaterial` |
|---|---|---|---|
| `L_FactoryNight.umap` | **present** | **present** (3 materials) | present |
| `L_TowerNight.umap` | **absent** | **absent** | present |
| `L_HomeDawn.umap` | **absent** | **absent** | present |

So the override mechanism demonstrably works — it is in the factory map and not in the two new ones.
The `setp()` helper at `build_home_umap.py:302-322` swallows the failure into
`REPORT["prop_failures"]` and the build continues, which is exactly how this stayed invisible.

### 0.3 ⚠ And the override table contradicts the authored slot names anyway `[VERIFIED]`

Even had it landed, four assignments would have been wrong, because the build scripts' four-material
catch-all ignores which slot it is filling:

| Mesh | Authored `usemtl` | Build script's override | Verdict |
|---|---|---|---|
| `SM_TowerLampRoom_Glass` | `GN_Tower_Glass` | `MATERIALS["metal"]` (`build_tower_umap.py:520`) | **glass forced to metal** |
| `SM_TowerWindow_Glass` | `GN_Tower_Glass` | `MATERIALS["metal"]` (`:541`) | **glass forced to metal** |
| `SM_Home_Glass` | `M_SM_Home_Glass` | `MATERIALS["metal"]` (`build_home_umap.py:601`) | **glass forced to metal** |
| `SM_Home_Curtain` | `M_SM_Home_Curtain` | `MATERIALS["concrete"]` (`:618`) | **fabric forced to concrete** |

### 0.4 The fix: fix the **mesh slot**, not the actor override

`UStaticMesh::SetMaterial(0, M)` writes `FStaticMaterial::MaterialInterface` on the asset. It is:

- **31 calls instead of 39** — six actors share `SM_TowerLadder`, four share `SM_TowerServiceSlot`;
- **level-independent** — the fix survives any actor move, and `L_TowerNight`/`L_HomeDawn` need no
  re-save;
- **root-cause** — it repairs the null interface, rather than masking it per instance.

`override_materials` is deliberately **not** used. Per `AGENTS.md` §2.5, an omitted field on an
actor property is read as identity, and a partially-specified override array is a live footgun.

---

## 1. The 39 slots, inventoried as authored

Actor counts are read off the placement tables: `build_tower_umap.py:514-573`,
`build_home_umap.py:595-618`. Slot names are the `usemtl` lines of the 31 `.obj` files.

### 1.1 `L_TowerNight` — 21 actor-slots, 13 meshes, 4 authored slot names

| # | Authored slot | Mesh | Actors | Actor labels |
|---|---|---|---:|---|
| 1 | `GN_Tower_Concrete` | `SM_TowerPumpHall` | 1 | `Tower_PumpHall` |
| 2 | `GN_Tower_Metal` | `SM_TowerShaft` | 1 | `Tower_Shaft` |
| 3 | `GN_Tower_Metal` | `SM_TowerDecks` | 1 | `Tower_Decks` |
| 4 | `GN_Tower_Metal` | `SM_Tower_Tank` | 1 | `Tower_Tank` |
| 5 | `GN_Tower_Metal` | `SM_TowerRoofDeck` | 1 | `Tower_RoofDeck` |
| 6 | `GN_Tower_Metal` | `SM_TowerFinial` | 1 | `Tower_Finial` |
| 7 | `GN_Tower_Metal` | `SM_TowerBridge` | 1 | `Tower_Z7_Bridge` |
| 8 | `GN_Tower_Metal` | `SM_TowerWindow` | 1 | `Tower_ShopWindow` |
| 9 | `GN_Tower_Metal` | `SM_TowerLadder` | **6** | `Tower_Ladder_Z0_Z1` … `Tower_Ladder_Z5_Z6` |
| 10 | `GN_Tower_Metal` | `SM_TowerServiceSlot` | **4** | `Tower_ServiceSlot_Yard`, `_S1_Z2Z1`, `_S2_Z3Z2`, `_S3_Z4_Z3` |
| 11 | `GN_Tower_Glass` | `SM_TowerLampRoom_Glass` | 1 | `Tower_LampRoomGlass` |
| 12 | `GN_Tower_Glass` | `SM_TowerWindow_Glass` | 1 | `Tower_ShopWindow_Glass` (at `0,-146,0`) |
| 13 | `GN_Tower_WindowGlow` | `SM_WindowGlowPlane` | 1 | `Tower_WindowGlowCard` (collision off) |
| | | | **21** | 13 meshes, 12 `set_material` ops |

By authored name: **Concrete 1 · Metal 17 · Glass 2 · WindowGlow 1.**

### 1.2 `L_HomeDawn` — 18 actor-slots, 18 meshes, 18 authored slot names

| # | Authored slot | Mesh | Surface | Group |
|---|---|---|---|---|
| 1 | `M_SM_Home_Walls` | `SM_Home_Walls` | envelope, interior faces, 3 courtyard boundary walls | render |
| 2 | `M_SM_Home_Roof` | `SM_Home_Roof` | hipped roof, X −24…1584, Y −184…664, Z 270…420 (the 420 apex is the H1 stairwell guard rail) | roofing |
| 3 | `M_SM_Home_Ceiling` | `SM_Home_Ceiling` | 1560×800 ceiling at Z 230–250 | render |
| 4 | `M_SM_Home_Floor` | `SM_Home_Floor` | interior floor | timber |
| 5 | `M_SM_Home_FloorWet` | `SM_Home_FloorWet` | 320×460 wet overlay, Z 0–0.01 | timber |
| 6 | `M_SM_Home_Courtyard` | `SM_Home_Courtyard` | 1640×1140 yard | ground |
| 7 | `M_SM_Home_Well` | `SM_Home_Well` | 192×111×186 masonry well head | masonry |
| 8 | `M_SM_Home_Door` | `SM_Home_Door` | entry door 84×6×198 | painted timber |
| 9 | `M_SM_Home_DoorInt` | `SM_Home_DoorInt` | inner leaf 616×201 | painted timber |
| 10 | `M_SM_Home_WindowFrame` | `SM_Home_WindowFrame` | 288 mullioned members, whole envelope | painted timber |
| 11 | `M_SM_Home_Bed` | `SM_Home_Bed` | 200×140×76 iron bed | metal |
| 12 | `M_SM_Home_Table` | `SM_Home_Table` | 120×80×76 | timber |
| 13 | `M_SM_Home_Chest` | `M_SM_Home_Chest` | 95×51×49 | painted timber |
| 14 | `M_SM_Home_Radiator` | `SM_Home_Radiator` | 468×76 cast-iron, 732 faces | metal |
| 15 | `M_SM_Home_Stove` | `SM_Home_Stove` | 64×79×92 печь | metal |
| 16 | `M_SM_Home_Samovar` | `SM_Home_Samovar` | 38×45×47 brass | metal |
| 17 | `M_SM_Home_Glass` | `SM_Home_Glass` | 29 panes, 8 window walls, two-sash | glass |
| 18 | `M_SM_Home_Curtain` | `SM_Home_Curtain` | 288×723×228 drape, H6 south window | fabric |

**21 + 18 = 39.** Home: 18 meshes, 18 `set_material` ops.

> **⚠ The first draft of this plan listed only 17 of the 18 home meshes.** `SM_Home_Roof` —
> authored slot `M_SM_Home_Roof`, in `build_home_umap.py:596` and in the `.obj` listing — was
> omitted, and the actor-slot arithmetic (17 ≠ 18) is the only thing that caught it. It would have
> shipped as a grey hole on the level's most visible exterior surface. The script now carries a
> **bidirectional completeness check** (§1.3) that reconciles the tables against the `.obj` files
> on disk and `FAIL`s if either direction disagrees, so the class of bug cannot recur silently.

### 1.3 Completeness, checked mechanically

`[0b-bis]` in the dry run reconciles `TOWER_MESHES + HOME_MESHES` against
`glob("_staging/geo/out/SM_*.obj")`:

```
31 SM_*.obj on disk, 31 in the tables above
both directions reconcile. Nothing omitted, nothing invented.
```

It also checks that the assignment table covers exactly `39` actor-slots. It caught the second
real defect in this plan: `SM_TowerPumpHall` had no assignment row, because a `#` comment had
swallowed the first line of the `ASSIGN` dict. `38 of 39` → `FAIL` → fixed.

### 1.4 Tiling: the OBJs are UV-locked at 1 unit = 1 metre `[VERIFIED]`

This inverts the brief's expectation of "large tiling numbers", and it is the single most important
number in this plan.

| Evidence | Line | Text |
|---|---|---|
| `gen_tower.py` | `:143-144` | `# 1 texture tile = 1 m; +1000 keeps the UVs positive` / `np.dot(p, u) / 100.0 + 1000.0` |
| `gen_tower.py` | `:17, :499` | `planar UV = cm/100 (1 tile = 1 m)` |
| `gen_home.py` | `:241` | `Planar projection at real scale (1 texture tile per 100 cm)` |

Measured off the written `.obj` files, confirming it end-to-end:

| Mesh | World extent (cm) | `vt` U span | cm per UV unit |
|---|---|---|---|
| `SM_TowerPumpHall` | 1160 | 11.60 | **100.0** |
| `SM_Home_Floor` | 1560 | 15.60 | **100.0** |
| `SM_Home_Roof` | 1584 | 17.68 | 89.6 — the roof's planar UV basis rotates per face normal, so the span is the diagonal, not the width; the pump-hall and floor rows are the clean measurements |

**Therefore `UTiling` is texture repeats per metre, and the tile size in centimetres is `100 / UTiling`.**
A 90 cm plank floor is `UTiling 1.111`, not `11.1`. A 200 cm wall is `UTiling 0.500`, not `5`.
The `+1000` offset on the tower is an integer, so it shifts the tiling phase by whole tiles and is
invisible.

**2:1 correction.** `ingest_assets.py:733-736` (the already-audited rule) halves the repeat on the
short texture axis when the albedo is 2:1, so a family's world tile stays square in world space and
texels stay isotropic. Two of the seven sets used here are 2:1 — **measured, not assumed**:
`PaintedPlaster017`, `Bricks097` and `CorrugatedSteel009` are `1024×512`; the other four are
`1024×1024`. The dry run prints the measured pixel size of every map and applies the correction
from that, never from a hardcoded table.

**Self-test `[0h]`.** The dry run re-derives every printed `UTiling` from the UV rule and checks
`tile_cm × UTiling ÷ 100 = 1.0000 repeats/m` for all 14 textured recipes. All pass.

---

## 2. The source sets — 7 of 15, all CC0

The brief says use the 196 files. It does **not** say import all 196. Eight of the fifteen ambientCG
material sets have no surface in either level; importing them would cost VRAM and buy nothing.
Seven are used.

| Set | Zip (on disk) | Bytes | CRC | Maps present | Maps used | Colour px |
|---|---|---:|---|---|---|---|
| `Plaster007` | `_staging/downloads/ambientcg/materials/Plaster007_1K-JPG.zip` | 8 071 422 | ok | Color, NormalDX, **NormalGL**, Roughness, AO, Displacement | Color, NormalDX, Roughness, AO | 1024² |
| `Rust004` | `…/Rust004_1K-JPG.zip` | 8 155 677 | ok | Color, NormalDX, **NormalGL**, Roughness, **Metalness**, Displacement | Color, NormalDX, Roughness, **Metalness** | 1024² |
| `PaintedPlaster017` | `…/PaintedPlaster017_1K-JPG.zip` | 4 721 132 | ok | Color, NormalDX, **NormalGL**, Roughness, Displacement — **no AO** | Color, NormalDX, Roughness | **1024×512** |
| `Planks021` | `…/Planks021_1K-JPG.zip` | 7 052 612 | ok | Color, NormalDX, **NormalGL**, Roughness, AO, Displacement | Color, NormalDX, Roughness, AO | 1024² |
| `Bricks097` | `…/Bricks097_1K-JPG.zip` | 5 172 084 | ok | Color, NormalDX, **NormalGL**, Roughness, AO, Displacement | Color, NormalDX, Roughness, AO | **1024×512** |
| `Asphalt033` | `…/Asphalt033_1K-JPG.zip` | 9 722 569 | ok | Color, NormalDX, **NormalGL**, Roughness, AO, Displacement | Color, NormalDX, Roughness, AO | 1024² |
| `CorrugatedSteel009` | `…/CorrugatedSteel009_1K-JPG.zip` | 3 912 365 | ok | Color, NormalDX, **NormalGL**, Roughness, **Metalness**, AO, Displacement | Color, NormalDX, Roughness, AO — **Metalness deliberately not imported**, §3.2 | **1024×512** |

Every zip is byte-size cross-checked against a value in the script and CRC-tested with
`ZipFile.testzip()`. **That guard earned its keep:** the first draft of this plan carried a
`CorrugatedSteel009` expected size of 7 861 893 B that I had *not* measured, and the dry run flagged
the real file as 3 912 365 B. The CRC was clean and all seven maps read at the expected
dimensions, so the file was intact and **my table was wrong** — the table now carries the measured
value. A size mismatch is a `WARN`, never a silent pass.

**`NormalGL` is deliberately not imported** — it is the same image with green inverted, so it is
half the normal VRAM for zero information (`ingest_assets.py:637-652`). `Displacement` is not
imported: `LICENCE-All.txt:42` records displacement as a known unwired gap, and wiring it needs
Nanite tessellation setup that is out of this lane's scope.

**27 textures, 1K.** At ~0.6 MB resident each (BC1 albedo / BC5 normal / BC4 gray, full mip chain)
that is **≈ 16 MB** against a 600 MB tower ceiling (`level_tower_spec_2026-09-27.md` §7.5) and a
650 MB home ceiling (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.6). The spec's own estimate for the whole
tiling-metal family was ~98 MB; this plan is a sixth of that.

### 2.1 Licence — recorded per asset, both sources read verbatim this session

| Source | Licence | Verbatim | Attribution |
|---|---|---|---|
| **ambientCG** — all 6 sets | **CC0 1.0 Universal** | `docs.ambientcg.com/license`: *"All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License … You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission. You can include the raw files in your project, for example a video game."* Also `ambientcg.com`: *"free to use without attribution - even in commercial circumstances."* | **None required.** |
| **Poly Haven** — not used in this plan; the two emissive candidates were rejected, see §4.1 | **CC0 1.0** | `polyhaven.com/license`, fetched this session: *"Our assets are all licensed as CC0, which is effectively Public Domain … You can use our assets for any purpose, including commercial work. You do not need to give credit or attribution."* | None required. |
| `Fabric031_2K-JPG.zip` — **opt-in extension only** (§3.4) | **CC0 1.0** — same ambientCG site-level dedication | as above | None required. |

This closes project gap `U7` in `ASSET_LICENSING_DECISION.md` §7.2 (*"Poly Haven — not fetched"*)
for the licence question, and restates the local provenance record
`_staging/acg/LICENCE-All.txt:2-4`. **Zero purchases. Zero logins. Zero marketplace EULA assets.**

Note: the six zips themselves contain **no licence file** (each holds only maps plus one preview
`.png`); the CC0 dedication is site-level, which `ASSET_LICENSING_DECISION.md` §7.2 U6 records as
"the correct level for a blanket CC0 dedication".

---

## 3. The mapping — 39 slots, every one with a source and a number

### 3.1 Tower

| Slot | Material | Source | Maps | Target tile | **U** | **V** | Why this and not the obvious alternative |
|---|---|---|---|---:|---:|---:|---|
| `GN_Tower_Concrete` | `M_Tower_Concrete` | `Plaster007` | C, N, R, AO | 200 cm | **0.5000** | **0.5000** | **Substitute, flagged.** No cast-concrete SKU exists in the 15. `Plaster007` is the only *monolithic* (joint-free, fine-grain) set, and at 200 cm a fair-faced hall wall and a fine plaster are indistinguishable under a sodium lamp at 1–3 m. `Bricks097` is the alternative if the art pass prefers exposed brick; `PavingStones*` is wrong (visible joints on a cast base). ⚠ The project already owns a real concrete material, `M_Concrete002` (`/Game/Art/AC_Concrete002/`, verified present in `L_FactoryNight.umap`) — it is the literal match for a slot named *Concrete*, but it is **not** one of the 196, so it is reported here and not used. |
| `GN_Tower_Metal` | `M_Tower_Metal` | `Rust004` | C, N, R, **M** | 250 cm | **0.4000** | **0.4000** | The level's primary — 17 of 21 slots, 80 % of the area by the spec's own count. `Rust004` is chosen over `CorrugatedSteel009` and `MetalWalkway014` for three reasons: (a) it is the material the level is *about* — `GDD.md:159` *"старая водонапорная башня завода"*, a neglected 1979 steel tower, and `GDD.md:21` the streetlights *"не горели уже третий год"*; (b) it is the only non-deck metal set with a real **Metalness** map, so metallic is driven from texture and one material can read as rusted tank cladding *and* as cleaner bar ladder without authoring two; (c) 1024² keeps the tower inside 600 MB. `MetalWalkway014` is the better *deck* material (it has an Opacity map for grating) but it is wrong for a tank, a finial and a 22 m bridge, and it is one slot. **Cost of one slot for nine meshes:** a 4 cm ladder rung samples 1.6 % of a tile. Accepted — what reads at 2.5 m is the metallic/rust split, not the texel. |
| `GN_Tower_Glass` | `M_Tower_Glass_Grime` | **none — procedural** `[GAP]` | — | — | — | — | **No glass exists in the 196.** `level_tower_spec` §7.2 already rules: *"grime multi-pane glass — author it, it is not a downloadable asset"*; `ASSET_LICENSING_DECISION.md` §6.5 lists window glass as **TEXTURE ONLY** and condensation glass as a **TOTAL GAP** (`q=condensation` → 0). Built procedurally — see §4.1. |
| `GN_Tower_WindowGlow` | `M_Tower_WindowGlow` | **none — procedural** | — | — | — | — | Emissive. See §4.1 for the full double-count arithmetic. |

### 3.2 Home — render, ground, masonry

| Slot | Material | Source | Maps | Target tile | **U** | **V** | Why |
|---|---|---|---|---:|---:|---:|---|
| `M_SM_Home_Walls` | `M_Home_Walls` | `PaintedPlaster017` | C, N, R | 200 cm | **0.5000** | **0.2500** | *"painted plaster"* is **штукатурка под покраску** — the actual finish of a Soviet communal stairwell and flat in 1979, and the 2:1 correction applies (1024×512). The walls are only 250 cm tall, so a 200 cm tile gives 1.25 courses: the oil-paint mottle reads at human scale instead of the 1.4 m scale a 400 cm tile would give. The GDD's *"старый жилой массив"* (`GDD.md:21`) is painted render, not bare block. |
| `M_SM_Home_Ceiling` | `M_Home_Ceiling` | `PaintedPlaster017` | C, N, R | 300 cm | **0.3333** | **0.1667** | Separate material at a **coarser** tile so the ceiling does not share the walls' repeat — at 250 cm and 0.5 V the two would be visibly the same surface. Lime-washed ceiling against oil-painted wall is also the real contrast in a Soviet flat. |
| `M_SM_Home_Courtyard` | `M_Home_Courtyard` | `Asphalt033` | C, N, R, AO | 400 cm | **0.2500** | **0.2500** | Exterior asphalt, per `level_tower_spec` §7.1's *"the yard only, never inside"*. Tile pulled from the family's audited 1000 cm default down to 400 cm: a 1000 cm tile over a 1K albedo is **1.02 px/cm**, and the courtyard is read from 1–3 m during the `CHASE_1` courtyard run (`GDD.md:173`). 400 cm gives 2.56 px/cm. |
| `M_SM_Home_Well` | `M_Home_Well` | `Bricks097` | C, N, R, AO | 150 cm | **0.6667** | **0.3333** | The brick family's audited world size is 150 cm ≈ 1.5 m ≈ two 8-course repeats at 6.5 cm — correct coursing for a masonry well head (колодец). 2:1 correction applies. `Plaster007` was rejected: a courtyard well head is masonry, and `GDD.md:163` names it as a set piece. |
| `M_SM_Home_Roof` | `M_Home_Roof` | `CorrugatedSteel009` | C, N, R, AO | 55 cm | **1.8182** | **0.9091** | **Substitute, flagged — and the Metalness map is deliberately NOT imported.** `CorrugatedSteel009` is the only **ribbed** sheet in the batch, and ribbed asbestos-cement sheet (рифлёный асбоцемент) is *the* covering on a 1979 хрущёвка hipped roof; at 55 cm per tile the ribs land near their real ~13 cm pitch. But the scan is **galvanised steel**, and a metalness map here would make the roof a specular sheet that catches `DawnSun_East` at 8.0 and blows out the level's entire payoff. Asbestos cement is a dielectric, so **metallic is a constant 0.10**, roughness a constant 0.88, and the albedo is tinted `(0.62, 0.66, 0.60)` grey-green for algae staining — the same reasoning as `M_Home_Metal_Painted`, and the same refusal to tell a metalness lie that `MATERIAL_SPEC.md` §3.2 makes about rust. `Wetness 1.00`: the one home surface in direct rain. |

### 3.3 Home — timber, metal, glass, fabric

| Slot | Material | Source | Maps | Target tile | **U** | **V** | Why |
|---|---|---|---|---:|---:|---:|---|
| `M_SM_Home_Floor` | `M_Home_Floor` | `Planks021` | C, N, R, AO | **90 cm** | **1.111** | **1.111** | ⚠ `ingest_assets.py:726-729` **explicitly refuses to invent a world size for `Planks021`** and warns instead. This plan derives one: `Planks021` reads as 6 boards across a square tile, and a 1979 communal floor is 130–150 mm boards → **6 × 15 cm = 90 cm** `[PROPOSED]`. That is the one number in this document not backed by a measured audit, and it is the one to check by eye first. On a 1560 cm floor it is 17.3 repeats — the largest tiling here, and the only place the brief's "large tiling numbers" intuition is right, because this is the one surface that genuinely wants a fine repeat. |
| `M_SM_Home_FloorWet` | `M_Home_Floor_Wet` | `Planks021` | C, N, R, AO | **90 cm** | **1.111** | **1.111** | **The tiling must be identical to `M_Home_Floor` or the wet patch reads as a different floor.** The 320×460 cm quad sits at Z 0–0.01 directly on top of the floor quad, sharing the same world-locked UV space, so any tiling difference is a visible seam. Separate *material* because the graphs differ (roughness 0.12 vs 0.72, albedo ×0.55, normal ×0.40 — `level_tower_spec` §7.3). |
| `M_SM_Home_Door` | `MI_Home_Door_Painted` → `M_Home_Wood` | `Planks021` | C, N, R, AO | 90 cm | **1.1111** | **1.1111** | 84×198 cm leaf. The boards of a plank door run **vertically**, and a square tile at 1.111 gives vertical boards on both axes without stretching. Painted, not bare: the paint colour is a `PaintTint` vector parameter, and the grain survives underneath as the faint relief of Soviet oil paint thinned over 40 years. `GDD.md:163` — *"Дед входит через подъезд"*, the door is the climax object. |
| `M_SM_Home_DoorInt` | `MI_Home_DoorInt_Painted` → `M_Home_Wood` | `Planks021` | C, N, R, AO | 90 cm | **1.1111** | **1.1111** | Same boards and same 90 cm tile, different tint (interior leaves were usually a second, darker oil paint) and a different MI. Shares the master graph — see §3.5. |
| `M_SM_Home_WindowFrame` | `MI_Home_Window_Painted` → `M_Home_Wood` | `Planks021` | C, N, R, AO | 90 cm | **1.1111** | **1.1111** | 288 mullioned members across the whole envelope; window sections are 8–12 cm, so a 90 cm tile puts the grain finer than the section it sits on, which is how a painted sash reads. Whitewash tint, not oil paint. |
| `M_SM_Home_Table` | `MI_Home_Table_Wood` → `M_Home_Wood` | `Planks021` | C, N, R, AO | 90 cm | **1.1111** | **1.1111** | Same graph, bare-varnish tint, lower roughness. 120×80 cm top. |
| `M_SM_Home_Chest` | `MI_Home_Chest_Painted` → `M_Home_Wood` | `Planks021` | C, N, R, AO | 90 cm | **1.1111** | **1.1111** | Same graph, dark oil-paint tint. 95×51 cm carcass. |
| `M_SM_Home_Bed` | `M_Home_Metal` | `Rust004` | C, N, R, **M** | 50 cm | **2.0000** | **2.0000** | An iron bed frame, 200×140 cm, members 3 cm. Target tile pulled to 50 cm (from the family's 200 cm audited default) so a 3 cm member still gets a legible frame rather than 1.5 % of a texel. ⚠ The mattress is fabric and there is no fabric in the 196 — see §3.4. One slot, two materials' worth of surface; the frame is the larger area and the part that reads as an object. |
| `M_SM_Home_Radiator` | `M_Home_Metal_Painted` | `Rust004` | C, N, R, **M** | 50 cm | **2.0000** | **2.0000** | 468×76 cm, 732 faces, fin pitch ≈ 4 cm. **Substitute, flagged:** a Soviet communal radiator is *painted*, not rusted, and `ASSET_LICENSING_DECISION.md` §6.5 lists it as a **HERO surface with no source at all** (`q=radiator` → 0). The graph therefore takes metallic from a **constant 0.15, not the map** — paint over iron is a dielectric, and `MATERIAL_SPEC.md` §3.2 makes exactly this point for rust on `GN_Metal`: *"rust is a dielectric, this is the whole point"*. The ribbing that makes a Soviet radiator instantly recognisable is geometry, not texture, and it is already in the mesh. |
| `M_SM_Home_Stove` | `M_Home_Metal` | `Rust004` | C, N, R, **M** | 60 cm | **1.6667** | **1.6667** | The печь, 64×79×92 cm: sooted sheet steel over a cast plate. Same graph as the bed, different `Tint` (soot, near-black) and `RoughBias`. 60 cm because a 64 cm object at 1.5 m wants its pitting visible. |
| `M_SM_Home_Samovar` | `M_Home_Metal_Brass` | `Rust004` | C, N, R, **M** | 50 cm | **2.0000** | **2.0000** | 38×45 cm brass. `Rust004`'s albedo is the only fine pitted surface available at this scale, and **pitted brass at metallic 1.0 and roughness 0.25 is exactly what an unpolished 1979 samovar looks like** — this is a match, not a compromise. The graph therefore overrides metallic to a **constant 1.0** and applies a brass multiply, because a metalness map that reads rust is a lie about brass. |
| `M_SM_Home_Glass` | `M_Home_Glass_Dawn` | **none — procedural** `[GAP]` | — | — | — | — | See §4.1. |
| `M_SM_Home_Curtain` | `M_Home_Curtain_Fabric` (opt-in) **or** `M_Home_Curtain_PLACEHOLDER` | `Fabric031` / `Plaster007` | see §3.4 | 60 cm / 20 cm | **1.667** / **5.000** | **1.667** / **5.000** | **The one genuine hole.** See §3.4. |

### 3.4 ⚠ `M_SM_Home_Curtain` — the one slot CC0 inside the 196 cannot fill

`M_SM_Home_Curtain` is 288×723×228 cm: a full drape on H6's south window, the only south-facing
opening and the one the finale camera looks through (`build_home_umap.py:166-174`).
**No fabric exists among the 15 ambientCG sets.** ambientCG's textile category is not in this batch;
`ASSET_LICENSING_DECISION.md` §6.5 has no fabric row at all.

Two honest options, both in the script, neither silent:

| Option | Source | Tiling | Licence | Status |
|---|---|---|---|---|
| **`--allow-fabric` (off by default)** | `Fabric031_2K-JPG.zip`, on disk at `_staging/acg_dl/` (32 527 172 B, CRC clean, 2048² Color/NormalDX/Roughness, no AO) — same site, same CC0 1.0 dedication, already downloaded, never imported | 60 cm → U/V **1.667** | CC0 1.0, no attribution | **Proposed.** Out of the 196, so opt-in. 2K matches the home's *"~18 unique 2K domestic"* VRAM budget (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.6) exactly. |
| **Default path** | `Plaster007` at 20 cm → U/V **5.000**, roughness 0.92, two-sided, dark saturated tint | 20 cm | CC0 1.0 | **Labelled a placeholder, not fabric.** A 20 cm tile of `Plaster007`'s fine grain reads as a coarse cloth weave at 2.5 m. It keeps the level out of a grey hole without pretending to be textile. |

`M_SM_Home_Bed`'s mattress and `M_SM_Home_Curtain` are the two fabric surfaces in the level; the
curtain is reported here, the mattress is noted against the bed in §3.3.

### 3.5 Material / MI count

`UTiling`/`VTiling` live on `UMaterialExpressionTextureCoordinate`
(`MaterialExpressionTextureCoordinate.h:22-26`) and are **not** exposed as material parameters, so
two surfaces needing one texture at different scales need two *materials* — this is the fact
`ingest_assets.py:717-719` already records. Where only the **tint** differs, a material **instance**
is the correct answer and costs one shader permutation set instead of one graph.

| Kind | Count | Names |
|---|---:|---|
| Textured materials | 13 | `M_Tower_Concrete`, `M_Tower_Metal`, `M_Home_Walls`, `M_Home_Roof`, `M_Home_Ceiling`, `M_Home_Floor`, `M_Home_Floor_Wet`, `M_Home_Courtyard`, `M_Home_Well`, `M_Home_Wood`, `M_Home_Metal`, `M_Home_Metal_Painted`, `M_Home_Metal_Brass` |
| Procedural materials | 5 | `M_Tower_Glass_Grime`, `M_Tower_WindowGlow`, `M_Home_Glass_Dawn`, `M_Home_Curtain_PLACEHOLDER`, `M_GN_Glow_Door` |
| Fabric (opt-in) | 1 | `M_Home_Curtain_Fabric` |
| Material instances | 7 | `MI_Home_Door_Painted`, `MI_Home_DoorInt_Painted`, `MI_Home_Window_Painted`, `MI_Home_Table_Wood`, `MI_Home_Chest_Painted`, `MI_Home_Bed_Metal`, `MI_Home_Stove_Sooted` |
| `MaterialParameterCollection` | 1 | `MPC_TowerWet` |
| Textures | 27 (+3 with `--allow-fabric`) | |
| **New `.uasset` total** | **53** (+3) | all under `/Game/Art/LevelMats/` |

**Why 7 instances and not 7 more materials.** The painted/bare timber family (5 surfaces) and the
bed/stove metal family (2 surfaces) differ *only* in tint and a roughness bias. Tinting a shared
`Planks021` / `Rust004` albedo is the physically right model anyway — Soviet oil paint over grain,
soot over steel — and a `VectorParameter` + a material instance costs one shader permutation set
instead of one graph. `MI_Home_Bed_Metal` and `MI_Home_Stove_Sooted` are the same move: the bed
frame is bare oxidised iron, the печь is sooted, and sooting is a `(0.16, 0.14, 0.13)` multiply
plus `+0.22` roughness, not a different scan.

`M_Tower_Glass_Grime` is kept separate from `M_Home_Glass_Dawn` even though both are procedural,
because the two levels need different opacity: §4.6.

### 3.6 Wetness — the spec's mechanism, and where it is engine-impossible

`level_tower_spec_2026-09-27.md` §7.3 is explicit that this is the constraint that decides the whole
material strategy: `r.Substrate.EnableLayerSupport = False` means **no `SubstrateLayerBlend`**, so
wetness must be scalar parameters on a single graph. Every material here follows that.

The spec then asks for a 4-parameter `MPC_TowerWet` and per-zone `Wetness` values of
0.60 / 0.75 / 0.80 / 0.95 / 1.00. ⚠ **An MPC scalar is a single global value.** There is no
per-actor override for a material parameter collection, so the spec's per-zone table cannot be
expressed through one MPC. The script implements the two mechanisms that do work:

| Parameter | Where | Default | What it buys |
|---|---|---|---|
| `Wetness` (scalar) | **on every material** | per material, §3.7 | per-surface trim, settable on a MID with no level edit |
| `Wetness` (scalar) | on `MPC_TowerWet` | 0.75 | one global "how wet is tonight" dial |
| graph | `Wetness_mat × Wetness_mpc` | | the material's parameter is a **trim around** the global, not a replacement |
| `RustStreak` | scalar on the metal materials | 0.6 | vertical streaking — `megascans_asset_list.md:235` rates it Must: *"Vertical streaking sells wet more than any albedo texture"* |
| `Biofilm` | scalar on `M_Tower_Metal` | 0.35 | green-grey growth on the tank interior and floor pans; **scalar, not MPC**, precisely so it can be dialled per material instead of greening the whole tower |
| `GrateBacklightBoost` | scalar on `M_Tower_Metal` | 0.4 | roughness reduction on horizontal grating so the Z3/Z1 spots read as stripes |

The four lerp targets are the spec's, verbatim: roughness **0.72 → 0.18**, base colour **×1.0 →
×0.55**, normal strength **×1.0 → ×0.40**, base-colour tint toward **(0.06, 0.055, 0.045)** — cold
wet, because `GDD.md:128` permits only sodium orange and kiosk red, and a warm wet tint would invent
a third. Normal strength is done as `Lerp((0.5,0.5,1), N, Lerp(1,0.40,Wet))`, which is the correct
way to attenuate a tangent-space normal into `MP_Normal` and costs three nodes.

### 3.7 Per-material `Wetness` defaults `[PROPOSED]`

From the spec's per-zone table, mapped onto whole meshes (a mesh is one slot, so a mesh spanning two
zones gets the wetter value):

| Material | `Wetness` | Reason |
|---|---:|---|
| `M_Tower_Concrete` | 0.95 | Z0 pump hall — standing water, drip catchers, a floor gully |
| `M_Tower_Metal` | 0.85 | shaft, decks, tank, bridge, ladders; Z5/Z6/Z7 are 1.00 and the bridge is one slot with the shaft |
| `M_Tower_Glass_Grime` | 1.00 | lamp room is entered; the pane is streaming |
| `M_Tower_WindowGlow` | — | unlit, no wetness |
| `M_Home_Walls` | 0.70 | rendered facade, rain-soaked but sheltered |
| `M_Home_Roof` | **1.00** | the one home surface in direct rain |
| `M_Home_Ceiling` | 0.00 | interior, dry |
| `M_Home_Floor` | 0.30 | interior boards, dry |
| `M_Home_Floor_Wet` | 1.00 | it is the wet patch |
| `M_Home_Courtyard` | 0.80 | open yard, direct rain |
| `M_Home_Well` | 0.90 | open-topped, collects rain |
| `M_Home_Wood` (5 MIs) | 0.25 | interior joinery, dry |
| `M_Home_Metal` (2 MIs) / `_Painted` / `_Brass` | 0.20 | interior ironwork and brass, dry |
| `M_Home_Curtain_*` | 0.00 | interior textile |

---

## 4. Emissive, and the light interaction

### 4.1 What the existing rig actually is

| Level | Actor | Type | Intensity | Radius | Colour | Shadows |
|---|---|---|---:|---:|---|---|
| Tower | `Moonlight_Tower` | directional | 7.0 | — | 0.62, 0.68, 0.80 | yes |
| Tower | `Skylight_Night` | skylight | 2.2 | — | 0.60, 0.66, 0.78 | no (`real_time_capture` off) |
| Tower | `Lamp_Z0`…`Lamp_Z4` (6) | point | **300** | **900 cm** | 1.00, 0.52, 0.18 | Z0 and Z4 only |
| Tower | `Lamp_LampRoom` | point | 120 | 400 cm | 1.00, 0.78, 0.45 | no |
| Tower | **`Window_Emissive`** | point | **400** | **350 cm** | 1.00, 0.84, 0.60 | no |
| Tower | `Spot_Grate_Z3` / `_Z1` | spot | **1200** / 900 | 500 / 450 cm | 1.00, 0.52, 0.18 | yes |
| Home | `DawnSun_East` | directional | 8.0 | — | 1.00, 0.90, 0.78 | yes |
| Home | `Skylight_Dawn` | skylight | 1.6 | — | — | no |
| Home | 8 point lamps | point | 70–300 | 340–900 cm | sodium (1.00,0.52,0.18) … warm white | `Lamp_Vestibule` only |

Post process, `build_tower_umap.py:676-687` and `build_home_umap.py:917-931`:

| | Tower `PPV_Tower` | Home `PPV_HomeDawn` |
|---|---:|---:|
| `min_brightness` | −2.0 EV | −1.0 EV |
| `bloom_intensity` | **0.9** | **1.1** |
| `bloom_threshold` | **1.2** | **1.1** |
| `saturation` | 0.72 | 0.80 |
| `contrast` | 1.15 | 1.05 |
| `white_temperature` | 6800 K | 5200 K |

### 4.2 The home has **no** authored emissive slot

The brief asks for "the home's lit doorway" to be emissive. ⚠ **It does not exist as a slot.** All
18 home slot names are real surfaces; there is no glow card in the 18 OBJs, and `SM_WindowGlowPlane`
— the tower's only emissive card — is not part of the home set. There is also no lamp-fixture mesh
and no peephole mesh, so the GDD's lit-doorway beat (`GDD.md:163` — *"держи дверь: подслушивание
(ухо к двери), глазок"*) has **no geometry to be emissive on**. `ASSET_LICENSING_DECISION.md` §6.5
lists the peephole as a HERO surface with no source and it is bespoke-modelled.

**Decision:** `M_GN_Glow_Door` is built and **deliberately left unassigned**. Assigning it to
`M_SM_Home_Door` would make the whole door leaf glow, which is wrong. It is staged for the editor
lane to place as a spill card behind the inner leaf. The dry run prints it as
`UNASSIGNED — staged for manual placement` rather than quietly counting it as one of the 39.

The home's dawn read is **not** emissive and does not need to be: `build_home_umap.py:132-149`
measures a 203 cm band of direct sun entering H4's two east windows from the directional at 8.0.
Glass at low opacity plus a real directional is the physically-correct dawn, and adding an emissive
to `M_SM_Home_Glass` would double-count the sun on the one surface the level is built around.

### 4.3 `M_Tower_WindowGlow` — the values and the arithmetic

The card is `SM_WindowGlowPlane`: 2 cm thick, 130 cm wide, 180 cm tall, seated inside the shop
window frame (frame `X 2610–2692, Y ±118, Z 1964–2230`; card `X 2655–2657, Z 1980–2160`), spawned
with collision off. It is visible from the bridge looking in, so **TwoSided = True**.

Bloom is a threshold-and-scale on the frame's luminance: `bloom_out ≈ intensity × max(0, L − threshold)`,
`L` = Rec.709 luma of the linear emissive. The spec's proposed `Emissive ≈ (12, 10, 7)`
(`level_tower_spec` §7.2) computes as:

```
L(12,10,7) = 0.2126·12 + 0.7152·10 + 0.0722·7 = 2.551 + 7.152 + 0.505 = 10.21
bloom_out  = 0.9 × (10.21 − 1.2) = 8.11
```

**8.11 units of additive bloom, centred on a 130×180 cm card, on a level whose post-process runs at
`min_brightness −2.0 EV` and whose stated art direction is that *the emissive eyes are the only bright
thing*** (`MATERIAL_SPEC.md` §4, F4-6: eyes > 5× the face mean). The bloom lobe does not stop at the
window: it lifts the Z7 bridge decking and the 22 m of shaft above it.

**Proposed values** — same hue as the card's own point light `Window_Emissive` (1.00, 0.84, 0.60),
scaled to a luminance of **3.29**, which is **2.74× the tower's 1.2 threshold** — enough to bloom,
not enough to flood:

```
L_target = 3.29
s        = 3.29 / (0.2126·1.00 + 0.7152·0.84 + 0.0722·0.60) = 3.29 / 0.8567 = 3.841
Emissive = (3.84, 3.23, 2.31)          # linear RGB
bloom_out = 0.9 × (3.29 − 1.2) = 1.88  # 4.3× less than the spec's (12,10,7)
```

Material: `Shading Model = Unlit`, `Blend Mode = Opaque`, `Two Sided = True`, no normal, no
roughness, no lighting response. `Emissive` drives `MP_EmissiveColor` through a `VectorParameter`
named `GlowIntensity` (default **3.84, 3.23, 2.31**) so the editor lane can dim it per zone without
touching the graph.

### 4.4 ⚠ The double count, and the light change I cannot make

The card is **Unlit**, so it does not receive `Window_Emissive` — the two are not literally summing on
the same surface. They are **competing for the same highlight budget**, and at the authored values
the window wins it by a wide margin: a 400 cd source at 350 cm radius is *already* the second-brightest
thing in the level after the moon, and the card then adds an 8.11-unit bloom lobe on top of it.

| | Authored | Proposed | Δ |
|---|---:|---:|---|
| `Window_Emissive` intensity | **400** | **180** | −55 % |
| `Window_Emissive` radius | 350 cm | 350 cm | unchanged |
| `Window_Emissive` colour | 1.00, 0.84, 0.60 | unchanged | — |
| card emissive luminance | 10.21 | **3.29** | −68 % |
| bloom out at the window | 8.11 | **1.88** | −77 % |

**180 cd over a 350 cm radius** puts illuminance `180/d²`; at the far end of the bridge run
(~3.5 m) that is 14.7 lux — a warm pool on the decking, which is the light's actual job, without
competing with the card that represents the source.

> **⚠ The `Window_Emissive` change is a PROPOSAL I cannot apply.** The light is a level actor and
> levels are not this lane's to touch. It is one line in `build_tower_umap.py:606`:
> `("Window_Emissive", 2560, 0, 2070, 400, 350, False)` → `180`. The **card emissive is the part
> my script owns**, and it lands at 3.29 regardless of whether the light is ever changed — 3.29
> against a 400 cd spill and 3.29 against a 180 cd spill differ, which is why the light number
> needs a decision.

**Do not touch, and why:**
- the six `Lamp_Z*` at **300 @ 900 cm** — the spec's whole metal-deck read depends on them, and
  `GDD.md:159`'s *"его шаги отзываются в железных настилах"* is carried by that grating;
- `Spot_Grate_Z3` at **1200** and `_Z1` at **900** — these are the *only* lights that make the
  grating read as stripes rather than a pool (`GrateBacklightBoost` exists for the same reason);
- `Lamp_LampRoom` at **120 @ 400 cm** — it sits behind the new 0.18-opacity glass, and at 120 cd the
  lamp room correctly reads as a warm shape through the pane. Raising it would put a second bloom
  source on the same 240 cm glass;
- `Moonlight_Tower` 7.0 and `Skylight_Night` 2.2 — the night key, and `Moonlight_Tower` is the
  **only** shadow-casting directional in the level (a second one trips the engine warning quoted at
  `LightGridInjection.cpp:1899-1908`).

### 4.5 `M_GN_Glow_Door` — values

Unlit, unassigned. Sodium, because `Lamp_Vestibule` (1.00, 0.52, 0.18, intensity 300) is the sodium
key and per `build_home_umap.py:808-810` it is *"the last lamp to go out"*. Target luminance
**2.40**, against the home's **1.1** threshold and **1.1** bloom intensity — deliberately lower than
the tower's 3.29, because this is a spill card, not a light source, and the finale camera sits on the
volume with the higher bloom intensity:

```
L_target = 2.40
s        = 2.40 / (0.2126·1.00 + 0.7152·0.52 + 0.0722·0.18) = 2.40 / 0.5975 = 4.017
Emissive = (4.02, 2.09, 0.72)          # linear RGB
bloom_out = 1.1 × (2.40 − 1.1) = 1.43  # gentler than the tower's 1.88
```

### 4.6 `M_Tower_Glass_Grime` and `M_Home_Glass_Dawn` — the two procedural glasses

No glass texture exists in either source (§3.1), so both are procedural and both are **not** glass
scans. `BLEND_Translucent`, `TwoSided = True` (the lamp room is entered; the home's panes are
seen from both sides), and no normal map — a pane is flat.

| | `M_Tower_Glass_Grime` | `M_Home_Glass_Dawn` |
|---|---|---|
| Base colour (linear) | 0.035, 0.040, 0.038 | 0.030, 0.034, 0.033 |
| `Opacity` param `GlassOpacity` | **0.18** | **0.12** |
| Roughness | `Lerp(0.05, 0.40, Fresnel(2.5) · GrimeAmount)` | `Lerp(0.04, 0.30, Fresnel(2.5) · GrimeAmount)` |
| `GrimeAmount` param | 0.35 | 0.30 |
| `Wetness` | 1.00 | 0.55 |

The Fresnel term is the honest stand-in for a grime mask: it is 0 head-on and 1 at grazing, and grime
and condensation genuinely collect and read hardest at the frame and at glancing angles. It costs two
nodes, needs no texture, and is tunable where a grime scan would be.

**Why the home's opacity is lower (0.12 vs 0.18):** the home is the only place the sun enters.
`build_home_umap.py:132-136` measures a 203 cm band of entry heights through H4's two east windows
from `DawnSun_East` at 8.0. At 0.18 the panes would eat ~18 % of the level's entire payoff.

### 4.7 ⚠ MegaLights does not support Directional Lights

`MATERIAL_SPEC.md` §1.3 quotes the engine tooltip for `r.MegaLights.EnableForProject` (on,
`Config/DefaultEngine.ini:96`): *"MegaLights … **does not support Directional Lights**."* Both levels
depend on a directional for their key — `Moonlight_Tower` 7.0 and `DawnSun_East` 8.0 — and
`LEVELS_TOWER_HOMEDAWN_SPEC.md` §8 lists *"MegaLights+DirectionalLight"* as a Home blocker. Emissive
is the one thing MegaLights serves well, which is an argument *for* keeping the two glow materials
emissive rather than faking them with a bright light. This does not change any value above; it is
recorded because it bears on whether the emissive is carrying more of the load than intended.

---

## 5. Slots that cannot be filled

| Slot | What is missing | Evidence | What the script does |
|---|---|---|---|
| `M_SM_Home_Curtain` | **fabric** — no textile in the 196 | §3.4 | `M_Home_Curtain_PLACEHOLDER` on `Plaster007` at 20 cm, **labelled a placeholder**; `--allow-fabric` upgrades to the real `Fabric031` |
| `M_SM_Home_Glass` | **glass** — no glass in the 196 | `level_tower_spec` §7.2; `ASSET_LICENSING_DECISION` §6.5 (`Facade*` are Materials, condensation is a TOTAL GAP) | `M_Home_Glass_Dawn`, procedural, grime from Fresnel not a mask |
| `GN_Tower_Glass` | **glass** — same | same | `M_Tower_Glass_Grime`, procedural |
| `GN_Tower_Concrete` | **cast concrete** — the 15 have no plain concrete; the nearest is plaster | `ingest_assets.py:683-700` family table; 15-set inventory | `Plaster007` **flagged as a substitute**; `M_Concrete002` reported as the better literal match if the owner relaxes the 196-only rule |
| `M_SM_Home_Roof` | **asbestos-cement sheet** — the only ribbed sheet in the batch is galvanised steel | §3.2 | `CorrugatedSteel009` with **metallic forced to 0.10** and the Metalness map not imported, **flagged as a substitute** |
| `M_SM_Home_Radiator` | **cast-iron radiator** — a listed HERO surface with no source anywhere | `ASSET_LICENSING_DECISION` §6.5, `q=radiator` → 0 | `Rust004` with metallic forced to 0.15 (paint over iron is a dielectric), **flagged as a substitute** |
| `M_SM_Home_Samovar` | **brass** — no metal set is brass | 15-set inventory | `Rust004` albedo as pitting + metallic forced to 1.0 + brass multiply. Recorded as a *match*, not a substitute |
| `M_SM_Home_Bed` (mattress half) | **fabric** | same as curtain | bed frame is metal and is the larger area; the mattress is noted, not split |
| home lit doorway | **no slot and no geometry** | §4.2 | `M_GN_Glow_Door` built and **left unassigned** |
| work tickets, rust-streak overlay, biofilm, condensation glass, rope, moss, standing water, dry leaves, ivy | all §7.4/§6.5 hero surfaces with no source | `ASSET_LICENSING_DECISION` §6.5 | out of scope — no mesh exists to carry them |

Nothing was defaulted to `WorldGridMaterial` silently. Every substitution is named, and the two
materials built from nothing are marked procedural in the dry-run output.

---

## 6. Running it

```powershell
# 1. dry run — writes NOTHING, needs no editor, ~0.2 s
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_level_materials.py --dry-run
```

```
==============================================================================
PREFLIGHT COMPLETE  --  0 warnings, 0 failures
==============================================================================
  NOTE  M_SM_Home_Curtain is served by M_Home_Curtain_PLACEHOLDER and is FLAGGED as a
        placeholder, not fabric. Re-run with --allow-fabric for the real Fabric031 2K.
  NOTE  M_GN_Glow_Door is built and left UNASSIGNED. The home has no authored emissive slot.

DRY RUN COMPLETE  --  0.2 s, nothing written
```

The real run happens **inside the editor**, in the window when it is free. Three ways to select it,
in precedence order — because both existing runners in this project
(`run_tower_home.ps1:243`, `verify_loop.ps1:135`) pass a **bare** script path, and that is the only
invocation this project has ever proven:

| # | Mechanism | How |
|---|---|---|
| 1 | `MODE` constant | change one word at the top of the script: `MODE = "REAL"` |
| 2 | Environment variable | `$env:GN_MATERIALS_MODE = "REAL"` before launching the editor |
| 3 | Command-line flag | `-ExecutePythonScript="…/ingest_level_materials.py" --real` |

```powershell
# 2. the real run, in the editor's window
$env:GN_MATERIALS_MODE = "REAL"
# optional, to upgrade the curtain off the placeholder:
# $env:GN_MATERIALS_FABRIC = "1"
Start-Process E:\GNight\UE_5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe `
  -ArgumentList 'E:\GNight\NightWithGrandpa.uproject', `
                '-ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py'
```

**`MODE` defaults to `"DRY"`.** A bare `-ExecutePythonScript=<this file>` with no argument, no
environment variable and no flag runs the preflight and writes nothing. A script that creates 53
`.uasset`s must not be one keystroke from doing so.

`parse_known_args` is used rather than `parse_args`, because under `-ExecutePythonScript=` this
process's `sys.argv` is Unreal's own command line; the dry run is verified to survive
`-ExecutePythonScript=x --unattended --nosplash` and still report 0 failures.

Per `AGENTS.md` §2.3 the editor is a single shared resource and UBT refuses to run while it is open,
so the real run happens in the editor's window and touches no `.uasset` until it executes.
`replace_existing` is set on textures and materials so re-runs are idempotent; the script only ever
writes inside `/Game/Art/LevelMats/`.

**Expected wall time: 3–6 minutes**, of which shader compilation dominates: 27 texture imports
(1K JPEG decode + BC compress) ≈ 30–80 s, 19 material graph builds with `recompile_material` on a
cold DDC ≈ 90–200 s, 7 MIs ≈ 10 s, 31 `set_material` calls and one save ≈ 5 s. A warm DDC takes it
under a minute.

**Order matters:** `--real` runs stages in dependency order — textures → MPC → materials → MIs →
slots → save — and **aborts before stage 3** if any stage 1 texture failed and **aborts before
stage 5** if any material graph failed, so no material is ever compiled against a missing map and
no mesh is ever repointed at a half-wired one.

**Re-run safety:** stage 3 deletes and rebuilds each material it owns. A material instance from a
previous run that still parents one of them is repaired by UE's own reference redirect, and stage 4
recreates every instance anyway — so a second run is clean, not additive.

---

## 7. Verification, and what is still `UNVERIFIED`

| Claim | Status |
|---|---|
| 39 slots, 21 tower + 18 home, with the authored names above | `[VERIFIED]` — `usemtl` lines of the 31 `.obj` + the two placement tables |
| 31 meshes, 7 `GN_Tower_Metal` meshes covering 17 actor-slots | `[VERIFIED]` — the completeness check reconciles both directions against disk |
| Every slot's `MaterialInterface` is `WorldGridMaterial` | `[VERIFIED]` — serialized name table of all 31 `.uasset` |
| `override_materials` absent from both new maps, present in the factory map | `[VERIFIED]` — raw string scan |
| 4 build-script assignments contradict their own authored slot names | `[VERIFIED]` — §0.3 |
| UVs are 1 unit = 1 m on both levels | `[VERIFIED]` — `gen_tower.py:143-144`, `gen_home.py:241`, and measured spans |
| 7 sets, 27 maps, CRC clean, all 1K | `[VERIFIED]` — `ZipFile.testzip()` + measured JPEG dimensions |
| ambientCG and Poly Haven are both CC0, no attribution | `[VERIFIED]` — both licence pages read this session |
| Every tiling number in §3 | `[VERIFIED]` arithmetic, re-derived and self-tested in the dry run (`[0h]`, 14/14 pass) |
| `Planks021` = 90 cm per tile | `[PROPOSED]` — derived from 6 boards × 15 cm; `ingest_assets.py:726-729` refuses to invent this. **Check by eye first.** |
| Emissive luma 3.29 / 2.40 and the bloom arithmetic | `[PROPOSED]` on the values, `[VERIFIED]` on the formula. Threshold and intensity are read off the build scripts, and the dry run recomputes both from the emissive constants. |
| `Window_Emissive` 400 → 180 | `[PROPOSED]` — **not applied**; level actor, not this lane's |
| The two glass materials and the two glow materials **look** right | **`UNVERIFIED` — no render exists.** Per `AGENTS.md` §3.4 the eye gate is the orchestrator's native vision on a `view_selected` + MATERIAL-shading frame, and it is a separate window. |
| `Plaster007` is indistinguishable from cast concrete on the pump hall at 1–3 m under sodium | **`UNVERIFIED` — an art judgement, not a measurement.** Stated as a substitute because it is one. |
| `M_Home_Roof` reads as Soviet asbestos-cement rather than galvanised steel | **`UNVERIFIED` — an art judgement.** The metallic constant and the grey-green tint are the mitigation; only a render settles it. |

**Three defects this plan's own dry run caught, recorded because each would have shipped:**

1. **`SM_Home_Roof` was missing from the 18-slot table** (§1.2). The level's most visible exterior
   surface would have stayed grey. Found by the actor-slot arithmetic; now permanently guarded by
   the bidirectional completeness check.
2. **`SM_TowerPumpHall` had no assignment row**, because a `#` comment had swallowed the first line
   of the `ASSIGN` dict. Found by the `39 of 39` coverage assertion.
3. **An invented byte size for `CorrugatedSteel009`** in the source table (§2). Found by the
   size + CRC guard. The file was fine; the table was not.

**The first thing to look at** when the editor is free: the tower's Z3 deck with `M_Tower_Metal` at
0.4000 tiling under `Spot_Grate_Z3` (1200). If the rust reads too fine at that distance, the fix is
the tiling number, not the texture set. Second: the home's roof, which is the one material whose
substitute is a lie about metalness by design.
