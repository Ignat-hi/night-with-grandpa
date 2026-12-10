# w23 — P1-8 executable editor-stage recipe

**Lane:** `w23-p1-8-plan`, READ-ONLY. Date **2026-12-10**. HEAD **475c8bf**, branch `main`.
**This document replaces the discovery half of `_staging/roadmap/p1_8_level_plan.md` §6.** It does
not supersede that file's verdict, gap table or owner decisions — it turns them into stages a
single editor lane can execute without re-deriving anything.
**Rule of this document:** every number is **MEASURED** on disk in this session unless labelled
**INHERITED**. Anything that needs the live editor is **UNVERIFIED** and has a named probe stage.
**No editor, no UBT and no MCP was run to produce it.** No map, asset, config or source file was
touched.

---

## 0. Premise corrections — read this before executing anything

Five of the eight items below would burn a stage if discovered mid-wave.

### C1 — "43 SM rows missing materials" conflates ACTORS with MATERIALS
`43` is the **sum of the delta column** over T1–T18 (`_staging/roadmap/p1_8_level_plan.md:190-207`):
1+1+5+1+4+2+2+2+5+4+2+2+2+2+1+1+2+4 = **43**. Those are **actor placements** (yard ground, gate,
barriers, sconces, ducts, propane, barrels, pipes, containers, cranes, plants), not material rows.
**17 of the 18 families reuse assets that are already on disk and already carry materials** from
the w17 ingest (47 meshes / 69 actor-slots, `_staging/build/ingest_level_materials.py:700`).
Placing them needs **no ASSIGN row at all** — the slots live on the shared mesh asset
(`ingest_level_materials.py:1304-1306`: "Fixing the MESH slot … so the levels need no
override_materials and no re-save").
Only genuinely **new meshes** need table rows. §3 lists them exhaustively; there are at most two
(the drip pan if D3=author, and the cap-hatch shell V3), plus Home furniture if D4=in.

### C2 — Home furnishing is not "place props": most of the props do not exist
Verified this session across `Content/Art/**`: there is **no** sofa, armchair, dresser, basin,
sink, kitchen unit, peephole, letterbox, geranium, dried-flower, coat or paper asset anywhere.
What *does* exist and can be placed is listed in §4.2 (fern, nettle, grass, dry branches, rusty
can, manhole cover, steel shelves, park bench/table set, crates/barrels). So W5 splits:
**W5a place-what-exists**, **W5b author-new-meshes** — and W5b is an owner decision (D4), not an
editor stage. Treating §4.2's Gap column as a shopping list would stall the wave on asset absence.

### C3 — The reverb fix is 3 volumes **+ 3 acoustic assets**, not 3 volumes
Live: 5 Home `AudioVolume`s (H0/H2/H4/H5/H7). Spec: 8 zones with per-zone RT60
(`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:592-605`). On disk there are only **3** Home reverb
effects — `RE_GN_Home_Room`, `RE_GN_Home_Bathroom`, `RE_GN_Home_Courtyard`
(`Content/Audio/Reverb/`). H1=2.0 s, H3=0.50 s and H6=0.35 s have no dedicated asset.
Volumes are a duplication job (§5.4); the RT60 targets are an **audio-lane asset** job, for which
`_staging/build/author_audio_zones.py` already contains the Sabine machinery (its stage 1). W6
therefore ships volumes + a **provisional** reuse, and D5b owns the three new `UReverbEffect`s.

### C4 — "6 LadderVolume" is not spawnable: the class does not exist in UE 5.9
**MEASURED:** `grep -rn "LadderVolume" E:/fortnite/UE_5.9/Engine/Source/` over all `.h`/`.cpp`
returns **0 hits**; `Engine/Source/Runtime/Engine/Classes/GameFramework/` has no ladder header.
`Source/GrandpaNight/` has **no ladder/climb code** either (only the `Ladder_Rung` audio clip and
an unrelated `ExtentLadder` local in `GrandpaNightGameMode.cpp:1666`). The spec's own rows say
`LadderVol_0` (`NavArea_Null`) and `NavLink_L0` — i.e. a generic blocking volume plus a nav link,
not the removed engine class. **D6's ladder arm must be re-scoped before it can be a stage.**
`TriggerBox` (`Engine/Classes/Engine/TriggerBox.h`) and `NavLinkProxy`
(`Runtime/AIModule/Classes/Navigation/NavLinkProxy.h`, class path `/Script/AIModule.NavLinkProxy`)
**do** exist and are spawnable.

### C5 — "One stage saves both maps" (W7) must split into W7T + W7H
The project has already been bitten by swapping worlds inside one editor process:
`_staging/homecol_pie.py:9-14` records `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks
objects and packages"` killing the run that was meant to verify the fix. One map per process.
W7 becomes two launches, each a full bake-or-save + fresh re-census + frames.

### C6 — The hatch footprint must follow the **live** ladder, not the spec
Spec `Ladder_4` sits at `(0,−120,1600)`; the live actor (5.8 census `_staging/w42_tower_rot_census.json`,
re-measured by P1) is `Tower_Ladder_Z4_Z5` at **`(0,0,1600)`**, scale z `0.285714`. The retracted
`SHELL_HOLE` (`_staging/geo/gen_level_shells.py:146`, x −50..50 / y −300..−100) matches **neither**.
Cutting at (0,−120) would miss the ladder and leave the defect in place.

### C7 — New Home meshes can turn a green test red
`Source/GrandpaNight/Tests/GameplayHomeTests.cpp:1559` asserts **exactly 19** `SM_Home_*` assets in
`Content/Art/Home`. A new mesh there with the `SM_Home_` prefix fails that test, which is a
`Source/` edit and therefore **outside an editor lane's ownership**. §4.3 gives the naming route
that avoids it.

### C8 — Stale number alert
`AGENTS.md:928` still says `L_ParkNight` **674 835 B**. **MEASURED this session:** the park is
**597 245 B** on disk *and* at `HEAD:Content/GrandpaNight/Maps/L_ParkNight.umap`; all four maps
equal their HEAD blobs and `git status Content/GrandpaNight/Maps/` is clean. `docs/ROADMAP.md:188`
already carries the current figure; `AGENTS.md:928` is the stale copy. Nothing is wrong with the
park — do not "fix" it.

---

## 1. Live state re-derived from disk (this session)

### 1.1 Map files — MEASURED

| Map | Disk bytes | HEAD blob | `git status` |
|---|---|---|---|
| `L_ParkNight` | 597 245 | 597 245 | clean |
| `L_FactoryNight` | 449 064 | 449 064 | clean |
| `L_TowerNight` | 246 340 | 246 340 | clean |
| `L_HomeDawn` | 201 263 | 201 263 | clean |

All four are the 5.9-migrated saves of 2026-12-06 19:58 (park re-saved 2026-12-09 16:32).
**Any size quoted elsewhere is stale** — a live `.umap` is a moving target
(`GameplayHomeTests.cpp:53-57` says exactly this).

### 1.2 Actor censuses — MEASURED 2026-12-10 (fresh 5.9, `-nullrhi` and RHI stages)

| Map | Actors | StaticMeshActors | Classes seen / notes | Source |
|---|---|---|---|---|
| `L_TowerNight` | **108** | **77** | 8 PointLight, 8 TargetPoint, **3 AudioVolume**, 2 SpotLight, 2 PlayerStart, 1 each DirectionalLight/SkyLight/Fog/**LocalFogVolume** | `_staging/roadmap/w19/level_frames/level_frames_L_TowerNight.json:46-88`; `_staging/roadmap/w19/tower_nav_probe.json` (`actor_count=108`, `StaticMeshActor 77`) |
| `L_HomeDawn` | **51** | **19** | 8 PointLight, 8 TargetPoint, **5 AudioVolume**, 1 each DirectionalLight/SkyAtmosphere/SkyLight/Fog/PostProcessVolume/NavMeshBoundsVolume; `PlayerStart_0` label `PlayerStart_Home` at `(700,400,342)` yaw −142.1 | `_staging/roadmap/w19/level_frames/level_frames_L_HomeDawn.json` (same stage, tag `AFTER`) |
| `L_ParkNight` | **314** | **289** | 11 PointLight, 3 AudioVolume, 2 PlayerStart, 1 TargetPoint, 1 each DirectionalLight/SkyAtmosphere/SkyLight/Fog/NavMeshBoundsVolume | same stage |
| `L_FactoryNight` | **227** | **196** | 11 PointLight, 6 SpotLight, 2 PlayerStart, 2 DirectionalLight, 1 each SkyAtmosphere/SkyLight/Fog/TargetPoint | same stage |

⚠ **The class lists are TOP-10 and do not sum to the actor count.** Home's list sums to 46, not 51 —
5 actors live in classes the list omits (PlayerStart, `BP_Threat_C_0`, NavModifier, RecastNavMesh…).
**Never read a top-10 list as an exhaustive census, and never conclude "no PlayerStart/BP_Threat"
from its absence.** P1/P4 emit the full per-actor list.

### 1.3 What is INHERITED and must be re-measured by P1/P4

- **Every mesh-level join.** The 77 tower SM actors' mesh asset, label, transform and bounds come
  from the **Oct-17 5.8-era** `_staging/w42_tower_rot_census.json` (77 rows). The 5.9 re-save
  changed package internals; actor transforms usually survive but this is an assumption.
- **Home's SM actor locations are useless as anchors.** In the 5.8 census all 19 SM actors sit at
  `[0,0,0]` except `SM_Home_Ground` at `[400,0,−14]` — the house geometry is baked world-space
  into each mesh. P4 must use **`get_actor_bounds()`**, not actor transforms.
- **AudioVolume settings** (Priority, bEnabled, FReverbSettings, brush extents) are **unreadable
  from disk**. P4 dumps them.
- **The live shell actor's mesh asset** is `SM_Tower_ShaftShell_V2` per `w42` (5.8). The 2026-12-10
  frame proves a shell renders; it does not prove which asset. P1 re-reads it.
- **Material slot state** on every mesh — P7 (`slot_dump.py`) re-reads.

### 1.4 What the fresh 5.9 evidence already settles

- **The tower cap obstruction is real in 5.9.** `_staging/roadmap/w19/tower_nav_probe.json`
  (2026-12-10 02:43, verdict PASS): a 441-point grid at plane **z=1600** has `on_mesh=9`, and those
  9 project to **`z_min=1730`** — the tank floor, *not* the Z4 deck. The deck under the cap is not
  nav-projectable today.
- **The Z0 hall renders enclosed.** Frame read natively this session:
  `_staging/roadmap/w19/level_frames/AFTER_L_TowerNight_playerstart.png` (1 187 185 B, camera
  `(300,350,140)` yaw −131, 6 settle requests) shows walls, roof trusses, catwalk, the central
  ladder and the propane tank. Verdict for **that frame**: the shell reads as an interior. The cap
  itself is above z 1592 and is **not visible from this camera** — the cap needs its own shot (§6).
- **The tower's Z4/Z5 deck stack exists in geometry**: `_staging/geo/out/SM_TowerDecks.obj` spans
  **z 240..1721** (10 620 verts), i.e. one asset carries every deck including a plate at 1721.

### 1.5 Material-table state — MEASURED

| Quantity | Value | Evidence |
|---|---|---|
| MESH inventory | 27 Tower + 19 Home + 1 Glow = **47** rows | `_staging/build/ingest_level_materials.py:358-424`; `TOWER_ACTOR_SLOTS=50`, `HOME_ACTOR_SLOTS=19`, `TOTAL_ACTOR_SLOTS=69` |
| ASSIGN table | **47 entries** keyed by OBJ name | `:700-770`, header `:700` |
| In-scope `.obj` on disk | **47** (74 `SM_*.obj` exist; only names containing `Tower`, `Home` or `Glow` are counted) | glob at `:1315-1318` |
| New-mesh gate | any in-scope `.obj` **without** a row = a hard FAIL of every future ingest | `:1323-1329` |
| Folder gate | stage 5 only assigns inside `/Game/Art/Tower` and `/Game/Art/Home` | `:2998`, `:3129` |

**Consequence:** a new mesh must (a) have an `.obj` whose name contains `Tower`/`Home`/`Glow` **or
it is invisible to the count**, (b) have a MESH row *and* an ASSIGN row in the **same** change, and
(c) be imported into one of those two folders if you want the pipeline to own its material. §3.2
applies this to the only two new meshes this plan can create.

---

## 2. Exact placements

All transforms are **UE cm** (1 unit = 1 cm). Park meshes are metres-authored and must sit at actor
scale ~100; everything else is cm at scale 1 (`AGENTS.md` §2.2). **One exception in this section**
(the yard ground) is called out explicitly.

### 2.1 Asset paths — every one verified on disk this session

| Asset path | File | Status |
|---|---|---|
| `/Game/Art/Park/SM_Ground_Park_Geo` | `Content/Art/Park/SM_Ground_Park_Geo.uasset` | OK |
| `/Game/Art/PH_Props/SM_large_iron_gate` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_concrete_road_barrier` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Industrial/SM_rollershutter_door` | `Content/Art/PH_Industrial/…` | OK |
| `/Game/Art/Tower/SM_TowerLadder` | `Content/Art/Tower/…` | OK |
| `/Game/Art/Tower/SM_Tower_ShaftShell_V2` | `Content/Art/Tower/…` | OK (18 710 B, mtime 2026-12-06) |
| `/Game/Art/PH_Industrial/SM_modular_pipes` | `Content/Art/PH_Industrial/…` | OK |
| `/Game/Art/PH_Industrial/SM_modular_airduct_rectangular_01` | `Content/Art/PH_Industrial/…` | OK |
| `/Game/Art/PH_Industrial/SM_overhead_crane` | `Content/Art/PH_Industrial/…` | OK |
| `/Game/Art/PH_Industrial/SM_propane_tank` | `Content/Art/PH_Industrial/…` | OK |
| `/Game/Art/PH_Industrial/SM_industrial_caged_sconce` | `Content/Art/PH_Industrial/…` | OK |
| `/Game/Art/PH_Props/SM_Barrel_01` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_industrial_pastic_container` | `Content/Art/PH_Props/…` | **OK — path corrected**: the file is in `PH_Props`, not `PH_Industrial` (the reverse of the first guess) |
| `/Game/Art/PH_Industrial/SM_wooden_ladder` | `Content/Art/PH_Industrial/…` | **OK — path corrected**: `SM_wooden_ladder` is in `PH_Industrial` |
| `/Game/Art/PH_Props/SM_fern_02` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_nettle_plant` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_dry_branches_medium_01` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_industrial_wall_lamp` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_FacAAA_can_rusted` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_FacAAA_water_manhole_cover` | `Content/Art/PH_Props/…` | OK |
| `/Game/Art/PH_Props/SM_FacAAA_steel_frame_shelves_01` | `Content/Art/PH_Props/…` | OK |

### 2.2 Tower yard (W2 — conditional on owner decision **D2 = build**)

Transforms are the spec's own (`Research/level_tower_spec_2026-09-27.md`), line numbers verified.
If D2 = cut, the whole of §2.2 is dropped and §2.3's counts shift by −7 rows (see C1/D2 note).

| Label | Mesh | Loc (cm) | Rot (pitch,yaw,roll) | Scale | Spec |
|---|---|---|---|---|---|
| `Yard_Ground` | `SM_Ground_Park_Geo` | (0, 0, −20) | 0,0,0 | **(25.0, 20.0, 1.0)** | `:321` |
| `Yard_Gate_Iron` | `SM_large_iron_gate` | (−1500, 0, 0) | 0,0,0 | (1,1,1) | `:325` |
| `Yard_Door_Rollershutter` | `SM_rollershutter_door` | (0, −480, 0) | 0,0,0 | (1,1,1) | `:341` |
| `Barrier_Yard_01` | `SM_concrete_road_barrier` | (−1150, −380, 0) | 0,12,0 | (1,1,1) | T3 |
| `Barrier_Yard_02` | `SM_concrete_road_barrier` | (−980, −400, 0) | 0,−8,0 | (1,1,1) | T3 |
| `Barrier_Yard_03` | `SM_concrete_road_barrier` | (−820, −390, 0) | 0,5,0 | (1,1,1) | T3 |
| `Barrier_Roof_01` | `SM_concrete_road_barrier` | (0, −430, 1980) | 0,0,0 | (1,1,1) | T3 |
| `Barrier_Roof_02` | `SM_concrete_road_barrier` | (0, 430, 1980) | 0,0,0 | (1,1,1) | T3 |

⚠ **`Yard_Ground` is the unit trap.** It reuses a **park** mesh (metres-authored). Scale
`(25,20,1)` gives 30 × 24 m **only if** the source asset's raw bounds are ~120 cm. **P2 must read
`get_bounds()` on the asset before W2 places it**, and W2 must recompute the scale from the
measured bounds if they are not. Do **not** "normalise" it to 1 — that is the documented
`Research/ground_checkerboard_root_cause.md:9-12` failure.

### 2.3 Tower dress delta (W3) — exact rows, per family

Every row below is a **T-row delta** from `p1_8_level_plan.md:190-207`. "Keep" = live actors that
must **not** be moved or deleted. Rotations are (pitch, yaw, roll) as the spec lists them.

**Sconces `SM_industrial_caged_sconce` — T5: add 4 (7 planned, 3 live).**
Keep the live three (labels/pos verify in P1). Add:
`Sconce_Z1` (250,0,620) yaw −90 · `Sconce_Z3a` (250,250,1420) yaw −135 ·
`Sconce_Z3b` (−250,−250,1420) yaw 45 · `Sconce_LampRoom` (0,0,2070) yaw 0
(spec `:600`, `:608`, `:620`). Acceptance: count = 7; lit render.

**Ducts `SM_modular_airduct_rectangular_01` — T6: add 2 (3 planned, 1 live).**
Keep live `Tower_Duct_Z2` (0,0,630) yaw 90. Add:
`Duct_Z3_Run` (0,250,1200) · `Duct_Z6_Vent` (0,−440,1980) (spec `:510`, `:514`). Count = 3.

**Propane `SM_propane_tank` — T7: add 2 (3 planned, 1 live).**
Keep live at (185,−195,800) yaw 15. Add:
`Propane_Z2_B` (−250,60,800) · `Propane_Z4_A` (430,300,1600) (spec `:530`, `:534`). Count = 3.

**Wall lamps `SM_industrial_wall_lamp` — T8: add 1 non-yard (3 planned, 1 live).**
Keep live `Tower_Sconce_Z3` (0,440,1180) pitch 90. Add `WallLamp_Z4_01` (430,−200,1800) yaw −90
(spec `:632`). The other two spec wall lamps are yard fixtures (`−580,−300,180` yaw −90 and
`580,−300,180` yaw 90) and exist **only if D2 = build**. **D2 = cut re-bases T8's target from 3
to 2** — record that decision, don't silently miss a count.

**Barrels `SM_Barrel_01` — T9: add 5.** `Barrel_Z0_01` (−420,180,0) · `Barrel_Z0_02` (−380,260,0)
yaw 31 · `Barrel_Z0_03` (120,380,0) yaw −17 · `Barrel_Z2_01` (250,200,800) yaw 8 ·
`Barrel_Z4_01` (−430,−300,1600) yaw −22 (spec `:538` ff). Count = 5.

**Pipes `SM_modular_pipes` — T10: add 4 corners.** `Pipe_Corner_NE` (250,250,0) ·
`Pipe_Corner_NW` (−250,250,0) · `Pipe_Corner_SE` (250,−250,0) · `Pipe_Corner_SW` (−250,−250,0)
(spec `:478` ff). These are **additive** to the live `Tower_Pipe_Z1/Z2/Z3`
(`SM_modular_industrial_pipes_01` at (−250,0,252)/(250,0,652)/(−250,0,1052)) — a different mesh in
a different role. Count = 4.

**Containers `SM_industrial_pastic_container` — T11: add 2.** `Container_Z0_01` (380,−320,0) ·
`Container_Z2_01` (−250,−200,800) (spec `:558`). Count = 2.

**Cranes `SM_overhead_crane` — T12: add 2.** `Crane_Gantry_Z0` (0,0,240) ·
`Crane_Maint_Z6` (0,0,1980) yaw 90 scale **(1,1,0.22)** (spec `:518`). Count = 2. P2 must confirm
the roof height at the crane bay before the Z6 row is placed.

**Plants — T13/T14/T15: add 5.** `Fern_Z0_01` (−300,400,0) · `Fern_Z0_02` (−240,430,0)
(`SM_fern_02`, spec `:579`/`:583`); `Nettle_Z6_01` (380,380,1980) · `Nettle_Z6_02` (420,340,1980)
(`SM_nettle_plant`); `Dry_Z3_01` (180,60,1200) yaw 44 (`SM_dry_branches_medium_01`).

**Net delta if D2 = build:** 4 + 2 + 2 + 1(+2 yard) + 5 + 4 + 2 + 2 + 5 + 7 (T1–T4) = **36 rows**
(of the 43, T17's 2 and T18's 4 are role-covered and are *not* placed — see T17/T18 in the plan).
If **D2 = cut**: **29 rows**. State the arithmetic in the W3 receipt; do not report a count without
saying which decision produced it.

### 2.4 Tower functional actors (D6 — re-scoped by C4)

| Family | Planned | Class reality (MEASURED) | Executable now? |
|---|---|---|---|
| Ladder volumes | 6 | **`LadderVolume` has 0 hits in UE 5.9 Engine/Source**; no climb code in `Source/` | **No.** Re-specify as a blocking volume with `NavArea_Null` (the spec's own `LadderVol_*` wording) **plus** a climb mechanism that does not exist → gameplay lane, not art |
| `NavLinkProxy` | 6 | Exists: `/Script/AIModule.NavLinkProxy` (`Runtime/AIModule/Classes/Navigation/NavLinkProxy.h`) | Yes, but a nav link needs a **navmesh** and a destination; defer to P3 |
| `TriggerBox` | 12 | Exists: `Engine/Classes/Engine/TriggerBox.h` | Yes, but the 16 Tower TTS lines are a **narrative lane** payload; the boxes are inert without the audio hookup |
| Reverb zones | 2 | Tower has **3 live `AudioVolume`s** already and 2 `RE_GN_Tower_*` assets | Possibly **already complete with different labels** — P1 reads labels/settings before any spawn. Do not add a 4th/5th volume on the assumption of a deficit |

**Rule for W3b:** spawn only what P1 proves absent. The functional-actor list is the one place
where "planned count" has repeatedly been a naming mismatch, not a gap (`p1_8_level_plan.md:137-168`).

### 2.5 Acceptance for §2

1. **Counts** per family from a fresh-process census (not the writing process) — a write that was
   never persisted reads as success in the writer and as nothing in the next process
   (`_staging/build/cams_and_ladder_verify.py:10-12`).
2. **One frame per changed deck**, judged by native `Read`: Z0 hall, Z2, Z3, Z4 (+ hatch from §6),
   Z6 roof, and the yard gate (if D2). Camera positions in §7.6.
3. **No live-only actor moved or deleted** — P1's baseline roster is the diff target.

---

## 3. Materials — the only rows that are actually needed, and how to run the pipeline

### 3.1 Row shapes (cite these, don't re-derive them)

- **MESH inventory row** — `ingest_level_materials.py:358-396` (Tower) / `:399-419` (Home):
  `("SM_X", actor_count, ["Label_A", ...], z_min, z_max, "surface note")`.
  Totals derive from it: `TOWER_ACTOR_SLOTS=50`, `HOME_ACTOR_SLOTS=19`, `TOTAL_MESHES=47` (`:421-424`).
- **ASSIGN row** — `:700-770`: `"SM_X": ("M_Asset", "GN_Usemtl", actor_slots)`.
  The **second** element must equal the OBJ's own `usemtl` line, because the importer writes it into
  `FStaticMaterial::MaterialSlotName` and stage 5 warns on mismatch (`:706-708`).
  Example: `"SM_Tower_Ground": ("M_Concrete002_Ground", "GN_Ground_Concrete002", 1)` (`:713`),
  `"SM_TowerLadder": ("M_Tower_Metal", "GN_Tower_Metal", 6)` (`:723`).
- **FABRIC_ASSIGN** — `:785` — only for fabric recipes.
- **BORROW** — `:830-835` — a mesh that reuses an already-built project material.

### 3.2 Which new meshes need rows (exhaustive for this plan)

| New mesh | When | MESH row | ASSIGN row | Where it must be imported |
|---|---|---|---|---|
| `SM_Tower_ShaftShell_V3` (cap hatch, §6) | W1, always | **Yes** — name contains `Tower`, so the completeness check at `:1315-1318` **will** see its OBJ and FAIL without a row | `("M_Tower_Metal", "GN_Tower_Metal", 1)` | `/Game/Art/Tower/` (stage 5 loop `:2998`) |
| `SM_Tower_DripCatcherPan` | only if **D3 = author** | Yes, same reason | `("M_Tower_Metal", "GN_Tower_Metal", 1)` | `/Game/Art/Tower/` |
| Home furniture set | only if **D4 = in** | see §4.3 — route R1 needs **none** | none (R1) | `/Game/Art/Home/` |

**The generator change that makes this possible:** `_staging/geo/gen_level_shells.py:1369-1371`
writes each mesh as `<mesh.name>.obj` into `_staging/geo/out`. G1 must add an output-name and a
`--hatch` argument; the OBJ for V3 must be **`SM_Tower_ShaftShell_V3.obj`**, not an overwrite of
`SM_Tower_ShaftShell.obj`, so the two rows can coexist.

### 3.3 Run order — exact scripts and the exit codes that matter

1. **M0 (offline, no editor):** edit `_staging/build/ingest_level_materials.py` (rows above).
   `MODE = "REAL"` is a constant at `:176` — a bare invocation is **destructive**; only the
   `--dry-run` path (which `dry_preflight.ps1:10` passes explicitly) is safe to run by hand.
2. **G1 → import (W1/W5) → then** `_staging/roadmap/materials/dry_preflight.ps1`.
   PASS = `DRY_PREFLIGHT VERDICT: PASS`, exit 0 (`:23`); it preserves the two report files and
   **refuses to overwrite them** (`:103-104`). A FAIL at `[0b-bis]` means an OBJ/table mismatch and
   names the file (`:1323-1329`).
3. **M2:** `_staging/roadmap/materials/run_real.ps1`. Refuses a live editor (`:193`, exit 2); runs
   the dry preflight first and stops if it fails (`:221-222`); launches the real ingest; polls
   `INGEST_LEVEL_MATERIALS VERDICT:`; kills; copies the log; runs `slot_dump.py` in a **fresh**
   editor; prints `RUN_REAL VERDICT: … ingest=… dump=… conformance=… manifest=…` (`:445-447`).
   Exit 0 requires ingest PASS with `failures=0 unfilled=0 engine_slots=0` **and** `SLOT_DUMP
   VERDICT: PASS` **and** conformance PASS.
4. **Expected baseline, not a new failure:** the run currently ends `conformance=NOT-YET` with
   `affected_mismatch=3` and `affected_engine=6` (the three pre-existing actor overrides
   `StaticMeshActor_37/55/56` and six Poly Haven kit slots still on `WorldGridMaterial`). Those are
   **D7's**, and P7 re-reads them before and after.

**Ordering constraint:** M2 runs **after the last import** (W1/W5) and **before** the final frames
(W7T/W7H), so the frames show the final materials. It launches its own editors; the stage runner
must assert `alive=0` before and after it.

---

## 4. Home furnishing

### 4.1 Zone geometry — MEASURED from the generator (not from the map)

`_staging/geo/gen_home.py:251-274`; ceiling **250** (`:251`), H6 ceiling **230** (`:252`), roof
underside 270 (`:257`), floor z **0**:

| Zone | Rect (x0,x1, y0,y1) | Size |
|---|---|---|
| H0 courtyard | (0,1400, −1260,−160) | 14.0 × 11.0 m |
| H1 vestibule | (0,320, 0,260) | 3.2 × 2.6 |
| H2 corridor | (320,1020, 0,180) | 7.0 × 1.8 |
| H3 kitchen | (320,640, 180,480) | 3.2 × 3.0 |
| H4 main room | (1020,1560, 180,640) | 5.4 × 4.6 |
| H5 bedroom | (640,1020, 180,520) | 3.8 × 3.4 |
| H6 alcove | (1240,1480, −160,0) | 2.4 × 1.6 |
| H6 link | (1240,1480, 0,168) | 2.4 × 1.68 |
| H7 bathroom | (320,500, 480,640) | 1.8 × 1.6 |

Stairwell well `(4..120, 112..256)`, chest at `(186,197)`, Grandpa spawn `(250,60,0)`.

### 4.2 W5a — place what already exists (transforms PROPOSED, bounds-validated by P4)

| Item | Asset | Zone | Proposed loc | Note |
|---|---|---|---|---|
| Fern | `SM_fern_02` | H4 | (1500, 560, 0) | corner by the window wall |
| Fern | `SM_fern_02` | H1 | (40, 40, 0) | inside the entry |
| Nettle | `SM_nettle_plant` | H0 | (300, −1100, 0) | courtyard edge |
| Grass tuft | `SM_grass_medium_01` | H0 | (200, −900, 0) | if the asset reads at 1:1 — check bounds |
| Dry branches | `SM_dry_branches_medium_01` | H0 | (1100, −1000, 0) | yard debris |
| Rusty can | `SM_FacAAA_can_rusted` | H7 | (330, 620, 0) | the spec's "rusty can" |
| Utility cover | `SM_FacAAA_water_manhole_cover` | H1 | (60, 200, 0.5) | flat on the floor, z +0.5 to avoid z-fight |
| Steel shelves | `SM_FacAAA_steel_frame_shelves_01` | H3 | (600, 460, 0) | kitchen storage |
| Bench + table | `SM_Park_TableSet_*` | H0 | (700, −700, 0) | outdoor set, correct for the courtyard |

⚠ **These are suggestions, not measurements.** P4 returns each existing actor's bounds; W5a must
place against the **zone rects and the floor z=0**, and must leave a walkable path through every
door opening (the openings are the generator's own — `gen_home.py:420-421` asserts them within
0..250). **Do not move, rescale or re-slot any of the 19 existing Home SM actors.**

### 4.3 W5b — what must be authored (D4 decides whether this wave exists)

| Item | Zone | Size (cm) | Material recipe to reuse |
|---|---|---|---|
| Sofa | H4 | 180 × 85 × 80 | `M_Home_Curtain_Fabric` (fabric) — or a new fabric MI |
| Armchair ×2 | H4 | 80 × 80 × 85 | same |
| Dresser | H5 | 100 × 50 × 90 | `M_Home_Wood` / `MI_Home_Chest_Painted` |
| Kitchen run + sink | H3 | 240 × 60 × 85, basin 50 × 40 | `M_Home_Wood` + `M_Home_Metal` |
| Basin | H7 | 60 × 45 × 85 | `M_Home_Metal` (enamel) |
| Peephole plate | H1 door | Ø 4 at z 160 | `M_Home_Metal_Brass` |
| Letterbox | H1 door | 30 × 10 at z 110 | `M_Home_Metal_Painted` |
| Geranium pot | H5 dresser top | Ø 18 × 30 | terracotta — needs a colour, not a new material |
| Dried flowers | H4 table | Ø 12 × 35 | reuse fabric |
| Coat + hook | H1 | wall at z 165 | fabric + metal |

**Route (C7):** name them **`SM_Furn_*`** and import to `/Game/Art/Home/`.
`GameplayHomeTests.cpp:1559` counts only files whose name **starts with `SM_Home_`**, so the count
stays 19 and the test stays green. The ingest's completeness glob (`:1315-1318`) only sees names
containing `Tower`/`Home`/`Glow`, so `SM_Furn_*` is invisible to it — **no MESH row and no ASSIGN
row are required**, but it also means **the pipeline will not own these slots**: the import stage
must `set_material` directly (the same route the project already uses for one-off props —
`p1_8_level_plan.md:315`) or the art pass must assign them.
**The alternative route** — `SM_Home_*` names + table rows — requires editing the `19` at
`GameplayHomeTests.cpp:1559` in the same landing, which is a `Source/` change and therefore a
**different lane's file**. Do not do it from the editor lane.

### 4.4 The anchor rule

Home's SM actors sit at `[0,0,0]` with world-space baked geometry (`_staging/w6_home_census.json`;
all 19 except `SM_Home_Ground` at `[400,0,−14]`). **P4 must emit `get_actor_bounds()` per actor**
and map each to a zone by bounds overlap, not by transform. W5's placements then anchor to the zone
rects and the floor.

---

## 5. Reverb zones H1 / H3 / H6

### 5.1 Live state

5 `AudioVolume` actors named `HZ_H0_Courtyard`, `HZ_H2_Corridor`, `HZ_H4_MainRoom`,
`HZ_H5_Bedroom`, `HZ_H7_Bathroom` (`_staging/w6_home_census.json`; names corroborated by
`GameplayHomeTests.cpp:74-78` and test 10's byte scan at `:1881`). 5.8-era positions:
(1290,410,125), (830,350,125), (670,90,125), (410,560,125), (700,−710,300).
**Their settings, priority and brush extents are UNVERIFIED** — P4 dumps them.

### 5.2 Target — spec §3.5.2 (`Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:592-605`)

| Zone | RT60 | Live volume | Dedicated `RE_` asset |
|---|---|---|---|
| H0 courtyard | 1.0 s | `HZ_H0_Courtyard` | `RE_GN_Home_Courtyard` |
| H1 stairwell | **2.0 s** | **MISSING** | **MISSING** |
| H2 corridor | 0.45 s | `HZ_H2_Corridor` | none (reuses another) |
| H3 kitchen | **0.50 s** | **MISSING** | **MISSING** |
| H4 main room | 0.60 s | `HZ_H4_MainRoom` | `RE_GN_Home_Room` |
| H5 bedroom | 0.40 s | `HZ_H5_Bedroom` | none (reuses another) |
| H6 alcove | **0.35 s** | **MISSING** | **MISSING** |
| H7 bathroom | 0.90 s | `HZ_H7_Bathroom` | `RE_GN_Home_Bathroom` |

**Naming:** keep the **live `HZ_`** convention (`HZ_H1_Stairwell`, `HZ_H3_Kitchen`,
`HZ_H6_Alcove`), not the spec's `RV_` — the suite already references `HZ_H2_Corridor`
(`GameplayHomeTests.cpp:1427`), and mixing conventions would create exactly the "wrong name = wrong
zone" defect the header at `:80-88` records.

### 5.3 The class and the settings — engine-verified

- `ReverbVolume` is a **`CLASS_REDIRECT` to `/Script/Engine.AudioVolume`**
  (`docs/topic/known-false-claims.md:1906-1924`; `GameplayHomeTests.cpp:1803`). Spawn/duplicate
  `AudioVolume`, never a "ReverbVolume".
- `AAudioVolume` (`E:/fortnite/UE_5.9/Engine/Source/Runtime/Engine/Classes/Sound/AudioVolume.h`):
  private but **EditAnywhere + BlueprintReadOnly** (so script-visible): `Priority` (`:161-162`),
  `bEnabled` (`:165-166`), `Settings` (`:169-170`), `AmbientZoneSettings` (`:173-174`).
  Public BlueprintCallable setters `SetPriority` `:188`, `SetEnabled` `:194`,
  `SetReverbSettings` `:198-199`, `SetInteriorSettings` `:203-204`; the getter is
  `GetReverbSettings()` `:196` (C++ only — from Python read the **property** `Settings`).
- `FReverbSettings` (`Sound/ReverbSettings.h`): `bApplyReverb`, `ReverbEffect` (`UReverbEffect*`),
  `Volume` (default 0.5), `FadeTime` (default 2.0). Set at least
  `bApplyReverb=true`, a non-null `ReverbEffect`, `Volume≈0.5`, `FadeTime≈1.0`.

### 5.4 The actor mechanics — duplicate, don't respawn

A fresh `SpawnActorFromClass(AudioVolume)` has a **default brush**, and rebuilding a brush from
Python is not a supported route. The proven-safe direction is to **duplicate a sibling** and inherit
its brush and settings:
`UEditorActorSubsystem::DuplicateActor(AActor*, UWorld*, FVector)` —
`E:/fortnite/UE_5.9/Engine/Source/Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:113`
(overload with `FActorDuplicateParameters` at `:114`). Then:
1. `set_actor_label` to the zone name;
2. move to the zone centre;
3. fit the volume to the rect — **either** by scaling the actor **or** by rebuilding the brush,
   whichever P4 shows the live volumes use (P4 dumps brush bounds + actor scale for the five);
4. `SetReverbSettings` (or `set_editor_property("Settings", …)`);
5. `SetPriority` to match the siblings; `SetEnabled(true)`.

**Placements (derived the way the live five are built: centre z = half height, so z 125 = a 0..250
volume):**

| Label | Zone rect | Location | Half-extents |
|---|---|---|---|
| `HZ_H1_Stairwell` | H1 (0..320, 0..260) | (160, 130, 125) | (160, 130, 125) |
| `HZ_H3_Kitchen` | H3 (320..640, 180..480) | (480, 330, 125) | (160, 150, 125) |
| `HZ_H6_Alcove` | H6 (1240..1480, −160..0) | (1360, −80, **115**) | (120, 80, **115**) |

⚠ The H1 *stairwell* well is `(4..120, 112..256)` inside H1 — if the sibling volumes are box-shaped
per zone, cover the whole H1 rect; if P4 shows they follow the room only, match that. The 2.0 s
stairwell RT60 wants the **shaft**, not the vestibule: D5b should decide whether `HZ_H1_Stairwell`
is a second, smaller volume over the well (4..120 × 112..256, full height) instead of the whole H1
rect. Do not guess — record P4's finding.

### 5.5 Acceptance

- 8/8 zones present with the `HZ_` names, `bEnabled=true`, `Settings.bApplyReverb=true`,
  `Settings.ReverbEffect` non-null — **read back in a fresh process** (the writer's success is not
  evidence).
- P4's dump repeated post-W6 with a **diff** that shows only the three new volumes added and no
  change to the five existing ones.

---

## 6. The cap-plate hatch (the one measured product defect)

### 6.1 What is measured, and what is not

| Fact | Value | Source |
|---|---|---|
| Shell actor | `(0,0,991)`, scale (1,1,1), mesh **`SM_Tower_ShaftShell_V2`** (5.8 census) | `_staging/w42_tower_rot_census.json` — **INHERITED, P1 re-reads** |
| Shell OBJ on disk (V1 only) | 40 verts / 10 faces; x ±520, y ±520, **z −721..721** → world **270..1712** at actor z 991; **solid, no hole** | MEASURED this session from `_staging/geo/out/SM_Tower_ShaftShell.obj` |
| Cap slab | **z 1692..1712** (top at z1, underside at `z1 − SHELL_CAP` = 20) | `_staging/geo/gen_level_shells.py:141-143`, `:420`, `:461`, `:467`; report `_staging/geo/gen_level_shells_report.json` (2026-09-29) |
| Escape-ray audit (generator) | **9/11 up-rays escape without the lid, 0/11 with it**; 0 duplicate/degenerate faces | same report |
| Z4 deck | **1599.33** (spec); headroom under the cap = **1692 − 1599.33 = 92.67 cm** vs a 164 cm capsule / 196 cm agent | `p1_8_level_plan.md:304-317`; spec |
| 5.9 corroboration | grid at z=1600 → `on_mesh=9`, projecting to **z_min 1730** (tank floor), not the deck | `_staging/roadmap/w19/tower_nav_probe.json` (2026-12-10) |
| **Live ladder footprint** | `Tower_Ladder_Z4_Z5` at `(0,0,1600)`, scale z 0.285714; ladder OBJ **x −37..37, y −28..42, z 0..420** → world xy footprint **74 × 70 cm centred at (0, 7)**, z 1600..1720 | `w42` (5.8) + MEASURED OBJ bounds this session |
| Deck stack | `SM_TowerDecks` **z 240..1721**, radius ~503 — the Z5 plate at 1721 sits **above** the cap top (1712) | MEASURED OBJ bounds |
| Tank | `SM_Tower_Tank` **z 1712..1960**, radius ~340 — its base is coplanar with the cap top | MEASURED OBJ bounds |

**UNVERIFIED:** V2's actual geometry (no V2 OBJ exists; the live actor's mesh is a 5.8 reading), the
cap's live z, and the live ladder's transform. **P1/P2 measure all three before W1 cuts anything.**

### 6.2 The fix — generator, not editor sculpting

1. **G1 (offline):** add `--hatch X0 Y0 X1 Y1` and `--out-name` to
   `_staging/geo/gen_level_shells.py`. The cap is one quad at `:461` (`cap_top`) and one at `:467`
   (`cap_underside`); the comment at `:458-460` records that it **used to be four regions around
   `SHELL_HOLE`** — restore that pattern around the new rect: 4 quads on top, 4 on the underside,
   plus **4 reveal faces** (the 20 cm inner edge) so the opening reads as a hatch rather than a hole
   in a paper-thin plate.
2. **Rect:** centred on the **live** ladder, i.e. **(0, 7)** with the measured 74 × 70 footprint →
   cut **120 × 120 centred at (0,7)**: x **−60..60**, y **−53..67**. That gives ≥ 23 cm clearance on
   every side. **P2 confirms the live footprint; if it differs, recompute from the live bounds.**
3. **OBJ name:** `SM_Tower_ShaftShell_V3.obj` (so the existing `SM_Tower_ShaftShell` row and asset
   stay intact).
4. **Offline acceptance (must pass before any import):** the generator's own ray audit re-run with
   the hatch must read **11/11 up-rays escaping when aimed inside the rect** and **0/11 outside it**
   (the control), 0 duplicate/degenerate faces, and the hole area equal to the requested rect.
   A zero without a known-hit control is not a result (`p1_8_level_plan.md:489-490`).
5. **M0:** add the MESH row + `("M_Tower_Metal","GN_Tower_Metal",1)` ASSIGN row (§3.2).
6. **W1 (editor):** import to `/Game/Art/Tower/SM_Tower_ShaftShell_V3`; repoint the live shell
   actor's `static_mesh` from V2 to V3; **keep its transform**; do not touch any other actor.

### 6.3 In-editor acceptance — the corridor test is the real one

The hatch through the **shell** is necessary but may not be sufficient: the tank base is coplanar
with the cap top (1712) and the deck stack reaches 1721. So P2/W1 must run a **vertical corridor
probe**, not just a cap probe:

| Ray | From | To | PASS |
|---|---|---|---|
| Inside hatch, up | (0, 7, 1699) | (0, 7, 1900) | hits **nothing** in the shell/tank-base band, or hits only the Z5 deck plate at 1721 |
| Inside hatch, down | (0, 7, 1690) | (0, 7, 1500) | hits the Z4 deck at ~1599.33 |
| Control, outside hatch | (200, 200, 1699) | (200, 200, 1900) | **hits the cap** (known-hit control) |
| Nav plane | grid at z=1600 | — | projects to **~1599**, not 1730 — **this is the single strongest signal** |

If the tank base (or any other actor) still blocks the corridor, **stop and report**: that is a
second cut with its own decision (**D1b**), not something to improvise in the same stage.

### 6.4 Render acceptance

Two frames, judged by native `Read`:
1. **From the Z4 deck, looking up** at the hatch (camera `(0, 7, 1599 + 140)` pitch +60): the
   opening must read as a rectangular hole with a rim, not a black void or a missing face.
2. **From above the cap, looking down** through it (camera `(0, 7, 1800)` pitch −70): the Z4 deck
   must be visible through the opening.
Plus the §2.5 deck frames so the change can be seen in context.

### 6.5 Falsification branch (mandatory)

If P2 measures that **V2 already has a compliant opening** over the live ladder, then G1/M0/W1 are
**void** — record the ray audit, close the defect, and spend the stage on §2 instead. The plan's
§5.1 verdict was measured against the **V1 OBJ and a 2026-09-29 generator report**, not against V2.

---

## 7. The stage table

### 7.0 Harness

Copy `_staging/roadmap/w18/w18_run.ps1` to `_staging/roadmap/p1_8/p1_8_run.ps1` and replace its
stage table. Do not re-derive the traps it already encodes:

- `Assert-NoEditor` `:257`, called at `:349` → **exit 2** (REFUSED) when an editor is alive;
- `Wait-ForMarker` `:270`, `Copy-LogWithRetry` `:299` (the engine holds `-abslog` until fully dead;
  reading it immediately throws "being used by another process" and a swallowed throw gives a
  **0-from-null** verdict — `AGENTS.md` §3 trap 5b);
- `PackageRestoreData` re-arm in **UTF-16** (`:352-367`; the file is UTF-16 in practice, `:18`);
- **PowerShell trap:** `if (-not (Assert-NoEditor …))` never fires because of how the function
  returns (`:13`) — capture the value first;
- launch shape: `UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<abs.py> -unattended -nopause
  -nosplash -nullrhi -log -abslog=<log> -NoLiveCoding`, DDC graph
  `(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)`; RHI stages drop
  `-nullrhi`; **never** a hand-rolled invocation (§2.3 of `AGENTS.md`).
- Verdict contract: exit **0 PASS / 1 FAIL / 2 REFUSED / 3 UNVERIFIED**.

**Directories (all new, all owned by this lane):** `_staging/roadmap/p1_8/{logs,json,shots}`.
**Marker convention:** every stage prints `P18 <STAGE> VERDICT: PASS|FAIL reason=…` as its last
line, and the runner greps exactly that.

### 7.1 Read-only probe stages (no save, no map change)

| ID | Script to write | Timeout | PASS pattern | Writes | Must NOT touch | Acceptance evidence |
|---|---|---|---|---|---|---|
| **P0** | `p0_preflight.ps1` (no editor) | 120 s | `P18 P0 VERDICT: PASS` | `json/p0_baseline.json`, `logs/p0.log` | any file outside `p1_8/` | editors=0; 4 maps clean & == HEAD; in-scope OBJ count = 47; tables 47/69; sha256 of both maps |
| **P1** | `p1_tower_census.py` | 900 s | `P18 P1 VERDICT: PASS actors=<n> sm=<n>` | `json/p1_tower_census.json` | the map (no save); other maps | per-actor: class, label, mesh asset path, loc/rot/scale, **bounds**, material slot names; ladder footprints; AudioVolume labels+settings; live shell mesh+bounds |
| **P2** | `p2_tower_shell.py` | 900 s | `P18 P2 VERDICT: PASS cap=<z0>..<z1> hatch=<cm2>` | `json/p2_shell.json`, `shots/p2_*.png` | the map; no spawn | §6.3 corridor rays **with the outside control**; cap underside/top; deck top: ladder bounds; `SM_TowerDecks` top |
| **P3** | `p3_tower_nav.py` — **reuse `_staging/roadmap/w19/tower_nav_probe.py`** | 900 s | `P18 P3 VERDICT: PASS onmesh=<n>/<m>` | `json/p3_tower_nav.json` | the map | planes z 0/100/200/280/1600/1721, **explicit query extent 300** (a zero extent matches nothing — `AGENTS.md` §3 trap 6); agent 44/196 re-read from `Config/DefaultEngine.ini` |
| **P4** | `p4_home_census.py` | 600 s | `P18 P4 VERDICT: PASS actors=<n> volumes=<n>` | `json/p4_home_census.json` | the map | per-actor bounds+zone mapping; the 5 AudioVolumes' **Priority/bEnabled/Settings/brush bounds/scale**; prop→zone table |
| **P5** | `p5_home_shell.py` | 900 s | `P18 P5 VERDICT: PASS escapes=<n>` | `json/p5_home_shell.json` | the map | envelope rays (walls/ceiling/roof/floor/openings) with a known-hit control |
| **P6** | run `_staging/roadmap/w19/level_frames.py` once per map (RHI) | 1200 s | `P18 P6 VERDICT: PASS frames=<n>` | `shots/before_<map>_playerstart.png` | the map (`saved_anything=false`) | 4 playerstart frames; identity asserted 3 ways (`level_frames.py:565-591`, `EYE_CM` `:140`); `Read` verdict by the lead |
| **P7** | `_staging/roadmap/materials/slot_dump.py` (existing) | 1200 s | `SLOT_DUMP VERDICT: PASS` | `json/p7_slots.json` | the map | per-slot baseline incl. `affected_mismatch=3`, `affected_engine=6` |

### 7.2 Write stages (strict order; the only stages that may save)

| ID | Script to write | Timeout | PASS pattern | Writes (ownership) | Must NOT touch | Acceptance evidence |
|---|---|---|---|---|---|---|
| **M0** | offline edit of `_staging/build/ingest_level_materials.py` | 60 s | `P18 M0 VERDICT: PASS rows=<n>` | that **one** .py | Source/, Config/, Content/ | `--dry-run` prints 47/47 or 48/48 with the new rows, 0 missing/0 extra |
| **G1** | `--hatch` edit of `_staging/geo/gen_level_shells.py` (+ `gen_home_furniture.py` if D4) | 120 s | `P18 G1 VERDICT: PASS rays=11/11 control=0/11` | `_staging/geo/out/SM_Tower_ShaftShell_V3.obj`, `_staging/geo/gen_level_shells_report.json` | the old `SM_Tower_ShaftShell.obj` | ray audit with control; face/vert census; hole area == requested |
| **W1** | `w1_tower_shell.py` | 1500 s | `P18 W1 VERDICT: PASS mesh=V3` | `Content/Art/Tower/SM_Tower_ShaftShell_V3.uasset`; the shell actor **in memory** | every other actor; the map on disk | import read-back (tri count, bounds); actor points at V3; corridor rays re-run |
| **W2** | `w2_tower_yard.py` (D2=build only) | 1800 s | `P18 W2 VERDICT: PASS rows=<n>` | tower actors in memory | Home, Park, Factory; live-only actors | 7 rows + yard frame; `Yard_Ground` scale recomputed from measured bounds |
| **W3** | `w3_tower_dress.py` | 1800 s | `P18 W3 VERDICT: PASS rows=<n> families=<n>` | tower actors in memory | live-only actors; the shell | per-family counts; 5 deck frames |
| **W3b** | `w3b_tower_functional.py` (only what P1 proves absent) | 900 s | `P18 W3b VERDICT: PASS spawned=<n>` | tower actors in memory | the 3 live AudioVolumes | counts + labels; no `LadderVolume` spawn attempt (C4) |
| **W4** | `w4_drip_pan.py` (D3) or skip | 900 s | `P18 W4 VERDICT: PASS` or `CUT` | tower actor + asset | everything else | mesh exists + placed + frame, or the cut recorded |
| **W5a** | `w5a_home_props.py` | 1500 s | `P18 W5a VERDICT: PASS placed=<n>` | home actors in memory | the 19 existing SM actors | counts; per-zone frames |
| **W5b** | `w5b_home_furniture.py` (D4, new meshes) | 1800 s | `P18 W5b VERDICT: PASS meshes=<n>` | `Content/Art/Home/SM_Furn_*.uasset` + home actors | any `SM_Home_*` asset; the test count | import read-back; frames; `GameplayHomeTests` count still 19 |
| **W6** | `w6_home_reverb.py` | 600 s | `P18 W6 VERDICT: PASS zones=8/8` | home AudioVolumes in memory | the 5 existing volumes' settings | fresh-process field dump diff (only 3 added) |
| **M2** | `_staging/roadmap/materials/run_real.ps1` (existing) | 1800 s | `RUN_REAL VERDICT: PASS` (or the expected `conformance=NOT-YET` baseline) | `Content/Art/{Tower,Home}` material assets; `materials/logs` | maps, Source, Config | ingest `failures=0 unfilled=0 engine_slots=0`; dump PASS; D7 residuals unchanged |
| **W7T** | `w7t_tower_final.py` | 2400 s | `P18 W7T VERDICT: PASS baked=1 saved=1` | **`L_TowerNight.umap`**; `json/w7t_*.json`; `shots/after_tower_*` | **`L_HomeDawn.umap`**; Source/Config | nav bake line; actor census; §6.3 rays; deck frames; map mtime+size |
| **W7H** | `w7h_home_final.py` | 1800 s | `P18 W7H VERDICT: PASS saved=1 volumes=8` | **`L_HomeDawn.umap`**; `json/w7h_*.json`; `shots/after_home_*` | `L_TowerNight.umap` | census; reverb fields; per-zone frames; map mtime+size |
| **V1** | `v1_verify.py` (fresh process, both maps, read-only) | 1200 s | `P18 V1 VERDICT: PASS` | `json/v1_verify.json` | everything | both maps re-read from disk; hatch rays; 8/8 volumes; frame set for the lead's `Read` |

### 7.3 Ordering (non-negotiable)

`P0 → P1 → P2 → P3 → P4 → P5 → P6 → P7 → [owner answers D1/D2/D3/D4/D5/D5b/D6/D7] → M0 → G1 →
W1 → W2 → W3 → W3b → W4 → W5a → W5b → W6 → M2 → W7T → W7H → V1`

- **One editor at a time.** No second agent on the editor, MCP `:8000`, UBT or `Config/` in the same
  wave (`AGENTS.md` §2.1 rule 5). M2 launches its own editors — the runner asserts `alive=0` around it.
- **One bake.** W7T bakes the tower after every tower write; **no bake between write stages**
  (`p1_8_level_plan.md:488-489`). Home needs no bake unless W5 changes floor collision.
- **Probes never save.** `w19/level_frames.py` already proves the pattern (`saved_anything=false`).

### 7.4 "Must not touch" — global

`Source/**` (including `Tests/**`), `Config/**`, `Content/GrandpaNight/Maps/L_ParkNight.umap`,
`L_FactoryNight.umap`, `Content/Audio/**`, `Research/**`, `docs/**`, `.git`. The only files this wave
may write are the ones named in its stage rows.

### 7.5 Rollback

Before W1: copy `L_TowerNight.umap` and `L_HomeDawn.umap` into `_staging/roadmap/p1_8/backup/` and
record sha256. A failed write stage restores from that copy **and says so** — never "undo" by
re-running a generator.

### 7.6 Camera set for the frames (all + 140 cm eye per `level_frames.py:140`)

| Shot | Loc | Rot (pitch, yaw) |
|---|---|---|
| `tower_z0` | (300, 350, 140) | 0, −131 (authored PlayerStart) |
| `tower_z2` | (0, 0, 940) | 0, 0 |
| `tower_z3` | (0, 0, 1340) | 0, 90 |
| `tower_z4` | (0, 0, 1599.33 + 140) | 0, 0 |
| `tower_z4_hatch_up` | (0, 7, 1739) | +60, 0 |
| `tower_cap_down` | (0, 7, 1800) | −70, 0 |
| `tower_z6` | (0, 0, 1980 + 140) | 0, 180 |
| `yard_gate` | (−1100, 0, 140) | 0, 180 (D2 only) |
| `home_h1` / `h3` / `h4` / `h5` / `h6` / `h7` | zone centre, floor + 140 | yaw set per zone |

---

## 8. UNVERIFIED register — what only the editor can answer

| # | Question | Closed by |
|---|---|---|
| 1 | Which mesh does the live tower shell actor carry, and what are its live bounds/cap z? | P1, P2 |
| 2 | Does V2 already have a compliant opening over the live ladder? | P2 (if yes → G1/W1 void) |
| 3 | Does the tank base / `SM_TowerDecks` z=1721 plate also block the Z4→Z5 corridor? | P2 corridor rays (D1b if yes) |
| 4 | Every tower SM actor's label/mesh/transform/bounds in 5.9 | P1 |
| 5 | The 3 live tower AudioVolumes' labels + settings (are the 2 "missing" reverb zones already there?) | P1 |
| 6 | The 5 live Home AudioVolume settings + brush extents + which RE_ asset each binds | P4 |
| 7 | Home prop→zone mapping (labels carry no zone id; actors sit at `[0,0,0]`) | P4 |
| 8 | Tower navmesh coverage/islands at z 0/100/200/280/1600/1721 in 5.9 | P3 |
| 9 | Whether the yard ground's source bounds make scale (25,20,1) correct | P2 |
| 10 | Whether the crane bay / roof barriers at z 1980 clear the roof geometry | P2 |
| 11 | Live material slot state on all 47 meshes + the D7 residuals | P7, M2 |
| 12 | Whether `SM_Tower_ShaftShell_V3` imports cleanly and renders both sides | W1, V1 |
| 13 | Whether `HZ_H1_Stairwell` should cover the H1 rect or the stairwell well only | P4 + D5b |
| 14 | Home furnishing asset list beyond §4.2 — the `geranium`/`sofa` class does not exist | D4 (W5b only if answered) |

---

## 9. First ten commands for the executing lane (after the owner answers D1–D7)

1. Create `_staging/roadmap/p1_8/{logs,json,shots,backup}` and copy `w18_run.ps1` → `p1_8_run.ps1`.
2. Run **P0**; paste `p0_baseline.json` into the receipt.
3. Run **P1** (tower census) — this replaces every 5.8 number in §2.
4. Run **P2** (shell + corridor rays) — this decides whether §6 exists at all.
5. Run **P3** (nav probe, reuse `w19/tower_nav_probe.py`).
6. Run **P4/P5** (Home census + envelope).
7. Run **P6** (four playerstart frames) and **Read** them.
8. Run **P7** (slot dump) and record the D7 residuals.
9. Answer the decisions with the probe JSONs in hand, then start **M0 → G1 → W1**.
10. Never save before W7T/W7H; never save both maps from one process.
