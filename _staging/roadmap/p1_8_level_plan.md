# P1-8 — Level completeness: measured gap list and executable art-pass plan

**Lane:** `level-plan` (read-only design). **Date:** 2026-12-09. **Project:** `E:\GNight`.
**Deliverable owner:** this file only. No editor, UBT, MCP, or git write was used to produce it.

**Status of record:** `docs/ROADMAP.md` row P1-8 — *"Level completeness: Tower missing props vs
the 82-actor plan; Home zone set; Tower/Home enclosing shells"*, action *"Art pass with fresh
census after save"*. Matrix copy: `_staging/roadmap/goal_closure_matrix.md` — status `OPEN`,
self-declared **"Inherited 2026-10 measurement — not re-censused on 5.9"**, action *"one editor
lane: fresh census after save, then dress the delta"*, acceptance *"census + fresh saved map +
render"*. The inherited claims being tested: `_staging/roadmap/docs_1_outcomes.md` — *"Tower
missing 61 of 82 prop actors"*, *"Home lacks H1–H7 zones"*.

**Every census in this document is 5.8-era (2026-10-17) and predates the 5.9 migration resave
of both maps (2026-12-06 19:58).** Nothing here is a 5.9 measurement. The probe stages in §6
re-measure before any authoring; the numbers below are the prior, not the verdict.

---

## 0. Verdict

1. **The 82-actor plan exists and was found and parsed.** `Research/level_tower_spec_2026-09-27.md`
   §3 + §3.2 is a paste-able Python actor table. Parsed this session: **138 `dict()` rows, 17
   classes, 82 `StaticMeshActor` rows over 35 distinct mesh paths**, with §3.3's own census
   table (lines 841–860) agreeing. Its own note: fold 18 `flange_ring` + 14 `rust_lump`
   instances and the expected Outliner total is **106** (138 − 32); §8.6's check expects 106.
2. **"Tower missing 61 of 82" is stale and was never an actor count.**
   `_staging/build/BUILD_TOWER_HOME.md` §5 T6 records the 2026-09 *build-time* state — *"13 OBJs
   exist, of which 11 are structural → 21 actors after instancing … 61 actors short"*. The live
   Tower was re-censused on **2026-10-17 15:14** (`_staging/ladder_census_all_levels.json`,
   verdict `OK`): **108 actors, of which 77 StaticMeshActors** — 2 above the spec's own expected
   total of 106, with a different composition. The w42 rotation census
   (`_staging/w42_tower_rot_census.json`, 23:46 the same day) independently reads **77 SM rows**.
   Two instruments agree on 77.
3. **The real Tower gap, re-derived by family join (desk join, not an Outliner match):** of the
   plan's 82 SM rows, **39 have a live counterpart** (33 present by family/rename/merge, 6 more
   as partial-family stock) and **43 do not**. Of those 43: 8 are the unbuilt Yard/entry set,
   18 are interior props whose **assets already exist**, 10 are shortfalls on four
   partially-present families (sconces, airduct, propane, wall lamps), 3 are missing/unresolved
   meshes, and 4 facade rows are **role-covered** by the shaft shell. Plus, from the non-SM
   classes: **26 planned functional actors are absent** (6 ladder volumes, 6 NavLinkProxy,
   12 TriggerBoxes) and the audio zones changed class (5 `ReverbVolume` planned vs 3 live
   `AudioVolume`). These are gameplay/audio deliverables, not art — recorded here, routed out.
4. **"Home lacks H1–H7 zones" is refuted.** `_staging/build/build_home_umap.py` header was
   re-measured on 27.09 (*"every zone exists … 18 files, 4722 quads, 9444 triangles"*, zone
   table H0–H7) and the live census `_staging/w6_home_census.json` reads **50 actors / 19
   StaticMeshActors** with the zone envelope meshes (Walls, Ceiling, Roof, Floor, Courtyard,
   Ground) and 8 lights + 8 TargetPoints. **Home's P1-8 item is done, not open.** What remains
   is *furnishing* (peephole, letterbox, kitchen units, sofa, dresser, bathroom basin, plants)
   and **3 missing zone reverb volumes (H1, H3, H6)**.
5. **Shells: both levels' enclosure exists.** Tower: `SM_Tower_ShaftShell_V2` at `(0,0,991)`
   (walls + cap plate, world z 270–1712) plus `SM_Tower_Ground` at `(0,0,-33)`; pump hall already
   closed on 8/8 bearings. Home: `SM_Home_Ground` at `(400,0,-14)` plus a complete house envelope
   — the shell plan itself says *"Nothing in L_HomeDawn needs a new shell"*. **One real defect:**
   the Tower shell's cap plate (z 1692–1712) sits ~92.7 cm above the Z4 deck (1599.33) — below the
   164 cm player capsule and the 196 cm nav agent — and the Z4→Z5 ladder (1600→1720) passes
   through it. The smallest fix that preserves enclosure and restores the climb is a hatch in the
   cap over the ladder footprint (owner decision D1).
6. **No write in this plan is navmesh-neutral by default.** Ground/shell geometry is a navmesh
   event; any change requires **one** re-bake after all geometry, then a **fresh census**, then
   renders. Details and the single-bake ordering are in §5.4 and §6.

---

## 1. Sources read this session (and what each one provides)

