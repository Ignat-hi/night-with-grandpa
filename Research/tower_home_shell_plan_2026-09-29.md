# Tower / Home shell plan — 2026-09-29

**Lane:** read-only analysis + plan. **Nothing was edited.** No editor, no UBT, no git, no
`Config\`. Exactly one file created: this one.

**Scope:** the geometry half of the failed EYES GATE of 2026-09-29
(`Research/eyes_tower_home_2026-09-29.md`). Builds on that verdict; does not contradict it.
One place where I *extend* it is called out explicitly in §4.3.

---

## 1. Method — and why it could be done without the editor

The eyes lane flagged the checkerboard's material identity as `UNVERIFIED` because
`ObjectTools.get_properties` returns `null` for every object-reference value through the
MCP bridge (`eyes_tower_home_2026-09-29.md:161-171`).

That bridge is not needed. **The source geometry is on disk as OBJ**
(`E:\GNight\_staging\geo\out\*.obj`), so every question below is answered by measuring
those files and by reading strings out of the `.uasset` name tables. All numbers in this
document are measured, not estimated.

Three measurements were used:

| Test | What it answers | Method |
|---|---|---|
| **Signed volume / bbox volume ("FILL")** | Is a mesh a closed shell or an open frame? | Divergence-theorem volume summed over all triangles, divided by the AABB volume. A closed box → ~100%. A frame → single digits. |
| **Ray escape** | Can you see out of this space? | Möller–Trumbore rays from the exact capture camera positions, 24 azimuths × 3 elevations, against every mesh in the level. A ray that reaches 20 000 cm is sky. |
| **Name-table strings** | What material does a mesh actually sample? | ASCII scan of the `.uasset` for `/Game/...` refPaths and `T_*` names. |

Scale: **1 UE unit = 1 cm** throughout, per `AGENTS.md` §2.2. The Tower and Home meshes are
all authored in **centimetres at scale 1**; nothing here is a metres-at-100 mesh. Do not
"normalise" anything below.

---

## 2. `L_TowerNight` — actor table (measured, complete)

21 static mesh actors + 34 other actors = 55 total. Actor→mesh mapping is exact (from
`Saved/shots/tower_meshes.json`); world bounds are exact (from
`Saved/shots/tower_rows_flat.txt`). **Every actor has scale 1,1,1 except `_15` and `_16`.**
Rotation was not captured by the roster — treated as identity, see §7.

| # | Actor | Mesh | Min (cm) | Max (cm) | Loc | Scale | FILL | Verdict region |
|---|---|---|---|---|---|---|---|---|
| 0 | `StaticMeshActor_0` | `SM_TowerPumpHall` | −580, −510, −20 | 580, 520, 276 | 0,0,0 | 1 | 11.9% | base hall |
| 1 | `StaticMeshActor_1` | `SM_TowerShaft` | −500, −500, 270 | 500, 500, 1600 | 0,0,0 | 1 | **9.3%** | **VOID** |
| 2 | `StaticMeshActor_2` | `SM_TowerDecks` | −503, −503, 240 | 503, 503, 1721 | 0,0,0 | 1 | 102.8% | **VOID** |
| 3 | `StaticMeshActor_3` | `SM_Tower_Tank` | −340, −340, 1712 | 340, 353, 1960 | 0,0,0 | 1 | solid | upper |
| 4 | `StaticMeshActor_4` | `SM_TowerRoofDeck` | −440, −440, 1960 | 440, 440, 2170 | 0,0,0 | 1 | solid | **GOOD — keep** |
| 5 | `StaticMeshActor_5` | `SM_TowerLampRoom_Glass` | −120, −120, 1980 | 120, 120, 2160 | 0,0,0 | 1 | 17.7% | upper |
| 6 | `StaticMeshActor_6` | `SM_TowerFinial` | −130, −130, 2160 | 130, 130, 2200 | 0,0,0 | 1 | solid | upper |
| 7 | `StaticMeshActor_7` | `SM_TowerBridge` | 437, −83, 1894 | 2644, 83, 2163 | 0,0,0 | 1 | solid | **GOOD — keep** |
| 8 | `StaticMeshActor_8` | `SM_TowerWindow` | 2610, −118, 1964 | 2692, 118, 2230 | 0,0,0 | 1 | solid | **GOOD — keep** |
| 9 | `StaticMeshActor_9` | `SM_TowerWindow_Glass` | 2646, −65, 1974 | 2652, 65, 2160 | 0,146,0 | 1 | — | **GOOD — keep** |
| 10 | `StaticMeshActor_10` | `SM_WindowGlowPlane` | 2655, −65, 1980 | 2657, 65, 2160 | 0,0,0 | 1 | — | **GOOD — keep** |
| 11 | `StaticMeshActor_11` | `SM_TowerLadder` | −37, −42, 0 | 37, 28, 420 | 0,0,0 | 1 | 87% | climb |
| 12 | `StaticMeshActor_12` | `SM_TowerLadder` | −37, −42, 400 | 37, 28, 820 | 0,0,400 | 1 | 87% | climb |
| 13 | `StaticMeshActor_13` | `SM_TowerLadder` | −37, −42, 800 | 37, 28, 1220 | 0,0,800 | 1 | 87% | climb |
| 14 | `StaticMeshActor_14` | `SM_TowerLadder` | −37, −42, 1200 | 37, 28, 1620 | 0,0,1200 | 1 | 87% | climb |
| 15 | `StaticMeshActor_15` | `SM_TowerLadder` | −37, −42, 1600 | 37, 28, 1720 | 0,0,1600 | **1,1,0.286** | 87% | climb |
| 16 | `StaticMeshActor_16` | `SM_TowerLadder` | −37, −42, 1720 | 37, 28, 1960 | 0,0,1720 | **1,1,0.571** | 87% | climb |
| 17 | `StaticMeshActor_17` | `SM_TowerServiceSlot` | −51, 0, −295 | 51, 105, −117 | 0,0,0 | 1 | 42.6% | below floor |
| 18 | `StaticMeshActor_18` | `SM_TowerServiceSlot` | −51, 52, 400 | 51, 157, 578 | 0,52,695 | 1 | 42.6% | landing |
| 19 | `StaticMeshActor_19` | `SM_TowerServiceSlot` | −51, 52, 800 | 51, 157, 978 | 0,52,1095 | 1 | 42.6% | landing |
| 20 | `StaticMeshActor_20` | `SM_TowerServiceSlot` | −51, 52, 1200 | 51, 157, 1378 | 0,52,1495 | 1 | 42.6% | landing |

Non-mesh actors that matter: `Brush_0` (−128..128 cube, the starter blockout — delete),
`PlayerStart_0` (300,350,0), `BP_Threat_C_0` (−380,300,0), 8 `TargetPoint`s,
`NavMeshBoundsVolume_0` (x/y −1100..1100, z −1350..3450), `RecastNavMesh-Default`
(baked bounds **z 280..2210**), 8 `PointLight`s, 2 `SpotLight`s, 1 `DirectionalLight`,
`SkyLight`, `ExponentialHeightFog_0`, `LocalFogVolume_0`, `PostProcessVolume_0`.

### 2.1 Ray-escape measurements (the void, quantified)

From the **exact** camera position of the failing capture `tower_03_void_check.png`
(0, 0, 340), 24 azimuths per row:

| Eye | Elev | Blocked | **Escaped to sky** | First blocker |
|---|---|---|---|---|
| (0,0,340) pump hall | 0° | 7 | **17** | `SM_TowerDecks` |
| (0,0,340) | 20° | 18 | 6 | `SM_TowerDecks` |
| (0,0,900) mid-shaft | 0° | 6 | **18** | `SM_TowerDecks` |
| (0,0,900) | 20° | 2 | **22** | `SM_TowerShaft` |
| (0,0,1500) upper shaft | 0° | 8 | **16** | `SM_TowerShaft` |
| (400,0,2000) catwalk | 45° | 2 | 22 | `SM_TowerBridge` |

**71% of the horizontal field of view at the failing camera is open sky.** That is the
verdict's "sky fills the left third, the right third, and every gap between the beams",
measured.

The catwalk row is the control: 22/24 escape at 45° elevation — and that is **correct**,
it is an open-air catwalk. It is why `tower_04` is a pass.

### 2.2 The pump hall is NOT the problem

Horizontal rays at player height z = 90, from the `PlayerStart`:

| yaw | 0° | 45° | 90° | 135° | 180° | 225° | 270° | 315° |
|---|---|---|---|---|---|---|---|---|
| blocker dist (cm) | 250 | 184 | 130 | 184 | 850 | 438 | 830 | 354 |

**All eight directions are blocked**, at 130–850 cm, by `SM_TowerPumpHall` (one by the
ladder). The pump hall has a floor slab (bottom z = −20, top z = 0) and is laterally
closed. It needs no new shell.

**This narrows the tower's void to exactly one volume: the shaft, z 270 → 1712.**

---

## 3. `L_HomeDawn` — actor table (measured)

17 static mesh actors + 33 other = 50 total. `L_HomeDawn.umap`'s name table lists
**exactly 17 `SM_Home_*` assets** — one per actor, no duplicates, no ground.

World bounds below are the **mesh-local** bounds from the source OBJ, and they match the
eyes lane's measured actor world bounds exactly wherever that lane reported an actor
(`eyes_tower_home_2026-09-29.md:49-53`), which **proves an identity transform** for those.
Actor indices marked `?` could not be resolved without the editor.

| # | Mesh | Min (cm) | Max (cm) | Size (cm) | FILL | Tris | Actor idx | Material sampled |
|---|---|---|---|---|---|---|---|---|
| — | `SM_Home_Walls` | −26, −186, −7 | 1587, 667, 250 | 1613×853×257 | 14.8% | 1650 | **0** ✅ | `M_Home_Walls` |
| — | `SM_Home_Roof` | −24, −184, 270 | 1584, 664, 420 | 1608×848×150 | 53.6% | 132 | **1** ✅ | `M_Home_Roof` |
| — | `SM_Home_Ceiling` | 0, −160, 230 | 1560, 640, 250 | 1560×800×20 | 126.5% | 11 | **2** ✅ | `M_Home_Ceiling` |
| — | `SM_Home_Curtain` | −3, −159, 6 | 1558, 656, 248 | 1561×815×242 | 0.8% | 252 | **17** ✅ | `M_Home_Curtain_PLACEHOLDER` |
| — | `SM_Home_FloorWet` | 320, 180, 0 | 640, 640, 0.01 | 320×460×0.01 | 22.1% | 2 | **16** ✅ | `M_Home_Floor_Wet` |
| — | `SM_Home_Well` | 604, −755, 0 | 796, −645, 186 | 192×111×186 | solid | 46 | **15** ✅ (y flipped) | `M_Home_Well` |
| — | `SM_Home_Floor` | 0, −160, 0 | 1560, 640, 220 | 1560×800×220 | 3.0% | 144 | ? | `M_Home_Floor` |
| — | `SM_Home_Courtyard` | −120, −1280, −6 | 1520, −24, 250 | 1640×1256×256 | 92.3% | 98 | ? | `M_Home_Courtyard` |
| — | `SM_Home_Glass` | 34, −181, 86 | 1563, 637, 234 | 1529×818×148 | 94.1% | 32 | ? | `M_Home_Glass_Dawn` |
| — | `SM_Home_WindowFrame` | 24, −187, 75 | 1570, 644, 246 | 1546×831×171 | 3.1% | 288 | ? | `MI_Home_Window_Painted` |
| — | `SM_Home_Radiator` | 377, 23, 0 | 1391, 623, 151 | 1014×600×151 | 10.9% | 835 | ? | `M_Home_Metal` |
| — | `SM_Home_Stove` | 322, 194, 0 | 636, 472, 155 | 314×278×155 | 1.0% | 354 | ? | `MI_Home_Stove_Sooted` |
| — | `SM_Home_Table` | 2, 60, 0 | 1482, 544, 172 | 1480×484×172 | 3.0% | 522 | ? | `MI_Home_Table_Wood` |
| — | `SM_Home_Chest` | 185, 194, 0 | 280, 245, 49 | 95×51×49 | solid | 42 | ? | `MI_Home_Chest_Painted` |
| — | `SM_Home_Bed` | 700, 240, 0 | 900, 380, 76 | 200×140×76 | 3.5% | 66 | ? | `MI_Home_Bed_Metal` |
| — | `SM_Home_Door` | 153, −10, 4 | 237, −4, 202 | 84×6×198 | solid | 37 | ? | `MI_Home_Door_Painted` |
| — | `SM_Home_DoorInt` | 362, 170, 2 | 978, 474, 203 | 616×304×201 | 0.1% | 36 | ? | `MI_Home_DoorInt_Painted` |
| — | `SM_Home_Samovar` | 471, 264, 79 | 509, 309, 126 | 38×45×47 | solid | 224 | ? | `M_Home_Metal_Brass` |

**There is no ground mesh in this table. There is no ground mesh in the level.**

### 3.1 Ray-escape measurements (Home is properly enclosed, and floats)

From the **exact** camera of the failing capture `home_04_exterior.png` (780, −900, 400):

| Elev | Blocked | **Escaped** |
|---|---|---|
| −20° | 20 | 4 (courtyard) |
| **0°** | **0** | **24** |
| +20° | 0 | 24 |
| +45° | 0 | 24 |

**24 of 24 horizontal rays reach the horizon from outside the house.** That is the world
grid in `home_04`, measured.

All-hit vertical columns:

| Column | Surfaces found below z=+400 |
|---|---|
| (780, −100) under house | `SM_Home_Roof` @ 288 — **nothing else** |
| (400, 300) interior | ceiling 250, roof 288, `FloorWet` 0 |
| (900, −600) courtyard | `SM_Home_Courtyard` @ −2 |
| (0, 0) origin | walls 250, ceiling 250, **floor 0**, roof 288, curtain 240 |
| (1900, 1300) nav-vol far corner | **NOTHING — open void to the sky** |
| (−1100, −1350) nav-vol far corner | **NOTHING — open void to the sky** |

### 3.2 Why the 3200 × 2800 nav volume spans empty space

`NavMeshBoundsVolume_0` covers x −1200…2000, y −1400…1400 = **3200 × 2800 cm**. The only
walkable surfaces inside it are `SM_Home_Floor` (x 0…1560, y −160…640) and
`SM_Home_Courtyard` (x −120…1520, y −1280…−24, top at z = −2).

Rasterised ground coverage over the nav volume, 60 × 60 samples, ray down, walkable =
a surface below z = 260:

> **651 / 3600 samples = 18.1% covered. 81.9% of the nav volume spans empty space.**

The volume was authored for a house sitting in a yard. **The yard was never built.** The
nav volume is not mis-sized; it is correctly sized for the level that was *intended*. It
is the ground that is missing.

---

## 4. Diagnosis

### 4.1 Tower void — ONE LINE

> **BY-DESIGN LATTICE, NOT A BROKEN IMPORT** — `SM_TowerShaft` is 768 triangles with a
> **9.3% signed-volume fill** and its `usemtl GN_Tower_Metal` group **resolved correctly** to
> `/Game/Art/LevelMats/M_Tower_Metal`, so the import is intact; the mesh was never a shell,
> and the 1000×1000×1330 block the bounds advertise is simply the *outer extent of a steel
> frame*, which is why it reads as an enclosing shell in AABB and as daylight in render.

**Evidence, in order of decisiveness:**

1. **The import worked.** `_staging\geo\out\SM_TowerShaft.obj` carries `usemtl
   GN_Tower_Metal`; `SM_TowerShaft.uasset` contains the refPath
   `/Game/Art/LevelMats/M_Tower_Metal`, which **exists** (26 515 B). A failed `usemtl`
   group would have produced no material slot or a wireframe — neither is present. 768
   real triangles came through.
2. **The topology is a frame.** Signed volume −123 165 673 cm³ against a bbox of
   1 330 000 030 cm³ = **9.26%**. A closed box needs 12 triangles. 768 triangles at 9.3%
   is a lattice, deliberately built. `SM_TowerPumpHall` is the same story at 11.9%.
3. **You can see out.** 17/24 horizontal rays escape from the failing camera (§2.1).
4. **The AABB is the trap.** `SM_TowerShaft` is 1000 × 1000 × 1330 and the *solid* things
   in the level (`SM_TowerDecks` 102.8%, `SM_Tower_Tank`, `SM_TowerRoofDeck` 1902%) have
   the *same* kind of 1000-ish footprint. Bounds cannot distinguish a frame from a box.
   This is the same class of error as the park scale defect (`AGENTS.md` §2.2.5).

**Consequence: the fix is "author a new enclosing shell", not "re-import a broken mesh".**
Re-importing would change nothing. The good news is that only **one** volume needs it
(§2.2), not the whole tower.

### 4.2 The checkerboard — 🚨 **the root cause claimed here was WRONG. Retracted 2026-09-29.**

> 🚨 **RETRACTION — this section previously asserted, as established fact, that the materials
> "sample a non-existent texture so UE substitutes the default checkerboard", and that the
> `T_T_` doubled prefix *was* the mechanism. That is REFUTED. The material graphs are
> functionally correct; the `T_T_*` literals are orphaned parameter names that cannot draw a
> pixel. The real remaining defect is **per-actor material-slot assignment** in the level, not
> anything inside the material assets. Everything below is corrected in place; the retracted
> reasoning is preserved so the error is not re-derived.**

**What is true (re-verified this session by byte scan of `Content\Art\LevelMats\*.uasset`):**

- **13 of the 18 Tower/Home materials contain a `T_T_*` literal.** The list below is right.
- **Zero `T_T_*.uasset` files exist** — the only `T_T_*` paths on the whole tree are seven
  `fontTools/ttLib/tables/T_T_F_A_.py` files inside Python venvs, which are unrelated.
- **The undoubled real assets all exist and are present**, e.g. `T_Rust004_Color`,
  `T_Plaster007_Color`, `T_Planks021_Color`, `T_CorrugatedSteel009_Color`,
  `T_Asphalt033_Color`, `T_Bricks097_Color`, `T_PaintedPlaster017_Color` — 61 `T_*.uasset`
  on disk.
- **Both names sit in the same FName table.** A raw byte scan shows `T_Rust004_Color` and
  `T_T_Rust004_Color` as neighbouring name entries in `M_Tower_Metal`, so the doubled name is
  *stored* — but a byte scan cannot say which property each is bound to. That distinction is
  what decides the question, and it is settled below by graph reachability, not by strings.

| Correct asset (exists) | Doubled literal also stored in the material | Reachable from an output? |
|---|---|---|
| `T_Rust004_Color` | `T_T_Rust004_Color` | **NO — orphan** |
| `T_Plaster007_Color` | `T_T_Plaster007_Color` | **NO — orphan** |
| `T_PaintedPlaster017_Color` | `T_T_PaintedPlaster017_Color` | **NO — orphan** |
| `T_Planks021_Color` / `_AmbientOcclusion` | `T_T_Planks021_*` | **NO — orphan** |
| `T_CorrugatedSteel009_Color` / `_AO` | `T_T_CorrugatedSteel009_*` | **NO — orphan** |
| `T_Asphalt033_Color` / `_AO` | `T_T_Asphalt033_*` | **NO — orphan** |
| `T_Bricks097_Color` / `_AO` | `T_T_Bricks097_*` | **NO — orphan** |

**The reachability measurement** — from `Research/eyes_gate_materials_2026-09-29.md` §1-2, run
in the live editor over all 18 materials, and **not re-run by this lane** (it needs the editor,
and this lane touched no editor): a **forward graph walk from all nine material outputs**
(`MP_BaseColor`, `MP_Normal`, `MP_Roughness`, `MP_Metallic`, `MP_EmissiveColor`,
`MP_AmbientOcclusion`, `MP_Opacity`, `MP_Specular`, `MP_Anisotropy`) found **every live sample
resolving to a real, correct asset**, and **0** `T_T_*` samples reachable from any output.

```
M_Tower_Metal   MP_BaseColor <- S0  Albedo    /T/Rust004/T_Rust004_Color
                MP_Metallic  <- S11 Metalness /T/Rust004/T_Rust004_Metalness
                MP_Normal    <- S6  Normal    /T/Rust004/T_Rust004_NormalDX
                MP_Roughness <- S8  Roughness /T/Rust004/T_Rust004_Roughness