| File | What it provides here |
|---|---|
| `docs/ROADMAP.md` (row P1-8) | The task's wording and acceptance intent |
| `_staging/roadmap/goal_closure_matrix.md` | Status `OPEN`, *"not re-censused on 5.9"*, action, acceptance |
| `_staging/roadmap/docs_1_outcomes.md` (O1) | The two inherited claims this plan tests: "61 of 82", "Home lacks H1–H7" |
| `Research/level_tower_spec_2026-09-27.md` | **The 82-actor plan source.** §3/§3.2 Python table (138 rows), §3.3 census table, §2.2 vertical stack, §2.3 jump math, §4.3 authored-mesh list, §4.4 OBJ import contract, §8.6 read-back |
| `_staging/build/BUILD_TOWER_HOME.md` | Provenance of "61 short" (2026-09 build snapshot, §5 T6) and the T/H mesh tables (§2/§3) |
| `_staging/w42_tower_rot_census.json` | Tower live SM roster, 77 rows: `label`, `loc`, `mesh`, `rot`, `scale` (2026-10-17 23:46) |
| `_staging/ladder_census_all_levels.json` | All-class actor census for all four levels, names only, verdict `OK` (2026-10-17 15:14). Tower **108**, Home **50** |
| `_staging/w6_home_census.json` | Home live roster, 50 rows: `class`, `label`, `name`, `loc` |
| `_staging/homecol_final4.json` | Home nav coverage **418/441 at z 0.0**, park control 441/441; `level_saved: true`; `adjacency_links: 0` (instrument — see §8) |
| `_staging/homecol_truth.json` | The park line-trace control (0/5) that marks the ray instrument broken |
| `_staging/geo/gen_level_shells.py` + `_staging/geo/gen_level_shells_report.json` | Shell authoring script; cap plate 1692–1712; 0/11 up-rays escape with lid; open bottom at z 270 |
| `_staging/geo/out/SM_Tower_ShaftShell.obj`, `SM_Tower_Ground.obj`, `SM_Home_Ground.obj` | Direct OBJ measurement: shell 40 v / 10 f, x −520..520.04, y −520..520.01, z −721..721; grounds 24 v / 6 f, ±4000, z −11..11 and −10..10 (mtime 2026-09-29 10:25) |
| `Research/tower_home_shell_plan_2026-09-29.md` | Shell spec §5.1/§5.2 (`Tower ground 8000×8000×22 top −22`, Home ground `8000×8000×20 top −4`), §3.1 Home enclosure, §6 bake ordering |
| `Research/tower_tank_route_2026-10-04.md` | Cap-hazard derivation §2.4, catwalk/route §2.1–§2.3, acceptance `ceiling_coverage()` §6.5, harness bugs |
| `Research/art_pass_tower_2026-09-30.md` | Rename table (spec meshes → shipped meshes), landed assets, 0 missing `/Game/Art` refs at the time |
| `Research/art_pass_tower_v2_2026-09-30.md` | `MODE=EDITOR` scripts authored but unrun; WorldGridMaterial cause (OBJ `usemtl` names unresolved); `set_material(0, mat)` is the working route |
| `Research/art_home_v2_2026-09-30.md` | Home material chain complete: 19 meshes resolve to `/Game/Art/LevelMats`, 0 WorldGridMaterial |
| `_staging/build/build_home_umap.py` (header) | Home zone set re-measured 27.09: H0–H7, 18 meshes, 4722 quads, ceiling 250, roof 270, floor 100% |
| `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` (~488–498) | Home per-zone content spec (what each zone should contain) |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | `InitCapsuleSize(34.0f, 82.0f)` → 164 cm capsule, radius 34; `JumpZVelocity 480` → 117.55 cm apex (spec §2.3) |
| `_staging/roadmap/w17_materials_receipt.md` | Residuals `affected_mismatch=3`, `affected_engine=6` (Tower kit-prop slots on `/Engine/`), both owner-gated |
| `_staging/roadmap/w18/w18_run.ps1` | The stage-runner pattern this plan's runner must copy (§6.1) |
| `Content/Art/**` listing + asset-existence checks (this session) | `Content/Art/Tower` = 29 `.uasset`; `Content/Art/Home` = 19; every planned PH asset checked by name — barrels, gate, barriers, rollershutter, crane, container, pipes, airduct, propane, sconces, wall lamp, fern, nettle, dry branches all **exist** |
| Map files (measured this session) | `L_TowerNight.umap` **246 340 B**, `L_HomeDawn.umap` **201 263 B**, both mtime **2026-12-06 19:58** (5.9 migration resave) |

**Census inventory on disk** (so the next lane does not go looking):
`_staging/park_census.json`, `_staging/w13_park_census.json`, `_staging/w18_census_control.json`,
`_staging/w18_family_census.json`, `_staging/w18_ps0_census.json`, `_staging/w32_lamp_census.json`,
`_staging/w32_ps0_census.json`, `_staging/w37_census.json`, `_staging/w160_census.json`,
`_staging/w206_census.json`, `_staging/w212_census.json`, `_staging/w17_census_parse.json`,
`_staging/ladder_census_all_levels.json`, `_staging/light_census.json`,
`_staging/w6_home_census.json`, `_staging/w42_tower_rot_census.json`, plus
`_staging/homecol_{api,apply,final,final2,final4,fix,fix5,nav,pie,probe3,truth}.json`.
**Tower/Home-relevant:** `ladder_census_all_levels.json`, `w42_tower_rot_census.json`,
`w6_home_census.json`, `homecol_final4.json`, `homecol_truth.json`. Everything else is park,
factory, audio, or unrelated.

---

## 2. The Tower plan of record, parsed

Source: `Research/level_tower_spec_2026-09-27.md` §3 (geometry, 38 rows, lines 284–471) and §3.2
(everything else, 100 rows, lines 472–836). Parsed this session with a Python split on
`dict(name=`, keeping `cls`, `mesh`, `tag`:

| Class | Rows | | Class | Rows |
|---|---|---|---|---|
| `StaticMeshActor` | **82** | | `TargetPoint` | 8 |
| `PointLight` | 8 | | `LadderVolume` | 6 |
| `SpotLight` | 2 | | `NavLinkProxy` | 6 |
| `DirectionalLight` | 1 | | `TriggerBox` | 12 |
| `SkyLight` | 1 | | `ReverbVolume` | 5 |
| `ExponentialHeightFog` | 1 | | `PlayerStart` | 1 |
| `LocalFogVolume` | 1 | | `BP_Threat` | 1 |
| `PostProcessVolume` | 1 | | `NavMeshBoundsVolume` | 1 |
| `RecastNavMesh` | 1 | | **TOTAL** | **138** |

The 82 SM rows reference **35 distinct mesh paths**. §3.3's own notes, quoted because they are
the plan's own arithmetic: *"§3 is geometry only; §3.2 is everything else"*; *"A build agent who
reads only §3 will build a level with no lights at all"*; and the fold rule — 18 `flange_ring`
+ 14 `rust_lump` are budget entries, not actor rows, and folding them gives the expected
Outliner total **106**. §4.3 budgets **20 authored meshes**, the 20th being three
`TankGraffitiDecal_01..03` decals carrying the 1979–1991 work-ticket lore.

---

## 3. Tower measured state (2026-10-17, 5.8-era) and gap table

### 3.1 All-actor class census — planned vs live

`_staging/ladder_census_all_levels.json` → `L_TowerNight` (names only; class inferred from the
actor-name prefix; `count: 108`, `verdict: OK`). The SM count is corroborated by
`_staging/w42_tower_rot_census.json` (77 label/mesh rows).

| Class | Plan | Live 2026-10-17 | Delta |
|---|---:|---:|---|
| `StaticMeshActor` | 82 | **77** | −5 |
| `PointLight` | 8 | 8 | 0 |
| `SpotLight` | 2 | 2 | 0 |
| `DirectionalLight` | 1 | 1 | 0 |
| `SkyLight` | 1 | 1 | 0 |
| `ExponentialHeightFog` | 1 | 1 | 0 |
| `LocalFogVolume` | 1 | 1 | 0 |
| `PostProcessVolume` | 1 | 1 | 0 |
| `NavMeshBoundsVolume` | 1 | 1 | 0 |
| `RecastNavMesh` | 1 | 1 | 0 |
| `PlayerStart` | 1 | **2** | +1 (the second start placed after the GameMode rejected `PlayerStart_0`, AGENTS §4) |
| `BP_Threat` | 1 | 1 | 0 |
| `TargetPoint` | 8 | 8 | 0 |
| `LadderVolume` | 6 | **0** | **−6** |
| `NavLinkProxy` | 6 | **0** | **−6** |
| `TriggerBox` (11 voice + 1 exit) | 12 | **0** | **−12** |
| `ReverbVolume` | 5 | 0 `ReverbVolume`, **3 `AudioVolume`** (`AudioVolume_0..2`, default names) | class changed + 2 short |
| **TOTAL** | **138** | **108** | **−30** |

Reading: the 30-actor deficit is **26 functional volumes + 5 SM − 1 extra PlayerStart**. The
level lost/never gained the gameplay and audio furniture (ladder volumes, voice/exit triggers,
nav links, 2 reverb zones), not "61 props". **These are not art deliverables** — route them to
the gameplay/audio lanes (D6). Also note the Tower's three `AudioVolume`s still carry default
names; the probe must map them to zones.

### 3.2 SM gap table — planned row family → live state → probe → route → acceptance

**Join method (state it in every re-count):** by mesh basename plus the documented rename table
(`Research/art_pass_tower_2026-09-30.md` §4). This is a **desk join, not an Outliner match** —
0 planned labels match live labels verbatim. The probe stage redoes the join from the live world.

**Present, delta 0 (39 of 82 rows):** `Ladder_Caged` 6 → `SM_TowerLadder` 6; `wooden_ladder` 1 →
1; `ShaftFrame` 4 → `SM_TowerShaft` 1 (rename, modules merged); `DeckPlate_Grating` 3 →
`SM_TowerDecks` 1 (rename, merged); `ServiceSlot` 3 → `SM_TowerServiceSlot` 4 (+1); `FloorSlab`
1 → `SM_Tower_Ground` 1 (rename); `DryingShopWindow_Frame` 1 → `SM_TowerWindow` 1 (+ live-only
`SM_TowerWindow_Glass`); `Tower_Bridge` → `SM_TowerBridge` 1; `LampRoom` →
`SM_TowerLampRoom_Glass` 1; `Plinth` 1; `RoofDeck` → `SM_TowerRoofDeck` 1; `Tank` 1; `VentCap`
1; `WindowGlowPlane` 1; `valve_handwheel` 3 → `SM_Tower_ValveWheel` 3; `Winch` 1 (as
`SM_Tower_Winch`); `modular_industrial_pipes_01` 3. Partial stock counted in the 39: sconce 3 of
7, airduct 1 of 3, propane 1 of 3, wall lamp 1 of 3.

**Gap table — 43 rows with no live counterpart:**