```

**Where the literal actually is — a parameter NAME, not a texture path:**

```
M_Tower_Metal / S1  parameterName="T_T_Rust004_Color"  group=PBR
                    texture=/Game/Art/LevelMats/T/Rust004/T_Rust004_Color.T_Rust004_Color
```

Origin: `ingest_level_materials.py`, `Mat.sample()` — `setp(n, "parameter_name", name or ("T_%s"
% tex.get_name()), …)`. When `name` is empty the fallback is `"T_" + texture.get_name()`, and the
texture is *already* `T_Rust004_Color`, hence `T_T_Rust004_Color`. **Cosmetic, and it is a
generator defect** (`ingest_level_materials.py` is the owner), but it **cannot affect a rendered
pixel** because the node is unreachable.

**Why the orphans exist:** `stage3_materials` calls `new_material(r["name"])` on every run. On an
existing asset that returns the *existing* material and the graph is rebuilt on top of itself —
hence 8 texture samples in a 4-map PBR graph and duplicate parameter names (`S0`+`S2` both
`Albedo`, `S10`+`S11` both `Metalness`, `S7`+`S9` both `Roughness`). A rebuild-accumulation bug.

#### 4.2.1 What the checkerboard actually is: **per-actor material-slot assignment**

`/Engine/EngineResources/DefaultTexture` **is** UE's grey/white checkerboard, and six of the
thirteen materials do carry an orphan sample on it (`pN=Param`/`Param_1`, `group=None`):
`M_Tower_Metal S9`, `M_Home_Walls S8`, `M_Home_Ceiling S8`, `M_Home_Metal S9`,
`M_Home_Metal_Painted S9`, `M_Home_Metal_Brass S9`. **All are unreachable, so they do not draw
today.**

But the renders show a real checkerboard, and the decisive observation is that it is
**per-actor, not per-material-graph**:

| `Saved/shots/` | Checkerboard? |
|---|---|
| `gate_tower_01_wide_interior.png` | **plenty** |
| `gate_tower_02_catwalk_close.png` | **none** |
| `gate_tower_03_void_check.png` | **plenty** |

**Same level, same moment.** One material graph cannot behave three different ways at once — so
the difference cannot live in the material. It lives at the **actor / mesh material-slot**
layer: some `StaticMeshActor`s are not assigned one of the materials at all, and fall back to
the engine default.

⚠ **`UNVERIFIED`:** the per-actor slot list was **not measured.** `ObjectTools.get_properties`
rejects `root_component` on `StaticMeshActor`, and `SceneTools.find_actors` requires
`name`/`tag`/`collision_channels`. **This is the first thing the next lane should read**, and it
belongs to the geometry/authoring lane.

> **Therefore, retracted:** ~~"the fix belongs in the material assets, not in the level"~~ and
> ~~"fixing the material will finish it"~~ and the whole "checkerboard *albedo* over real
> relief" reading of `tower_04` / `home_02`. Those were inferences from a **refuted** mechanism
> — the eyes' "corrugated striations" and "fine speckle" are explained by the real normal and
> roughness maps those surfaces genuinely use, **not** by a substituted albedo. **Renaming
> `T_T_*` → `T_*` would change no pixels.** The `OverrideMaterials` observation below stands as
> a fact about *overrides*, but it is now the wrong inference: the missing assignment is in the
> **material slots**, which is a different property from `OverrideMaterials`.

Affected materials, in full (the 13 carrying the literal — **cosmetic, not a rendering bug**):
`M_Tower_Metal`, `M_Tower_Concrete`, `M_Home_Walls`, `M_Home_Ceiling`, `M_Home_Courtyard`,
`M_Home_Floor`, `M_Home_Floor_Wet`, `M_Home_Roof`, `M_Home_Well`, `M_Home_Wood`, `M_Home_Metal`,
`M_Home_Metal_Brass`, `M_Home_Metal_Painted`.
Unaffected (no `T_T_*` literal): `M_GN_Glow_Door`, `M_Home_Curtain_PLACEHOLDER`,
`M_Home_Glass_Dawn`, `M_Tower_Glass_Grime`, `M_Tower_WindowGlow`, and all 7 `MI_*`.

**`OverrideMaterials` is `[]` on all 21 Tower actors** — no *override* is in play, so nothing is
overriding the mesh slot from the level side. That does **not** establish that the material
assets are at fault: 🚨 the per-actor **material slot** assignment was never read
(`UNVERIFIED`), and it is the layer the render evidence points at.

### 4.3 One correction to the audit's framing

`level_reality_audit_2026-09-29.md:44-47` lists "the room is open to the void" as the
Tower's defect and proposes adding an enclosing shell. That is right about the **shaft**
and **wrong about the pump hall**: §2.2 shows the pump hall is already closed on all eight
horizontal bearings at player height. Enclosing the pump hall again would be wasted work.
Only z 270 → 1712 needs a shell.

---

## 5. Fix specification

New geometry is expressed as **origin-centred box meshes in centimetres at scale 1**, plus
the actor transform that places them. Every `set_actor_transform` call must send the
**complete** transform — omitted fields are read as IDENTITY, not "no change"
(`AGENTS.md` §2.5).

### 5.0 Step A — 🚨 **WITHDRAWN. This step was built on a refuted premise and will change no pixels.**

> 🚨 **RETRACTED 2026-09-29.** "Step A — MATERIAL REWIRE" instructed repointing
> `T_T_<Set>_Color` → `T/<Set>_Color` across 13 materials, on the theory that the samples were
> broken. **They are not.** Per §4.2 as corrected, every `T_T_*` node is an **orphan
> `parameterName`** unreachable from any output, and every live sample already resolves to the
> correct real asset. **Renaming would change zero rendered pixels and burn a material-rebuild
> pass.** Its supporting claims are also false as written: the slots are *not*
> `/Game/Art/LevelMats/T_T_<Set>_Color` (no such asset exists), and "re-saving the material
> clears the `DefaultTexture` fallback automatically" does not follow from anything measured.
> The cosmetic `T_T_*` rename is a **generator** fix
> (`ingest_level_materials.py`, `Mat.sample()`'s `"T_%s" % tex.get_name()` fallback) and belongs
> in the backlog, not in a 20-minute rendering pass.
>
> **Step A is replaced by the real one:** read the **per-actor material-slot assignment** on the
> Tower actors (§4.2.1) and assign the material where a slot is empty. That is the
> geometry/authoring lane, and it is what closes the checkerboard.

**13 material assets, 12 slot references. No geometry, no nav, no build.**

For each of the 13 materials in §4.2, in the material graph, repoint:

- `Color` ← `/Game/Art/LevelMats/T_T_<Set>_Color` → `/Game/Art/LevelMats/T/<Set>_Color`
- `AmbientOcclusion` (where present) ← `T_T_<Set>_AmbientOcclusion` → `T/<Set>_AmbientOcclusion`

Sets involved: `Rust004`, `Plaster007`, `PaintedPlaster017`, `Planks021`,
`CorrugatedSteel009`, `Asphalt033`, `Bricks097`.

Do **not** touch `NormalDX` / `Roughness` / `Metalness` — they are already correct.
Re-saving the material clears the `DefaultTexture` fallback automatically.

**Why first:** the entire "does it still look greybox" question was judged against a
checkerboard albedo. Every visual judgement made before this fix is unreliable, and
re-judging geometry first wastes the pass.

### 5.1 `L_TowerNight` — two new meshes

**`SM_Tower_ShaftShell`** — encloses the shaft, the one genuinely open volume.

| | |
|---|---|
| Interior clear | **1000 × 1000 cm** (matches `SM_TowerShaft`'s own x/y −500…500) |
| Wall thickness | **20 cm** |
| Outer size | **1040 × 1040 cm** |
| Z span | **270 → 1712 cm** (height **1442 cm**) — floor = pump-hall roof, top = tank underside |
| Actor location | **(0, 0, 991)** — centre of 270…1712 |
| Actor rotation | (0, 0, 0) · scale (1, 1, 1) |
| Material | `M_Tower_Metal` (Rust004 corrugated/steel — matches the catwalk read) |
| Collision | Block All |

No openings. The ladder (`_11`–`_16`, x −37…37, y −42…28) and the three landing platforms
(`_18`–`_20`, x −51…51, y 52…157) both sit **inside** the 1000 × 1000 clear volume, so the
climb needs no hole and the whole climb becomes an interior — which is the horror read and
kills the void. Interior headroom 1442 cm ≫ the 164 cm player capsule.

This stops the leak precisely: 24/24 rays that currently escape at (0,0,340) and (0,0,900)
will terminate on the shell's inner faces.

**`SM_Tower_Ground`** — kills the world-grid horizon seen in `tower_02`.

| | |
|---|---|
| Size | **8000 × 8000 cm** (80 × 80 m) |
| Thickness | 22 cm |
| Top face | **z = −22 cm** |
| Bottom | z = −44 cm |
| Actor location | **(0, 0, −33)** |
| Material | `/Game/Art/AC_Concrete002/M_Concrete002_Ground` (verified to exist, 5 assets in that folder) |
| Collision | Block All |

**Why z = −22 and not −20:** `SM_TowerPumpHall`'s floor slab occupies z −20…0. Coplanar
faces at −20 would z-fight across the whole hall footprint. At −22 the slab sits 2 cm
proud — invisible, and 2 cm is far below the 45 cm agent step height, so it does not
disturb navmesh. 80 m gives a 29 m apron beyond the 2200 × 2200 nav volume on every side.

**Do not touch:** actors `_3`, `_4`, `_7`, `_8`, `_9`, `_10` (z ≥ 1712 — the good region),
and do not move `_0`, `_1`, `_2`, `_11`–`_20`. **Delete `Brush_0`** (the 256 cm starter cube
at −128…128; `level_reality_audit_2026-09-29.md:47-49`).

The pump hall needs **nothing** (§2.2).

### 5.2 `L_HomeDawn` — one new mesh

**`SM_Home_Ground`** — the missing ground. Without it the level cannot be played.

| | |
|---|---|
| Size | **8000 × 8000 cm** (80 × 80 m) |
| Thickness | 20 cm |
| Top face | **z = −4 cm** |
| Bottom | z = −24 cm |
| Actor location | **(400, 0, −14)** — the nav volume's centre, ((−1200+2000)/2, (−1400+1400)/2) |
| Material | `/Game/Art/AC_Concrete002/M_Concrete002_Ground`, or `M_Home_Courtyard` (asphalt) for continuity with the existing courtyard — an art choice, not a correctness one |
| Collision | Block All |

**Why z = −4:** the two existing ground surfaces are the interior floor top at **z = 0**
and the courtyard top at **z = −2**. −4 clears both (no z-fighting on either) while staying
4 cm below the interior floor, i.e. ~0% of a 45 cm step height, so the navmesh walks
straight through.

**Coverage after this:** the 81.9% of the nav volume that is currently void becomes
covered. The nav volume itself needs **no resize** — it was always correctly sized
(§3.2).

80 m gives a 24 m apron beyond the nav volume on every side. **If the world grid still
shows at the horizon after this, the ground is too small or the level needs fog** —
`L_HomeDawn`'s name table contains **no `ExponentialHeightFog` or `LocalFogVolume`**
(§7), unlike the Tower. Verify in the editor and escalate if it recurs.

Nothing in `L_HomeDawn` needs a new shell — §3.1 confirms the house is properly enclosed
on all sides, and the eyes verdict agrees (`home_03`: "the room IS properly enclosed").

---

## 6. Order of work, and the nav dependency

```
 1. MATERIAL REWIRE            §5.0   13 materials, 12 slots. No geometry, no nav.
    └─ gate: re-shoot tower_01..04 + home_01..04. Judge THESE, not the old captures.
                                        │
 2. HOME GROUND                 §5.2   8000×8000, top z=-4, at (400,0,-14)
 3. TOWER GROUND                §5.1   8000×8000, top z=-22, at (0,0,-33)
 4. TOWER SHAFT SHELL           §5.1   1040×1040×1442, at (0,0,991)   [editor lane]
 5. DELETE Brush_0              §5.1
                                        │
 6. NAV RE-BAKE (BOTH LEVELS)   ◄──────┘  MUST come after 2, 3, 4. Exactly once.
                                        │
 7. EYES RE-GATE                full 8 captures, judge the 4th frame (§ exposure rule)