| # | Planned rows | Qty | Live state (census key) | Probe must measure before authoring | Authoring route (asset exists?) | Acceptance |
|---|---|---:|---|---|---|---|
| T1 | `Yard_Ground` | 1 | **MISSING.** No Yard actor; live actor origins span x −540..540, y −440..440 while the plan puts the yard at x ≈ −1500 (`w42` rows) | P1: confirm no actor at the yard location; P2: ground top datum | Reuse `SM_Ground_Park_Geo` (plan's own choice) or a ground plane; new art-pass script | Render from the gate; yard reads as exterior |
| T2 | `Yard_Gate_Iron` | 1 | **MISSING** | P1 | `SM_large_iron_gate` exists (`Content/Art/PH_Props`) | Render; gate visible from Z0/Z6 |
| T3 | `SM_concrete_road_barrier` | 5 | **MISSING** | P1 | `SM_concrete_road_barrier` and `SM_FacAAA_concrete_road_barrier_02` both exist | Count = 5; render |
| T4 | `Yard_Door_Rollershutter` | 1 | **MISSING** | P1 | `SM_rollershutter_door` / `SM_FacAAA_rollershutter_window_01` exist | Render; opening reads 300×240 |
| T5 | `SM_industrial_caged_sconce` | 4 short (7 vs 3) | **PARTIAL** — `w42`: 3× `SM_industrial_caged_sconce` | P1: locate the 3 live; P2: wall mount heights | Asset exists | Count = 7; lit render |
| T6 | `SM_modular_airduct_rectangular_01` | 2 short (3 vs 1) | **PARTIAL** — 1 live | P1 | Asset exists | Count = 3 |
| T7 | `SM_propane_tank` | 2 short (3 vs 1) | **PARTIAL** — 1 live | P1 | Asset exists | Count = 3 |
| T8 | `SM_industrial_wall_lamp` | 2 short (3 vs 1) | **PARTIAL** — 1 live | P1 | Asset exists | Count = 3 |
| T9 | `SM_Barrel_01` | 5 | **MISSING** | P1; P2: floor datum per deck | `SM_Barrel_01`, `SM_FacAAA_Barrel_02` exist | Count = 5 |
| T10 | `SM_modular_pipes` | 4 | **MISSING** | P1 | Asset exists | Count = 4 |
| T11 | `SM_industrial_pastic_container` | 2 | **MISSING** | P1 | Asset exists | Count = 2 |
| T12 | `SM_overhead_crane` | 2 | **MISSING** | P1; P2: ceiling/roof height at the crane bays | Asset exists | Count = 2; render (reads as industrial) |
| T13 | `SM_fern_02` | 2 | **MISSING** | P1 | Asset exists | Count = 2 |
| T14 | `SM_nettle_plant` | 2 | **MISSING** | P1 | Asset exists | Count = 2 |
| T15 | `SM_dry_branches_medium_01` | 1 | **MISSING** | P1 | Asset exists | Count = 1 |
| T16 | `SM_drip_catcher_pan` | 1 | **MISSING, asset absent** — no `SM_drip_catcher_pan.uasset` anywhere under `Content/Art` (checked this session) | P2: measure the drip line under the tank | Author via `_staging/geo/gen_*.py` OBJ route, or substitute a pan, or drop (D3) | Mesh exists + placed, or owner cut |
| T17 | `SM_Tower_DeckPlate_Solid` | 2 | **UNRESOLVED** — no literal asset; no basename counterpart; role may be merged into `SM_TowerDecks` / `SM_Tower_Ground` | P2: `get_bounds` + face census of `SM_TowerDecks`, `SM_Tower_Ground`; Z0 floor datum | If truly absent: author the solid plate (the plan's roof slab / Z4 tank base plate) | Z0 roof at 270 and Z4 base at 1599.33 are measurable datums; the count resolves either way |
| T18 | `SM_modular_factory_facade` | 4 | **MISSING as actors; role-covered** by `SM_Tower_ShaftShell_V2` + `SM_TowerPumpHall` | P2: shell coverage rays (§5) | None unless the render gate says the shell reads wrong | Render; no sky through the Z0 walls |

**Never delete live-only content.** The live Tower carries families the plan never lists:
the Tower prop set (`SM_Tower_Gauge` ×2, `SM_Tower_Insulator` ×2, `SM_Tower_ConduitRun` ×2,
`SM_Tower_CableDrum` ×2, `SM_Tower_CableTray` ×2, `SM_Tower_SignPlate`, `SM_Tower_ServicesBracket`
×8, `SM_Tower_VentLouvre`, `SM_Tower_AntennaMast`, `SM_TowerFinial`, `SM_TowerPumpHall`) and a
13-mesh `SM_FacAAA_*` dressing kit (~19 actors: compressor, crates, utility boxes, cables, drill
press, fire escape, hand truck, hanging lamp, pipe lamp, power tool chest, cart, shelves, wooden
crate). These are post-spec dressing and the level's current look; the art pass adds, it does
not re-plan from zero.

### 3.3 Mesh asset parity (35 planned paths, checked against `Content/Art` this session)

- **23 literal present.**
- **10 satisfied by documented rename/merge:** `SM_Tower_FloorSlab`→`SM_Tower_Ground`,
  `SM_Tower_ShaftFrame`→`SM_TowerShaft`, `SM_Tower_DeckPlate_Grating`→`SM_TowerDecks`,
  `SM_Tower_Ladder_Caged`→`SM_TowerLadder`, `SM_Tower_LampRoom`→`SM_TowerLampRoom_Glass`,
  `SM_DryingShopWindow_Frame`→`SM_TowerWindow`, `SM_Tower_RoofDeck`→`SM_TowerRoofDeck`,
  `SM_Tower_Bridge`→`SM_TowerBridge`, `SM_Tower_ServiceSlot`→`SM_TowerServiceSlot`,
  `SM_valve_handwheel`→`SM_Tower_ValveWheel`.
- **1 absent:** `SM_drip_catcher_pan` (T16).
- **1 unresolved:** `SM_Tower_DeckPlate_Solid` (T17).
- **3 decal meshes never authored and never in the actor table:** `TankGraffitiDecal_01..03`
  (§4.3 mesh 20; 0 assets, 0 actors — owner decision D5).
- The 32 fold-props (18 `flange_ring`, 14 `rust_lump`) have **no assets and no actor rows**;
  whether they were folded into the authored parent meshes is **UNVERIFIED**.

---

## 4. Home measured state and gap

### 4.1 Zone set and envelope — done

Evidence, in order of strength:

1. `_staging/build/build_home_umap.py` header, re-measured 27.09 from the regenerated
   `SM_Home*.obj`: *"gen_home.py has since been rebuilt and every zone exists. 18 files, 4722
   quads, 9444 triangles"* — zone table H0 courtyard 14.0×11.0 m + well + 3 boundary walls;
   H1 vestibule 3.2×2.6 with a 7-tread flight at 40.96° in a 116×144 well; H2 corridor 7.0×1.8;
   H3 kitchen 3.2×3.0; H4 main 5.4×4.6; H5 bedroom 3.8×3.4; H6 alcove 2.4×1.6 + 240×168 link;
   H7 bathroom 1.8×1.6. 15 openings verified; ceiling 250 (230 in H6); roof underside 270;
   floor coverage 100%.
2. `_staging/w6_home_census.json`: **50 actors, 19 StaticMeshActors**, including `Home_Walls`,
   `Home_Ceiling`, `Home_Roof`, `Home_Floor`, `Home_Courtyard`, `SM_Home_Ground`.
3. `_staging/homecol_final4.json`: `home.on_mesh = 418/441` at `z_min 0.0`, against a
   `441/441` park control; `level_saved: true`. `SM_Home_Walls` box origin `[780.2,-240.2,121.5]`
   extent `[806.4,426.4,128.5]` (top z 250, matching the header's ceiling).
4. `Research/tower_home_shell_plan_2026-09-29.md` §3.1/§5.2: the house is properly enclosed and
   floats; no ground mesh was the only gap, and the ground now exists.

**Verdict: Home's "zone set" claim in `docs_1_outcomes.md` is stale. Do not rebuild zones; do not
re-blockout.**

### 4.2 Furnishing gap (spec prose → live actors)

Spec source: `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` (~488–498).

| Zone | Spec content | Live (`w6_home_census.json`) | Gap | Probe | Route | Acceptance |
|---|---|---|---|---|---|---|
| H0 courtyard | boundary walls, well | `Home_Courtyard`, `Home_Walls`, `Home_Well` | none | P4 | — | — |
| H1 vestibule | door, peephole, letterbox, chest, work-order papers 1979–1991, utility cover, coat on hook | `Home_Door_Entry`, `Home_Door_Inner`, `Home_Chest` | peephole, letterbox, papers, utility cover, coat + hook (5) | P4 zone map; P6 render | small meshes or material/decal detail; art-pass script | Render legible at door |
| H2 corridor | panelling, molding, wallpaper, radiator, skirting | `Home_Radiator` (+ `Home_Walls`) | surface treatment, **not actors** (4) | P4 | material lane | Render |
| H3 kitchen | units/table, enamel, plastic, tile splashback, linoleum, mould | `Home_Stove`, `Home_Table` (which zone each belongs to is **UNVERIFIED** — labels carry no zone id) | kitchen units/sink; surfaces | P4: map props to zones by nearest AudioVolume/TP | `gen_home.py` / art-pass | Render |
| H4 main room | wallpaper, wooden floor, sofa/armchairs, curtains every window, dried flowers, fern, geranium | `Home_Floor`; curtains only `Home_Curtain_H6` (H6) | sofa, armchairs, dried flowers, fern, geranium | P4 | `SM_fern_02` exists; geranium asset **UNVERIFIED** | Render |
| H5 bedroom | bed, chest, dresser papers, geranium | `Home_Bed`, `Home_Chest` | dresser + papers, geranium | P4 | art-pass | Render |
| H6 alcove | window frame, glass, curtains, radiator | `Home_WindowFrames`, `Home_Glass`, `Home_Curtain_H6`, `Home_Radiator` | none (4/4) | — | — | — |
| H7 bathroom | ceramic tile, enamel basin, rusty can | none | basin, rusty can (+ tile material) | P4 | `gen_home.py` | Render |

### 4.3 Audio zones

Live `_staging/w6_home_census.json`: 5 `AudioVolume` actors `HZ_H0_Courtyard`,
`HZ_H2_Corridor`, `HZ_H4_MainRoom`, `HZ_H5_Bedroom`, `HZ_H7_Bathroom`.
**Missing: H1 (vestibule), H3 (kitchen), H6 (alcove).** Data-only fix (W6), but verify in the
probe that the naming convention is the live one and that each volume still carries the sibling
settings. Lights and TargetPoints are complete (8 and 8, incl. `Lamp_Vestibule`, `Lamp_Kitchen`,
`TP_Stairwell`).

---

## 5. Enclosing shells — measured state, the cap defect, the smallest enclosure

### 5.1 What exists today (measured)

| Piece | Measurement | Source |
|---|---|---|
| `SM_Tower_ShaftShell_V2` actor | loc `(0,0,991)`, scale `(1,1,1)` | `_staging/w42_tower_rot_census.json` |
| V1 shell OBJ (the only shell OBJ on disk) | 40 verts / 10 faces; x −520..520.04, y −520..520.01, z −721..721 → world z 270..1712 at actor z 991; **no hole** | direct OBJ read this session, `_staging/geo/out/SM_Tower_ShaftShell.obj` (mtime 2026-09-29 10:25) |
| Shell generated geometry (report) | cap plate z **1692..1712**; open bottom at z **270**; 9/11 up-rays escape without the lid, **0/11 with it**; 0 duplicate/degenerate faces | `_staging/geo/gen_level_shells_report.json` (2026-09-29T05:25:46Z) |
| Tower ground | actor `(0,0,-33)`; OBJ ±4000, z −11..11 → top **−22** | `w42` + OBJ read; matches shell plan §5.1 |
| Home ground | actor `(400,0,-14)`; OBJ ±4000, z −10..10 → top **−4** | `w6` + OBJ read; matches shell plan §5.2 |
| Home envelope | walls/ceiling 250/roof 270/floor 100%; `home.on_mesh 418/441` | `build_home_umap.py` header; `homecol_final4.json` |
| Pump hall | closed on 8/8 bearings (the shaft was the only void) | shell plan §2.1 |

**Conclusion:** the Tower reads enclosed from inside the shaft (walls + cap) and the Home house
is already enclosed. P1-8's shell item is **built, not missing** — it needs one defect fixed and
a 5.9 re-measurement, not new shells.

### 5.2 The cap defect (Z4 → Z5)

- Z4 deck at **1599.33** (`Research/tower_tank_route_2026-10-04.md` §2.1); cap underside at
  **1692** → headroom **≈ 92.7 cm**, below the **164 cm** player capsule
  (`GNCharacter.cpp` `InitCapsuleSize(34, 82)`) and the **196 cm** nav agent (AGENTS §2.4; config
  not re-read this session — verify in P3).
- The climb chain is Z4 1600 → tank floor 1720 via the `Ladder_4_Z4toZ5` placement
  (spec §2.2/§2.3: 410 cm gap, "the mandatory ladder"), i.e. the ladder **passes through the cap
  slab 1692–1712**.
- Recorded `UNVERIFIED` for V2 in `tower_tank_route_2026-10-04.md` §2.4/§6.5 — and the file
  warns of two harness bugs: **do not measure the V1 OBJ when the map references V2**, and **do
  not use bounding-box fill** (it under-reports holes). `SM_Tower_ShaftShell_V2` has **no OBJ on
  disk**; its hole state is unknown until the editor measures the live asset.

### 5.3 The smallest shell that makes the level read enclosed

- **Tower:** the existing V2 shell **is** the smallest enclosure (interior 1000×1000, wall 20,
  outer 1040×1040, z 270–1712, sitting on the Z0 roof slab at 270). The smallest **change** is a
  **hatch cut in the cap over the ladder footprint** (e.g. 120×120 cm at the `Ladder_4` x,y), not
  removing the cap and not a new shell. Removing the cap restores the climb but opens the top to
  sky at Z4 — it trades one defect for the enclosure the shell was built for. If the yard is
  built (D2), the yard is open-air **by design** and needs no shell; the gate + barriers are its
  enclosure.
- **Home:** nothing. The house envelope plus ground are complete; the stairwell "open to sky"
  is authored, not a gap.
- **Nav cost:** shell walls sit outside the walkable footprint in principle, but "outside" is a
  claim the bake must prove, not a property to assume. Ground planes **are** navmesh events
  (shell plan §6: Home coverage went 18.1% → ~100% because of the ground). The hatch is overhead
  geometry and should be nav-neutral, but it is above the Z4 deck where the player walks — the
  bake must confirm the deck stays walkable under it.

### 5.4 The bake rule (non-negotiable)

**Any geometry change in §6 invalidates the navmesh.** `bForceRebuildOnLoad=True` currently
forces a re-bake on load, but a forced rebuild is not a verified bake. Order:

1. all ground/shell/prop writes finish;
2. **one** explicit bake (the `RebuildAll building NavData … agent radius 44.0` line must appear
   in the stage log);
3. a **fresh census** (probe P1/P3/P4 re-run against the saved world);
4. renders (P6) — before and after;
5. only then is the map "fresh saved" in the P1-8 acceptance sense.

Do not bake between write stages; do not save a map without the census that certifies it.

---

## 6. Stage plan for ONE later editor lane

### 6.1 Harness — copy the w18 runner pattern

New runner, owned by the executing lane: `_staging\roadmap\p1_8\p1_8_run.ps1`, modelled on
`_staging\roadmap\w18\w18_run.ps1`. Its pattern, as built there:

- a stage table (script, tag, pass-marker regex, timeout, rhi/mcp flags, route `exec|file`, env);
- **refuses to start when any editor is alive** (`Get-Process UnrealEditor,UnrealEditor-Cmd`
  non-zero → exit **2**), and refuses while UBT holds the Live Coding mutex;
- re-arms `Saved/Autosaves/PackageRestoreData.json` to `RestoreEnabled=false` in **UTF-16**
  before launch (it re-writes itself on every editor start);
- launches `UnrealEditor-Cmd.exe E:\GNight\NightWithGrandpa.uproject -ExecutePythonScript=<stage>
  -unattended -nopause -nosplash -log -NoLiveCoding -ForceEnablePython -abslog=<log>`;
- uses the custom `-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,
  InstalledLocal)` graph — the IPv6-loopback/Zen path is dead on this host;
- after the pass marker: kill → prove `alive=0` → **copy** the log with a bounded retry and count
  from the copy (the engine holds `-abslog` open until fully dead);
- exit codes **0 PASS / 1 FAIL / 2 REFUSED / 3 UNVERIFIED**.

Every probe script must `load_level` explicitly and assert the map name **three ways**
(`get_current_level()`, the engine's `LogPlayLevel … UEDPIE_0_<Name>` copy line, and a literal
`World->GetMapName()` print) — `EditorStartupMap` is the park (AGENTS §3 trap 7). Load **once**
per process; do not swap worlds inside one editor session (`homecol_pie.py` memory-leak
receipt). Every JSON artefact carries `"map_name_assert"`. `find_actors(name=…)` filters on
**label**, not actor name — enumerate labels **and** `get_name()` (as `w6_home_census.json` does).

### 6.2 Probe stages (read-only — no save)

| Stage | Script (new) | Does | Pass marker | Artefact | Timeout |
|---|---|---|---|---|---|
| **P0** | `p0_preflight.ps1` (no editor) | record map mtimes/sha256, `git status --short Content/GrandpaNight/Maps`, editor process count = 0, back up `L_TowerNight.umap` + `L_HomeDawn.umap` to `p1_8/backup/` | `PREFLIGHT OK editors=0 maps=2` | `p0.json` + backups | 2 min |
| **P1** | `p1_tower_census.py` | load `L_TowerNight`; enumerate **all** actors (class, label, name, loc, rot, scale, mesh path); embed the 138-row spec table and redo the join in-script; write JSON | `TOWER_CENSUS OK actors=<n> sm=<n>` (fail if map assert fails or actors=0) | `census_tower_before.json` | 15 min |
| **P2** | `p2_tower_shell.py` | `get_bounds` of the shell V2 actor (world box), cap underside z, ground top z, Z0 floor datum (bounds/ray of `SM_TowerDecks` + `SM_Tower_Ground`); downward ray raster at z 1700 over the shaft AABB; opening test over the `Ladder_4` footprint; **coverage verdict per `tower_tank_route` §6.5**; prove the ray instrument with a known-hit control | `TOWER_SHELL OK cap=<z0..z1> opening=<cm2>` | `tower_shell.json` + `ceiling_coverage` | 20 min |
| **P3** | `p3_tower_nav.py` | navmesh bounds, bake line, `project_point_to_navigation` on a grid per deck with an **explicit query extent** (never the `(0,0,0)` default — AGENTS §3 trap 6); record `ISLANDS` only as non-gating; log the supported agent values in effect | `TOWER_NAV OK onmesh=<n>/<m>` | `tower_nav.json` | 15 min |
| **P4** | `p4_home_census.py` | load `L_HomeDawn`; all actors; map each SM/prop to the nearest H-zone AudioVolume/TP; verify 5 reverb volumes and the missing H1/H3/H6; ground top | `HOME_CENSUS OK actors=50 zones=8` | `census_home_before.json` | 10 min |
| **P5** | `p5_home_shell.py` | ground top z; 8 horizontal bearings from the H4 centre at z 150; 11 up-rays; glass presence; instrument control | `HOME_SHELL OK escapes=0` | `home_shell.json` | 15 min |
| **P6** | `p6_render_baseline.py` | captures: Tower Z0 pump hall, Z1, Z2, Z4 under the cap, Z6 roof, exterior 3/4; Home courtyard, H1, H2, H4, H7. `CaptureViewport` with **all six** `annotations` keys (contract 3) | `RENDERS OK n=11` | `p1_8/shots/before/*.png` | 20 min |
| **P7** | `p7_slots.py` | run the existing `slot_dump.py` read-only; record `affected_mismatch=3`, `affected_engine=6` and the six named Tower kit meshes | `SLOTS OK mismatch=3 engine=6` | `slots_before.json` | 20 min |

**Hard stop after P0–P7:** the orchestrator reads the JSONs and the PNGs, closes the delta tables
in this file with the *measured* numbers, and gets D1–D4 answered. **No write stage starts on an
unread probe.**

### 6.3 Write stages (one editor lane; in this order; save only in W7)

| Stage | If | Does | Route (script/asset) | Pass/acceptance | Timeout |
|---|---|---|---|---|---|
| **W1** | D1 = hatch, and P2 confirms the cap blocks the ladder | author the cap hatch; import per the OBJ contract (spec §4.4); replace the shell mesh or add `SM_Tower_CapHatch`; do not move the actor | `_staging\geo\gen_level_shells.py` + new `--cap-hatch`; OBJ import | Hatch opening covers the `Ladder_4` footprint; headroom over the deck ≥ 200 cm on the raster | 25 min |
| **W2** | D2 = build the yard | yard ground, gate, 3–5 barriers, rollershutter; positions from the spec's paste-able rows | new `_staging\build\art_pass_tower_p1_8.py`, `MODE=EDITOR`, patterned on `art_pass_tower_v2.py` (its MODE=EDITOR path was authored and never run) | Counts per T1–T4; render from the gate; nav unchanged inside the shaft | 30 min |
| **W3** | always | Tower dressing: barrels 5, pipes 4, containers 2, crane 2, dry branches 1, fern 2, nettle 2, sconces +4, airduct +2, propane +2, wall lamp +2 | same art-pass script, table-driven; every row = mesh + transform + material; `set_material(0, mat)` explicitly (OBJ `usemtl` names do not resolve on import — the checkerboard cause) | Counts per T5–T15 = plan; render of each dressed deck | 30 min |
| **W4** | D3 resolved | drip pan: author via generator, or substitute, or drop | `_staging\geo\gen_*.py` (OBJ) + import | T16 closed as built or cut | 15 min |
| **W5** | D4 = furnishing in scope | Home furnishing wave: plants/dried flowers (fern/nettle assets exist), sofa/armchairs, dresser, kitchen units, basin/can; small meshes only where the render gate needs geometry; **materials stay with the material lane** | extend `build_home_umap.py`'s `spawn_sma(...)` table or new `art_pass_home_p1_8.py` | Per-zone render; counts listed in `p1_8_home_gap.md` (new, owned by the lane) | 30 min |
| **W6** | always (cheap) | 3 Home reverb volumes: `HZ_H1_Vestibule`, `HZ_H3_Kitchen`, `HZ_H6_Alcove`, same settings as siblings | data-only Python stage | P4 re-read: 8/8 zones | 10 min |
| **W7** | after ALL geometry | **one** bake (assert the `RebuildAll building NavData … agent radius 44.0` line), **save** both maps (`save_return=true`), re-run P1/P3/P4 inline after the save, capture `shots/after/` | runner + probe scripts re-run | Census deltas match the plan; map mtime > run start; renders produced | 40 min |

Notes for the writer lanes:

- **No C++ is expected.** If a climb verb or trigger wiring is pulled in, that is a different
  lane: kill → **UBT build** → relaunch (AGENTS §2.3), and build-green gates the editor.
- The Tower's missing `LadderVolume`/`TriggerBox`/`NavLinkProxy` set (D6) is **gameplay/audio**,
  not art. Do not improvise them inside an art pass.
- Every placed actor must end in the census with its label; no anonymous `StaticMeshActor_N`.
- The `w17` materials residuals (`affected_mismatch=3` on `StaticMeshActor_37/55/56`,
  `affected_engine=6` on six PH kit slots) are **look decisions reserved to the owner**; do not
  clear overrides or narrow the gate to make a number green.

### 6.4 Acceptance for closing P1-8 (the roadmap's "census + fresh saved map + render")

1. **Fresh 5.9 census JSONs** — `census_tower_after.json`, `census_home_after.json` (and
   `tower_nav.json`) written after the last write, each with `map_name_assert` and a timestamp.
2. **Fresh saved maps** — `L_TowerNight.umap` / `L_HomeDawn.umap` mtime later than the run
   start, `save_return=true` logged, and `git status` showing them modified (the orchestrator
   commits; the lane does not).
3. **Renders** — `shots/after/*.png` read with the native `Read` tool and judged on the three
   questions: *does it render / can the player leave / can the player read it*. Record the
   verdicts with image paths.
4. **Delta table closed** — every T-row is either placed (count from the fresh census) or
   formally cut by the owner in writing (D1–D5). The Home rows likewise.

---

## 7. Owner decisions required (numbered, so they can be answered in one line each)

- **D1 — Tower cap.** Hatch the cap over the Z4→Z5 ladder (recommended), open the cap (loses the
  Z4 ceiling), or leave the climb blocked and cut the Z5–Z6 route from scope. The cap as it
  stands is 92.7 cm above the Z4 deck and the ladder passes through it.
- **D2 — Tower yard.** Build the exterior approach (T1–T4: ground, gate, 5 barriers,
  rollershutter) or formally cut it. The plan has it as the phase-3 entry visible from Z6; the
  live level has no yard at all.
- **D3 — Drip pan (T16).** Author `SM_drip_catcher_pan`, substitute an existing pan, or drop.
  The asset does not exist; this is the only gap that needs new mesh authoring.
- **D4 — Home furnishing.** Is furnishing in P1-8, or does P1-8 close on the zone set alone
  (already done)? If in, the list is §4.2's Gap column and W5; materials are a separate lane.
- **D5 — Decals and fold-props.** The 3 `TankGraffitiDecal_01..03` (lore payload) and the 32
  flange/rust fold-props: author, substitute, or cut.
- **D6 — Tower functional volumes.** The 6 ladder volumes, 12 voice/exit TriggerBoxes, 6
  NavLinkProxy and 2 reverb zones are absent. Route them to the gameplay/audio lanes or accept
  the Tower as art-only for now. (16 Tower TTS lines depend on the TriggerBoxes — spec §1.4.)
- **D7 — Materials residuals** (`affected_mismatch=3`, `affected_engine=6`): still the owner's,
  unchanged by this plan.

---

## 8. UNVERIFIED register

1. **Everything census-side is 5.8-era.** Both maps were re-saved on 2026-12-06 19:58 (5.9
   migration); the Oct 17 censuses predate that save. The probe stages exist for this reason.
2. **`SM_Tower_ShaftShell_V2`'s actual geometry.** There is no V2 OBJ on disk; the V1 OBJ is
   solid (40 v / 10 f) and cannot certify V2. The map references V2. Measure the live asset.
3. **`SM_Tower_DeckPlate_Solid`'s role/merge** and the **Z0 floor datum**: the live
   `SM_Tower_Ground` top is −22 while the spec's Z0 slab top is 0; whether `SM_TowerDecks`
   carries the Z0 slab is unknown.
4. **Home navmesh coverage** 418/441 and `adjacency_links: 0` are 5.8-era, and the island count
   is an artefact of the broken adjacency instrument (`homecol_truth.json`), not a finding.
5. **Nav agent values** 44/196 are documented in AGENTS §2.4 (`Config\DefaultEngine.ini:977`);
   the config was not re-read this session — verify in P3.
6. **Home prop-to-zone mapping** (`Home_Table`, `Home_Stove`, etc.) — labels carry no zone id;
   P4 must map them.
7. **`geranium` asset** — no asset name checked; if absent, author or substitute.
8. **The 32 fold-props** (flange/rust): no assets and no actor rows; whether they were folded
   into the parent meshes is unverified.
9. **w17 material residuals** (`affected_mismatch=3`, `affected_engine=6`) are read from the
   receipt, not re-measured; P7 re-reads them.
10. **Live-only dressing** (FacAAA kit, Tower prop family) is dated to the same Oct 17 census;
    its 5.9 state is unverified.

---

## 9. What the executing lane must not do

- **Do not mass-place 82 actors to hit a count.** The plan's own expected total is 106 after
  folding; the live level is 108. The gap is *roles*, not a quota.
- **Do not rebuild the Home zones and do not delete live-only dressing.** Both are refuted
  premises; this plan adds.
- **Do not save a map from a probe.** Probes are read-only; only W7 saves.
- **Do not bake between write stages.** One bake after all geometry, then the census, then the
  renders.
- **Do not report a zero without proving the instrument** (ray/raster stages carry a known-hit
  control; a zero from a broken tool is not a result — AGENTS §2.4/§3).
- **Do not commit or push.** The orchestrator owns git.
- **Do not trust a label join over the live world.** The 39/43 split in §3.2 is a desk result;
  P1 re-derives it and its numbers replace these the moment they disagree.