```

**Why the bake is last, and must happen exactly once:**

- **A ground plane is a navmesh event, not a cosmetic one.** In Home it moves walkable
  coverage from **18.1% → ~100%** of the nav volume. Every one of the 8 `TargetPoint`s /
  AI-relevant surfaces changes status. A bake taken before the ground exists is not merely
  stale, it is measuring a different level.
- **A separate lane is currently diagnosing nav coverage** (`AGENTS.md` §4,
  🚨 **the `snap_radius=200cm` line it was given does not exist** — 0 hits in all 13 logs, a
  source comment at `GrandpaNightGameMode.cpp:313-315`; the live format string at `:406` emits
  `rungs=`. What *is* on disk is `NightWithGrandpa_2.log:3335`/`:3342`
  `outcome=Timeout … threatState=Wander` with `threat=(0,0,96)`, and `:3402`
  `Unable to find RecastNavMesh instance` — sub-cause `UNVERIFIED`).
  **That
  lane's problem statement changes under it.** Tell it: a ground plane is landing in both
  levels, its bake will be invalidated, and it should diagnose on the current bake but
  re-verify after step 6 rather than re-deriving.
- **The shell (step 4) does not add walkable surface** — walls are not floors — so it is
  nav-neutral. It is sequenced before the bake only so there is exactly **one** bake, not
  two. If steps 2–4 slip to a later wave, the bake slips with them. Do not bake in between.
- **One editor lane per wave** (`AGENTS.md` §2.1.5). Steps 2–6 are one editor lane.
  Step 1 can run in a separate earlier wave — it touches no geometry, no `Config\`, no UBT
  and no nav, so it parallelises cleanly and unblocks the visual gate.
- **Kill → build → relaunch** (`AGENTS.md` §2.3). The eyes lane **left the editor OPEN**
  (`eyes_tower_home_2026-09-29.md:6-9`, PID 128124). A UBT run right now fails in under a
  second with `Unable to build while Live Coding is active` and **zero compile errors**.
  Run `E:\GNight\_staging\rebuild_and_launch.ps1`. Do not hand-roll UBT.

### 6.1 A nav finding the nav lane should have

`RecastNavMesh-Default`'s stored bounds are **z 280 → 2210**, while
`NavMeshBoundsVolume_0` spans **z −1350 → 3450**. The baked navmesh **starts at z = 280** —
that is, **above the pump-hall floor at z = 0**. On its face the ground floor the player
spawns on is not covered. 🚨 This was called "a strong candidate for the `snap_radius=200cm`
projection failure" — **no such failure is recorded in any retained log** (§4.2 above), so it
cannot be linked to an observed event. It remains a **legitimate independent observation**
about bounds coverage and is worth checking before the re-bake, so the re-bake is not run
twice — just not as a candidate for a fabricated line.

---

## 7. UNVERIFIED — honest list

| # | Item | Why | Who settles it |
|---|---|---|---|
| 1 | **Actor rotation** for all 21 Tower actors | The roster captured loc and scale but not rotation; treated as identity | Editor — `list_actors` / `get_transform` |
| 2 | **Home actor→mesh index** for the 11 rows marked `?` | `.umap` transforms are `FQuat4d`+`FVector3d`+`FVector3d` inside a compressed package; not parseable without a UE package reader. The 6 ✅ rows are proven by exact bounds match | Editor — `list_actors` |
| 3 | 🚨 ~~Whether `GDefaultTexture` is literally the checker seen~~ **RESOLVED as "no" for the materials** | The inference (`DefaultTexture` ref + `T_T_*` + zero `T_T_*` assets) is **refuted**: those `DefaultTexture` samples are **orphans, unreachable from any output**, and every live sample resolves to a real asset (`eyes_gate_materials_2026-09-29.md` §1-2). The remaining question is the **per-actor material-slot assignment**, not the material's Color slot | Editor — read the **material slots** on the Tower actors (§4.2.1) |
| 4 | In-render topology / whether any face is degenerate or single-sided | OBJ analysis is source-side; UE may have altered it at import | Editor — `SM_TowerShaft` → Modelling mode |
| 5 | Whether `M_Home_Curtain_PLACEHOLDER` is intentional or another placeholder | Named `_PLACEHOLDER`; has valid texture refs and no `T_T_*` | Author intent — LO |
| 6 | Optimal tower shaft Z span | 270→1712 is derived from the pump-hall roof and the tank underside. Aesthetically the shell may want to start at the pump-hall floor (0) instead | Art call, then measure |
| 7 | Whether 80 m of ground is enough to hide the horizon in Home | `L_HomeDawn`'s name table has **no fog actor** (unlike the Tower's `ExponentialHeightFog_0` + `LocalFogVolume_0`). Without fog, an 80 m plane may still show grid at its edge | Editor — re-shoot `home_04` |
| 8 | 🚨 The nav sub-cause — **there is no `snap_radius=200cm` line in any log** to diagnose. The open facts are `_2.log:3335`/`:3342` (`threatState=Wander`, `threat=(0,0,96)`) and `:3402` (`Unable to find RecastNavMesh instance`) | Owned by the separate nav lane | Nav lane |
| 9 | Whether `_17` (z −295…−117, below the floor) is intentional or mis-placed | `SM_TowerServiceSlot` hanging below the world origin | Art call |
| 10 | ~~The `T_T_` prefix origin in the ingest pipeline~~ **RESOLVED — and the generator is already fixed** | 🚨 **Found, 2026-09-29.** `_staging\build\ingest_level_materials.py` documents it in its own header (`:151-156`) and fixed it: the old line was `setp(n, "parameter_name", name or ("T_%s" % tex.get_name()), …)`, and **`get_name()` already returns `T_Rust004_Color`**, so the literal `T_` doubled the prefix. The current code at **`:2096`** is `setp(n, "parameter_name", name or texture_object_name(tex), "TextureSampleParameter2D")` — no doubling. `TEX_PREFIX = "T_"` remains at `:168` for the *asset* path, which is correct. **So there is no script to go find, and the cosmetics need no further work — only the 20 stale `parameterName` strings already baked into the 13 assets** | Cosmetic backlog only; does not affect rendering (§4.2) |

---

## 8. Files written by this lane

- `Research\tower_home_shell_plan_2026-09-29.md` — this file, and nothing else.
