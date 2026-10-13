# Park buildings plan — `L_ParkNight`

**Lane:** read-only. No editor, no build, no `.uasset`, no `.umap` write.
**Written:** 2026-10-07. **Scope:** what can be REUSED to make `L_ParkNight` read as a 1979
Soviet park instead of a greybox, where it goes, what it costs, and what it breaks.

---

## 0. Artifacts, and which number came from which file

⛔ `L_ParkNight.umap` changed size repeatedly on 2026-10-07/08. **Every number below carries the
artifact it came from.** Do not mix a size from one artifact with a count from another.

| Artifact | Bytes | mtime | What it is |
|---|---|---|---|
| `Content\GrandpaNight\Maps\L_ParkNight.umap` | **670 033** | **2026-10-08 05:30:17** | **the live map, this session.** MD5 `10DA1A243DEA65113C161A02CCAD8207`. `git status --porcelain` on `Content/GrandpaNight/Maps` = **clean**, so it is the committed blob. |
| `Content\GrandpaNight\Maps\L_FactoryNight.umap` | 445 803 | 2026-10-07 18:26:54 | matches the size in `AGENTS.md` §4 |
| `Content\GrandpaNight\Maps\L_TowerNight.umap` | 219 867 | 2026-10-07 18:26:54 | matches |
| `Content\GrandpaNight\Maps\L_HomeDawn.umap` | 147 622 | 2026-10-07 18:26:54 | matches |
| `_staging\w13_park_census.json` | 171 644 | — | 314 actors, 289 `StaticMeshActor`, 47 distinct meshes, with `loc` + `aabb` for every mesh actor. **PREDATES the lamp pass** — see §1.2 |
| `_staging\nav_island_report.txt` | 10 602 | 2026-10-07 18:26:59 | the 21×21 navmesh receipt |
| `_staging\build\art_pass_park_v2.py` (2 201 lines) | — | — | the generator that authored the wall ring, gate, and canopy rings |
| `_staging\build\art_pass_park_v2_plan.txt` | — | — | the same run's human-readable placement plan |
| `Research\park_beyond_the_ring_2026-10-06.md` (468 lines) | — | 2026-10-06 | **prior art on the annulus.** §5.2/§5.3 there cover the OUTER FABRIC. This document does not repeat it; it covers buildings + the hiding mechanic + invalidation. Corrections to it in §2.3 |

⛔ **Only the park moved.** The other three maps carry exactly the sizes `AGENTS.md` §4 records, so
the "changed size four times today" history is a park-only history.

**Prior art exists and must not be duplicated.** `park_beyond_the_ring_2026-10-06.md` §5.1 already
argues the park should be "a walled garden inside a much larger public ground"; §5.2 already lists
the repositioning of the treeline / chain fence / `SM_Park_LampB` / `PH_street_seating` /
`PH_street_lamp_01`; §5.3 already lists the outer boundary, the taller fence family, the service
path, the pond and the distant lit façade as **not authorable from a `.umap` edit**. ⛔ **This
document deliberately does not re-litigate any of that.** Its job is the part that lane did not do:
**a building**, the **hiding mechanic's** geometry, and **what each placement costs**.

---

## 1. The instrument — and it is two-sided

### 1.1 What each word means here, and how it is established

| Term | How it is established | Strength |
|---|---|---|
| **exists on disk** | a file under `Content\Art\**\*.uasset` | **exact** — a directory listing cannot lie |
| **referenced by a level** | the asset name appears in that `.umap`'s bytes, bounded by non-identifier chars | **a ZERO IS EXACT. A positive is an upper bound.** |
| **placed in a level** | a distinct `ActorLabel` in that `.umap`'s **name table** | **exact, as a count of actors** |
| **which mesh an actor carries** | requires export-data resolution (FName indices) | **not established — see the caveat in §1.2** |

⛔ **Why the asymmetry, stated plainly because the project has been burned by it.** A UE package's
name table keeps **every name ever referenced**, so a positive byte count proves a *name* exists
and never proves how many actors carry it. But a **zero cannot be produced by a stale name**: no
import, no name-table entry, no inline property string means the level does not reference the asset
at all. ⛔ **So "0 hits" is a valid proof of absence and "2 hits" is not a proof of a count.**

### 1.2 The instrument, proved on controls first

Per `AGENTS.md` §2.4 / the "never report a zero without proving the instrument" rule, every sweep
below ran with positives and negatives on the same pass:

```
POSITIVE CONTROLS (must be > 0)
  L_ParkNight      BP_Threat_C_0=1  StaticMesh=1  PlayerStart=3  bytes=670033
  L_FactoryNight   BP_Threat_C_0=2  StaticMesh=1  PlayerStart=3  bytes=445803
  L_TowerNight     BP_Threat_C_0=2  StaticMesh=1  PlayerStart=3  bytes=219867
  L_HomeDawn       BP_Threat_C_0=2  StaticMesh=1  PlayerStart=2  bytes=147622

NEGATIVE CONTROLS (must be 0)   -- in L_ParkNight.umap
  SM_IndCatwalk            -> 0     (declared at _staging/geo/gen_factory_props.py:996;
                                     Get-ChildItem -Recurse -Filter *IndCatwalk* under Content\
                                     returns NOTHING, while the positive control
                                     SM_modular_factory_facade.uasset resolves at 3 441 415 B)
  ZZZ_NOT_A_REAL_NAME_9F3A -> 0
  ParkWallLamp             -> 0     (the brief's phantom: CONFIRMED, my own sweep)
  SM_Park_Bin              -> 0
  SM_Park_Boulder          -> 0
  SM_Tower_Metal           -> 0     (a LevelMats material; absent from the park, as expected)
```

**Name-table extraction.** The `.umap` name table is a run of length-prefixed identifiers. From
the live 670 033-byte park: **588 distinct identifier strings** (585 under a stricter matcher that
excludes `-`). That set is the actor-label namespace, and it is what makes a *count* possible where
a byte count cannot:

```
L_ParkNight  name-table actor census (this session, live .umap)
  ParkWall_*        17   [N0..N4 = 5, S0..S3 = 4, W0..W3 = 4, E0..E3 = 4]
  ParkLamp_*         7   [E0, N0, N1, N2, S0, S1, W0]
  Lamp_*             4   [Lamp_0 .. Lamp_3]
  AAA_Lamp_*        11
  AAA_Chain_*        6   [AAA_Chain_01 .. AAA_Chain_06]
  AAA_WallMoss_*    16
  AAA_Cover_*       36   AAA_Shrub_* 34   AAA_Treeline_* 23   AAA_Canopy_* 15
  AAA_ApronTree_*    8   Foliage_* 6   AAA_BarkLitter_* 6   AAA_Seat_* 5
  AAA_Dead_* 4  AAA_DeadTrunk_* 4  AAA_Kerb_* 9  AAA_Picnic_* 2  AAA_Planter_* 2
  AAA_RockMoss_* 2  AAA_TableSet_* 2
  Building|Kiosk|Shelter|Pavilion|Toilet|Hut  ->  0 in ALL FOUR maps
```

⛔ **That last line is the "buildings: genuinely none" finding, re-proved this session on all four
maps' name tables rather than inherited.** There is no actor of a building family anywhere in the
project's four levels.

⚠ **The census is 11 actors stale, and I can say exactly which 11.** Staleness test: **all 262
deduped `w13_park_census.json` labels are present in the live `.umap` name table — 0 missing**, so
the census is a strict subset, not superseded. The 11 labels the census never lists are `Lamp_0..3`
(4) and `ParkLamp_*` (7) — the lamp pass. ⛔ **Which mesh each of those 11 carries is UNVERIFIED:**
`SM_industrial_wall_lamp` is imported by the live park (2 bounded byte hits = one import entry) and
appears in **none** of the census's 47 meshes, so the only new actors are the only possible holders.
That is a strong inference, **not a measurement** — resolving it needs one `find_actors`/
census pass, which this lane may not run.

### 1.3 ⛔ A correction to the brief's own instrument warning

The brief says to re-measure with the 21×21 grid "**not** the pathfinder, which links **0/840** in
this park." **Measured, that premise is wrong for the artifact on disk.**

- `_staging\build\navdiag_islands.py:157` — the grid's link test is
  `fn = getattr(unreal.NavigationSystemV1, "find_path_to_location_synchronously", None)`,
  called at `:269` as `haspath(pts[a][0], pts[b][0])`. ⛔ **The 21×21 grid method IS the
  pathfinder.** There is no second, pathfinder-free island method in that script.
- `nav_island_report.txt:33 / :54 / :87 / :108` — **`840 tried, 840 linked (100 %)`** in the EDITOR
  world, the PIE world, and under both `pathfinding_context=THREAT` and `=NONE`.
- What actually failed on that run is `AIController.MoveToLocation`:
  `nav_island_report.txt:122-123` `TypeError: NativizeProperty: Cannot nativize 'bool' as
  'FilterClass' (ClassProperty)` — every `AI_MOVE` at `:121`, `:124`, `:128`, `:131`, `:135`,
  `:138`, `:142`, `:145` carries it.
- ⛔ **And `project_point_to_navigation` here does NOT take the zero-extent default that
  `AGENTS.md` §3 trap 6 warns about:** `navdiag_islands.py:52` `PROBE_EXTENT = 300.0`, applied at
  `:125`. So this report is not a victim of trap 6 either.

**What survives, and it is the operative instruction:** use `navdiag_islands.py` itself for
re-measurement, because its grid is exact and its arithmetic is short (§6.1). ⛔ **Do not pair its
output with a count from a different script** — `AGENTS.md` §3 trap 5's rule, and here the reason
is concrete: two different Python nav call shapes, one of which cannot nativize `FilterClass`.

---

## 2. Reusable geometry

### 2.1 The three columns, and what each one rules

- **Exists on disk** — may be placed by a `.umap` lane with no new asset and no import.
- **Referenced by `L_ParkNight`** — already imported into the level; placing it needs no new import.
- **Placed in `L_ParkNight`** — an actor exists today, with a measured position.

### 2.2 ⛔ The table that decides the plan

**Group A — building shells. This is the whole list, and it is one row.**

| asset | on disk | referenced by park | placed in park | verdict |
|---|---|---|---|---|
| ⛔ **a park building, kiosk, bus shelter or pavilion** | **none** | — | — | **does not exist. Not in any folder, not in any of the four maps.** The nearest thing is `SM_Gazebo`, which the project itself classes as *furniture in the plaza*, not a building. |
| `SM_Gazebo` | 36 359 B | **yes** | **1**, `(0,0,0)`, AABB ±395 cm, z 0–506 | the **only roofed mass in the park**, and it is *behind* the gate, 3 455 cm from the spawn |
| `SM_Carousel` | 77 409 B | yes | 1, `(0,0,0)`, AABB ±387 cm, z 0–540 | furniture |
| `SM_modular_factory_facade` | 3 441 415 B | **no** (2 hits in `L_FactoryNight` only) | 0 | ⛔ **the only building-wall asset anywhere in the project, and it is bound to the factory.** Reusable, but it carries factory materials and needs a scale audit |
| `SM_rollershutter_door` | 45 478 B | no (factory) | 0 | a door-sized building part |
| `SM_Home_Walls` / `SM_Home_Roof` / `SM_FactoryWall_v2` / `SM_Tower_*` (26 assets) | yes | **no** | 0 | other levels' architecture; the tower's is a 22 m industrial shell, wrong register |

**Group B — the wall ring and its furniture. Placed, and the reason the level has an edge at all.**

| asset | on disk | placed | measured |
|---|---|---|---|
| `SM_ParkWall` | **21 200 B, 1 file** | **17** | one mesh reused 17×: 8.1 × 0.8 × 2.2 m per segment (`art_pass_park_v2_plan.txt:9`). All 17 AABBs agree to the centimetre on inner faces X ±1760, Y −1110 … +1460, top z = 220. N wall at y = 1500, S at y = −1150, W at x = −1800, E at x = +1800 |
| `SM_large_iron_gate` | 1 202 401 B | 1 | `ParkGate` at `(0, −1150)`, AABB x[−148, 148] y[−1154, −1144] z[−1, 292] — **the gate sits in the south wall's own line** |
| `SM_Park_Chain` | 4 151 097 B, 22 files | 6 | `AAA_Chain_01..06` at y = **−2350**, x = −2000/−1200/−400/400/1200/2000. AABB width **152 cm** at a **400 cm** pitch ⇒ **248 cm gaps.** ⛔ It is not a fence; it is six isolated panels. `art_pass_park_v2.py:1042-1044` calls it "chain-link on the outer service edge behind the wall" |
| `SM_Park_Lamp` | 1 312 750 B, 4 files | 11 | `AAA_Lamp_01..04` at the ring's inner corners (±989.95, ±989.95); `AAA_Lamp_05..07` on the north wall at (−1200, 1500), (0, 1500), (1200, 1500); `AAA_Lamp_08..09` on the south wall at (±1200, −1150); `AAA_Lamp_10..11` on the side walls at (±1800, 400) |
| `SM_concrete_road_barrier` | 3 104 847 B | 2 | `ParkBarrier_A` (−620, −520), `ParkBarrier_B` (700, 480) — loose in the lawn, doing nothing |
| `SM_horse_statue_01` | 858 731 B | 1 | `Monument_Horse` `(0,0,0)` — **on the same origin as the gazebo and the carousel**, three meshes sharing a point |
| `SM_marble_bust_01` | 662 283 B | 1 | `Monument_Bust` **(−1650, −1650)** — outside the ring, in the SW corner, on the `TargetPoint` side |

**Group C — the free inventory. `SM_Park_Bin`/`SM_Park_Boulder` confirmed unreferenced by my own
sweep. Grouping as whole families, because the `__` split changes the number by 4–6× (§2.3).**

| family | top-level `.uasset` | **whole family** | files | park hits |
|---|---|---|---|---|
| `SM_Park_Bench` | 79 189 B | **3 293 928 B** | 23 | **0** |
| `SM_Park_Bin` | 193 387 B | **1 230 088 B** | 10 | **0** |
| `SM_Park_LampB` | 740 118 B | **928 477 B** | 4 | **0** |
| `SM_Park_Boulder` | 1 606 138 B | **7 205 950 B** | 5 | **0** |
| `SM_Park_RockA` / `SM_Park_RockB` | 168 438 / 207 278 B | **1 505 076 / 1 295 821 B** | 5 / 5 | **0 / 0** |
| `SM_Park_GrassA` | 88 963 B | **1 735 870 B** | 22 | **0** |
| `PH_street_lamp_01`, `PH_street_seating`, `PH_shrub_01` | 1 125 063 / 79 463 / 1 657 696 B | — | 1 each | **0 / 0 / 0** |
| `SM_Park_RockMoss` | — | — | 7 | 2 (placed) |

**Group D — what the ring already offers the hiding mechanic, at zero cost.**
`SM_ParkWall` ×17, `SM_Park_Chain` ×6, `SM_Park_BenchWood` ×6, `SM_Park_PlanterA/B/C/Clay` ×8,
`SM_concrete_road_barrier` ×2, `SM_Gazebo` ×1, `SM_Carousel` ×1, `SM_large_iron_gate` ×1.
⛔ **All 42 of these actors are already `AStaticMeshActor`s already in the level**, which is
exactly the shape the hiding spec's spot predicate iterates (§4.1). **The hiding mechanic can ship
on the geometry that exists today**, if and only if these meshes block `ECC_Visibility` — which is
the spec's own open `UNVERIFIED` item, not something this lane can settle.

### 2.3 Corrections to other documents

**(a) `park_beyond_the_ring_2026-10-06.md`.** Its §4.6 sizes are the **top-level `.uasset` only**.
That understates each family by 4–6× (table above). ⛔ **Which number is right for "is this asset
complete?" is UNVERIFIED** — whether `SM_Park_Bin.uasset` alone is the whole bin, or whether the
FBX import split geometry across ten separate packages, needs one editor import report. But its
**`315 .uasset` for `Content\Art\Park` + `Content\Art\PH_Props` is confirmed exactly** (254 + 61 =
315; 143 517 294 B + 47 140 592 B). Its **`SM_IndCatwalk` phantom is confirmed independently** —
§1.2 above. Its `PH_street_lamp_01` / `PH_street_seating` / `PH_shrub_01` sizes are **confirmed to
the byte**.

**(b) ⛔ `GameplayParkTests.cpp:41-48` — FIVE wrong provenance pointers, found because I had to re-read
one of them.** Every *value* in that header block is correct. **Every `art_pass_park_v2.py` line
number beside it is wrong**, shifted by +6 to +8:

| claim in the header | cited | **actual** | the actual line reads |
|---|---|---|---|
| Threat spawn (−2500, 1500) | `:253` | **`:261`** | `THREAT_SPAWN = (-2500.0, 1500.0)` |
| PlayerStart_0 (2100, −2100) | `:251` | **`:259`** | `PLAYER_START = (2100.0, -2100.0)` |
| TargetPoint_0 (−2100, −2100) | `:252` | **`:260`** | `TARGET_POINT = (-2100.0, -2100.0)` |
| Plaza / carousel / gazebo / statue at (0,0) | `:145-147` | **`:254`** | `PLAZA_X, PLAZA_Y = 0.0, 0.0` |
| plaza keep-out 560 cm | `:247` | **`:255`** | `PLAZA_KEEPOUT_CM = 560.0` |

⛔ **`:145-147` is the worst of the five**: it is a *prose comment about plants on the wall line*
(`SM_dry_branches_medium_01 (-1800,2) ON the west wall line x=-1800` … `A plant at y=1559 in a park
whose north wall is at y=1500 is outside the park`) — a reader who followed it to check the plaza
origin would find a warning about off-park geometry and **read it as confirmation**. ⛔ **`:247` is
`WALL_HALF_CM = … # = 40 cm`**, which has nothing to do with a 560 cm keep-out. This is
`AGENTS.md` §2.4's exact failure mode — *a pointer that lands on a comment in a file you are about
to argue about reads as confirmation.* ⛔ **`GameplayParkTests.cpp:179` repeats the same wrong
`:247`** in the `PlazaX/PlazaY` block. **Not fixed here — this lane owns no source file.**
Adjacent anchors verified correct in the same file: **`:250`** `GATE_X, GATE_Y = 0.0, -1150.0`,
**`:251`** `GATE_HALF_CM = 150.0`, **`:256`** `PLAZA_CORNER_LIGHT = 989.95`, **`:262`**
`THREAT_KEEPOUT_CM = 400.0`, **`:648-649`** `_in_plaza`, **`:652-653`** `_in_gate_corridor`.

---

## 3. New geometry versus repositioning — the boundary, plainly

⛔ **A `.umap` edit can move, rotate, scale, retag and re-parent an exported actor, and it can change
a material slot. It cannot author a `UStaticMesh`.** A mesh must exist in `Content/` first, which
means an FBX import, an editor-side operation, or a C++ asset. ⛔ **And no Python script can create
one by declaring a name** — `SM_IndCatwalk` is the standing proof, re-proved this session: declared
at `_staging\geo\gen_factory_props.py:996`, 0 hits in all four `.umap`s, **no file anywhere under
`Content\`**, while the positive control `SM_modular_factory_facade.uasset` resolves at 3 441 415 B.

| | Count | What it is |
|---|---|---|
| **Repositioning — free, pure `.umap`** | ~14 actor edits | move the 2 barriers, the bust, the 6 chain panels; thin and redistribute the shrub/moss/groundcover mass; **and place any of Group C's ~11 unused families** |
| **Placement of an unused family — free, pure `.umap`** | 0 new assets | `SM_Park_Bench`, `SM_Park_Bin`, `SM_Park_LampB`, `SM_Park_Boulder`, `SM_Park_RockA/B`, `SM_Park_GrassA`, `PH_street_seating`, `PH_street_lamp_01` are all **imported, complete, and 0-hit in all four maps** |
| **NEW GEOMETRY — required** | **1 mesh** | the building shell (§5) |
| **NEW GEOMETRY — not required here** | — | ⛔ the outer boundary, taller fence family, service path, pond and skyline stay in `park_beyond_the_ring_2026-10-06.md` §5.3. **Not restated, not re-scoped.** |

⛔ **And the honest cost of the one new mesh is bigger than the mesh.** A park building needs a
material. The project's rule (`AGENTS.md` §2.6, "no greyboxes") plus the fact that
`ingest_level_materials.py` already builds PBR materials (§8 of `AGENTS.md` §2.5, `TextureSampleParameter2D`
coordinate input is `UVs` in 5.8) means this is a **mesh + material + placement** job, not a
placement job. The facade reuse alternative in §5.3 trades that cost for a factory-material audit.

---

## 4. Where buildings go — and why not in the ring

### 4.1 The measured geography, and the one fact that drives everything

```
ground          SM_Ground_Park_Geo   AABB X[-6000, +6000] Y[-6000, +6000], z_top 7.1
wall ring       17 x SM_ParkWall     inner faces X ±1760, Y -1110 .. +1460, top z 220
                  -> 35.2 m x 25.7 m = 904.6 m2
ground area     120 m x 120 m       = 14 400 m2
                  -> the ring is 6.3 % of the floor; per axis 3.41 x (X) and 4.67 x (Y)
gate            ParkGate  (0, -1150), 295 cm wide, 292 cm tall
chain panels    y = -2350, x = -2000 .. +2000 at 400 cm pitch, 152 cm wide  -> 248 cm gaps
plaza           (0,0): SM_Gazebo + SM_Carousel + Monument_Horse all at the origin
PlayerStart_0   label "PS_Ignat"           ( 2100, -2100, 200)
PlayerStart_1   label "PlayerStart_PIEGate"(-2500,  4400, 124)
TargetPoint_0   label "TP_GrandpaSpawn"    (-2100, -2100, 200)
traverse        PlayerStart_0 -> gate  2305 cm   [art_pass_park_v2_plan.txt:83]
                gate -> plaza        1150 cm   [art_pass_park_v2_plan.txt:84]
                tightest on the first corridor: AAA_Seat_04_25 at 119 cm clear
```

⛔ **The ring does not enclose the play space, and it is not supposed to.**
`GameplayParkTests.cpp:1813-1819` says so in the project's own words: the design spawn is "in the
apron INSIDE the chain fence at y = -2350 … **It is deliberately NOT inside the ring**", and
`:1821-1823` names `PlayerStart_1` outside the ring on both axes as "the defect this measures".
⛔ **So "put buildings inside the ring" is the wrong plan twice over** — it is inside a space the
objective route never enters, and `park_beyond_the_ring_2026-10-06.md` §5.1/§5.2 already owns the
outer fabric. **The buildings belong on the traverse.**

### 4.2 The finding that should have stopped the last three art passes

**Every gameplay receipt for this park was taken from the spawn the test file calls the defect.**

`AGENTS.md` §4 records the park-pawn fix as proven: "`H_runH_allgn.log` logs
`player=(-2500,4400,100)` … so the pawn is at the authored PlayerStart and not a fallback", receipt
`79c43d0`. **That coordinate is `PlayerStart_1` = `PlayerStart_PIEGate` (−2500, 4400, 124)** —
`GameplayParkTests.cpp:1794` and `:1821-1827`.

⛔ **And `GameplayParkTests.cpp:1809-1811` cannot catch this.** It asserts
`PlayerStartX == DesignSpawnX` — **a constant compared with another constant** (`:1798-1799`). It
proves the file's anchor is the design spawn; it does not prove the game spawns there. The 360 s
night receipt, the cutscene receipt (`Research/evidence/pi_parknight_cutscene_2026-10-01.md`), the
24 831 `mode=1` anim count and the TTS drift figures were all observed from
**(−2500, 4400) — 2 940 cm north of the ring's north face, looking south.**

⛔ **Consequence, and it is the reason this level reads as a greybox:** from there the player sees
the ring's back wall edge-on with **5 061 cm of empty ground between the camera and the plaza**,
and 3 500 cm more before the ground's west edge. ⛔ **No amount of placement work inside the ring
can improve a screenshot taken from there.** The first acceptance step for anything in §5 is
therefore: **re-take one frame from `PS_Ignat` (2100, −2100, 200) facing the gate, and look at it.**

### 4.3 Alignment with the never-implemented hiding mechanic

`Research\hiding_mechanic_impl_spec_2026-10-07.md` is the contract. Re-read this session:

| spec line | requirement | consequence for placement |
|---|---|---|
| `:450-462` §3.4 | the spot predicate is **`StaticMesh->GetFName()` membership in `HideSpotMeshes`**, iterated over `TActorIterator<AStaticMeshActor>` — **mesh identity, never a placed actor**; and `find_actors(name=…)` filters on LABEL, so it must not be used | ⛔ **N different meshes need N names in one array. ONE mesh instanced N times needs ONE name.** This is the strongest single argument for one new mesh and many instances. |
| `:464-469` | the blocking mesh **must block `ECC_Visibility`**; if it does not, `Hidden` is *unfalsifiable* and the §5.4 test fails loudly rather than passing vacuously | ⛔ **a facade alone is not a hide spot.** An open-fronted shell is not either. The mesh needs a solid back and side. |
| `:103` §0.3, `:405` | `AttackDistance = 220.0f` is **LOS-blind**; hide therefore requires **`DistToPlayer > 220`**, not merely occlusion | ⛔ **a spot 100 cm behind a kiosk fails.** Spots must sit ≥ ~250 cm behind cover relative to *Grandpa's* reachable set. |
| `:443-448`, `:475-480` | `GNUIStatics.h:217-224` forbids a pixel readout; the state must be diegetic (breath, posture, subtitle) | ⛔ **the building must read as cover from across the plaza at night, by silhouette and light alone.** That is a *lighting* requirement on the new mesh, not a UI requirement. |
| `:841` #6, `:848` | open `UNVERIFIED`: "whether cover props actually block `ECC_Visibility`" | ⛔ **settles in PIE, not here.** Every candidate below is therefore provisional until §6.3's step 5 runs. |

### 4.4 The placements

**Constraint applied to all four: the `hide spot` column is the spot's position, and every candidate
must satisfy all four rows of §4.3.** Lattice arithmetic is §6.1.

| # | What | Position (x, y) | Rot / footprint | Hide spot? | Fits `HideSpotMeshes` by |
|---|---|---|---|---|---|
| **P1** | **the ticket kiosk — the gate-mouth building** | **(700, −1470)** | ridge ~NE (toward the spawn); 4.2 × 2.6 m footprint; ridge ≈ 3.4 m | ✅ **yes, and it is the first one the spec will enumerate** | new mesh, name #1 |
| **P2** | **the bus shelter — plaza edge, back to the west** | **(−876, 1195)** | open side south; 5.0 × 3.0 m; 280 cm off the north wall's inner face (y = 1460) | ✅ sits in the canopy-column gap between `AAA_Canopy_07` (−1168, 1160) and `AAA_Canopy_08` (−584, 1160), 295 cm clear of both | new mesh, name #2 |
| **P3** | **the service pavilion — south of the gate, on the traverse** | **(−980, −1620)** | opening NE, toward the gate; 3.6 × 2.6 m | ✅ covers the 2305 cm corridor at its midpoint | new mesh, name #3 |
| **P4** | **the transformer kiosk — the ring's dead corner** | **(1120, 1150)** | 2.2 × 2.2 m, flat | ⚠️ marginal — 310 cm to the nearest lattice column | **reuses nothing; optional** |

⛔ **Why two meshes, not one, despite §4.3's argument for one.** §4.3 argues that *per spot* one
mesh costs one name; it does not argue that different functions must share one mesh. P1 and P3 sit
on the **traverse** (open lawn, needs a small solid box, needs to read at 14 m) and P2 sits on the
**plaza edge** (needs to be wide enough to shelter behind, reads at 5–15 m). Two names in
`HideSpotMeshes` is the honest cost. ⛔ **A single "park shelter" mesh at two scales would be worse
art and no cheaper in code** — the array holds names, not instances.

**Repositioning that costs nothing (Group B):**

| Move | From | To | Why | Nav lattice |
|---|---|---|---|---|
| `Monument_Bust` | (−1650, −1650) — **outside** the ring, in a corner nobody walks | **(−430, −760)** — just inside the gate axis, **869 cm** from the origin (clear of the 560 cm plaza keep-out, `art_pass_park_v2.py:255`); 1 185 cm from `TargetPoint_0` | A bust on the gate approach is what the player actually sees; where it is, they do not | **233 cm** to the nearest sample (−600, −600); AABB 143 × 150 cm ⇒ **clear** |
| `AAA_Chain_01..06` | y = −2350, 6 panels with **248 cm gaps** | re-pitch to close the run, or leave them and accept they are debris | ⛔ `park_beyond_the_ring_2026-10-06.md` §5.2 already proposes moving them to a ±5800 perimeter. **This document does not re-scope that**; it only records that at y = −2350 they do not enclose anything | — |
| ~~`ParkBarrier_A` / `_B`~~ | (−620, −520) / (700, 480) | ⛔ **DEFERRED, not placed** | ⛔ The only version of this move that does anything is to funnel the **gate approach** — and `_in_gate_corridor` (`art_pass_park_v2.py:652-653`) is `abs(x) < GATE_HALF_CM + half`, i.e. **any barrier within 450 cm of x = 0 straddles the corridor** whose `2305 cm` length and `119 cm` tightest clearance are asserted by `plan.txt:83` and pinned by the chase-escape reachability test. ⛔ **A move that only matters if it is risky is not a free move.** It goes on the list when P1–P3 are measured, not before | — |

---

## 5. The visual brief

### 5.1 What a 1979 Soviet district park is, at night, in the rain

Not a walled garden — `park_beyond_the_ring_2026-10-06.md` §5.1 has this right and I will not
restate it. What is missing from that brief is the **building**, and the building is what the
brief's phrase *"darkness that has a shape"* is actually asking for. A treeline gives darkness a
*silhouette*. A lit window gives it a **scale**, and scale is the thing a greybox cannot fake.

Three period truths, all of which the current park violates:

1. **A Soviet park had a gatehouse.** A turnstile, a ticket kiosk, a porter's hut at the entrance —
   because the park had staff and a payroll. ⛔ The park has an **ornate iron gate** (292 cm tall,
   `ParkGate`) and **nothing behind it.** A 292 cm gate into nothing is the single most legible
   incompleteness in the level, and it is legible *because* it is the only built thing for 21 m.
2. **Public buildings in the USSR were lit at night and parks were not.** Kiosks, water towers,
   transformer huts and entrance arches carried a bulb; the paths did not. ⛔ The park has it
   exactly inverted today: **11 decorative globe lamps** (`AAA_Lamp_01..11`) plus 4 uprights plus
   7 sconces, and **not one lit opening**. Nothing in the level says *"people pass through here."*
3. **Shelter is period furniture, not a luxury.** A Soviet bus shelter is a steel tube frame with a
   roof and a back — and it is *solid enough to hide behind*, which is exactly the mechanic in §4.3.

### 5.2 What the player should see at the spawn

Standing at `PS_Ignat` **(2100, −2100, 200)**, facing the gate — the direction to the objective,
`(-2100, +950)`, heading ≈ 155°:

- **Immediately left and right:** two specimen trees at (2112, −2095) and (2112, −1420) — 12 cm and
  680 cm away in X (`art_pass_park_v2_plan.txt:215-222`, "the PlayerStart->gate traverse is the
  most-seen"). **The spawn is framed by trees.**
- **Ahead:** **2 305 cm of nothing** (`art_pass_park_v2_plan.txt:83`, and the straight line from
  (2100, −2100) to the gate is exactly 2 305), then a 2.2 m wall with a gap in it. Two more tree
  pairs at x = 1248 stand at the far side of the void.
- **Above the wall:** a treeline and an overcast sky. No roof, no window, no silhouette that is not
  a tree.

⛔ **That is the greybox, stated as a view rather than as a verdict.** It is not that the level has
too little in it — it has **289 mesh actors**. It is that the player's *entire* first minute of
framing contains **no built mass**, and the one built mass in the level (the gazebo) is behind them.

### 5.3 ⛔ The ONE change with the highest visual return

> **Build the ticket kiosk at P1 — (700, −1470) — and give it one lit window.**

Not "buildings". One. The argument is arithmetic, not taste:

- **It is the only placement that changes the spawn frame.** P1 sits **1 535 cm** from `PS_Ignat`, on
  the line to the gate, and **770 cm** beyond the gate itself. It replaces 2 305 cm of empty ground
  in the player's opening shot with a mass. P3 is **3 117 cm** away and P2 **4 440 cm** — neither is
  in that frame at all.
- **It repairs the one built thing that exists.** The gate is 292 cm tall and leads nowhere. A kiosk
  770 cm beyond it, on the axis, gives the gate **something to be the entrance to** — for the cost
  of one mesh, and *without touching the gate itself*.
- **It is the cheapest possible light.** A single emissive plane behind a hole in a 4.2 m box does
  more for legibility than any amount of extra geometry, because the park's problem is not that the
  player cannot see — it is that the player sees **no evidence of human occupation**. ⛔ And it
  also satisfies §4.3's diegetic rule: a window is not a HUD readout, it is the game's own way of
  saying *somebody is here*.
- **It is one name in `HideSpotMeshes`.** Per §4.3's first row, one mesh → one entry → **the hiding
  mechanic acquires its first spec-conformant spot without a second asset.**
- **It is the cheapest to re-bake.** §6.1 puts it 288 cm from the nearest navmesh sample column and
  on flat, unenclosed ground — the smallest navmesh delta of the four placements.

⛔ **And what it is not.** One kiosk does not make a park. It makes a **frame**: it proves the level
can hold a building, at the right scale, at the right place, and it gives the second and third
placements a precedent instead of an argument. ⛔ **If the kiosk's frame from `PS_Ignat` does not
read, the other three will not either** — and the next thing to fix is the ground's material and
the fog, not more buildings.

---

## 6. Invalidation cost per placement

### 6.1 The navmesh receipt, and the exact reason most placements are cheaper than they look

`nav_island_report.txt:32-36` (EDITOR) and `:86-90` (PIE) read `441/441 on-mesh (100 %)`,
`840 tried, 840 linked (100 %)`, `ISLANDS=1 sizes=[441]`, island AABB `x=[-5928, 5928]
y=[-5928, 5928] z=[20, 20]`.

⛔ **The exact lattice, read from the generator — not inferred from the ±5928 AABB, which is the
AABB of *projected* points and is not the sample grid:**

```
_staging/build/navdiag_islands.py:50   HALF = 6000.0          # NavMeshBoundsVolume_0, -6000..6000
_staging/build/navdiag_islands.py:51   GRID_STEP = 600.0
_staging/build/navdiag_islands.py:52   PROBE_EXTENT = 300.0   # NOT the zero-extent trap
_staging/build/navdiag_islands.py:240  n = int((2*HALF)/GRID_STEP) + 1  = 21
_staging/build/navdiag_islands.py:244  raw = (-HALF + gx*GRID_STEP, -HALF + gy*GRID_STEP, GROUND_Z)
```

⛔ **So the 441 samples are exactly `(x, y) ∈ {−6000, −5400, −4800, …, +5400, +6000}²`** — every
600 cm, both axes, 21 × 21. ⛔ **And `840 = 20 × 21 × 2` — the edges of that lattice tile the entire
120 m ground with 600 cm cells**, so there is no interior square metre of the park that no receipt
edge passes through. ⛔ **"A placement between samples is free" is therefore FALSE as a general rule,
and I am not going to hand the engine lane a false green.**

**What the three numbers actually respond to:**

| The number | It moves iff | Per placement (lattice distance **computed this session**, not estimated) |
|---|---|---|
| `441/441 on-mesh` | a footprint **contains a lattice point** | P1 (4.2 × 2.6 m at 700, −1470): nearest **(600, −1200) at 288 cm** — half-extents 210 × 130 ⇒ **clear.** P2 (5.0 × 3.0 at −876, 1195): nearest **(−600, 1200) at 276 cm** ⇒ **clear.** P3 (3.6 × 2.6 at −980, −1620): nearest **(−1200, −1800) at 284 cm** ⇒ **clear.** Bust move (143 × 150 cm at −430, −760): nearest **(−600, −600) at 233 cm** ⇒ **clear.** P4 (2.2 × 2.2 at 1120, 1150): nearest **(1200, 1200) at 94 cm** ⇒ ⚠️ **INSIDE the footprint — `441` would drop to 440** |
| `840/840 adjacency` | a footprint makes a lattice edge **impassable with no detour** — i.e. it spans more than the free width of a 600 cm cell, or joins existing geometry into a cut | ⛔ **all four:** each footprint crosses at least one lattice edge. But all four are **freestanding on open flat ground**, so the agent routes around with ≥ 90 cm clearance (agent radius 44, `nav_island_report.txt:13`/`:67`). **No cut is created ⇒ the links should hold.** ⛔ *Predicted, not measured* — a prediction is not a receipt |
| `ISLANDS=1` | enough links break to **sever** the plane | **none of the four.** A 4–5 m kiosk cannot cut a 120 m ground. ⛔ Only P4's dropped sample is even a candidate |

⛔ **And `Config\DefaultEngine.ini:869` is `bForceRebuildOnLoad=True`** — re-read this session,
file is **919 lines**, `:871` is `[/Script/NavigationSystem.NavigationSystemV1]`, `:916` is
`!SupportedAgents=ClearArray`, `:917` carries `AgentRadius=44.000000, AgentHeight=192.000000`.
⛔ **So the bake re-runs automatically on load after any geometry change. The receipt is *always*
invalid after a build edit; the only question is whether the three numbers move.** ⛔ **And note
`bCanCrouch=False` at `:917`** — the authored agent cannot crouch, so a hide spot must work for a
standing agent; that constrains cover height to ≥ ~192 cm of solid.

### 6.2 The `GameplayParkTests.cpp` constants, and which are at risk

| Constant | Line | Value | At risk from |
|---|---|---|---|
| `ParkWallWestX` / `ParkWallEastX` | `:142-143` | −1760 / +1760 | **nothing in §4.4 touches the ring.** No proposed placement is inside the wall. ✅ **SAFE** |
| `ParkWallSouthY` / `ParkWallNorthY` | `:146-147` | −1110 / +1460 | same ✅ **SAFE** |
| `ParkShortAxisCm` / `ParkLongAxisCm` | `:150` / `:153` | 2570 / 3520 | derived from the four above ✅ **SAFE** |
| `ThreatSpawnX/Y` | `:167-168` | −2500 / 1500 | ✅ **SAFE** |
| `PlayerStartX/Y` | `:171-172` | 2100 / −2100 | ✅ **SAFE** — nothing moves `PS_Ignat` |
| `TargetPointX/Y` | `:175-176` | −2100 / −2100 | ✅ **SAFE** |
| `PlazaX/PlazaY` | `:180-181` | 0 / 0 | P2 is 1 445 cm from the origin; the 560 cm keep-out is clear ✅ **SAFE** |
| `FGNParkSpawnAnchorIsTheDesignStartTest` | `:1798-1827` | constant-vs-constant | ⛔ **UNBROKEN BY PLACEMENT — AND IT COULD NOT CATCH THE SPAWN DEFECT EITHER. See §4.2.** ⚠️ **P3's move of `Monument_Bust` to (−430, −760) is 1 185 cm from `TargetPoint_0`; no assertion in the file reads the bust.** ✅ SAFE |

⛔ **So the placement set costs `GameplayParkTests.cpp` nothing.** The file's own correction at
`:1781-1787` — *"the suite was asserting the right anchor against a level that was not using it"* —
remains true after every placement in §4.4, and remains untested by it.

### 6.3 The framing / PIE receipts, and the re-measurement order

⛔ **Every park gameplay receipt is from `PlayerStart_1` (−2500, 4400, 124)** (§4.2). From that
camera, a 1 490-cm kiosk at 6 970 cm is a small bright dot behind a wall. ⛔ **The existing receipts
cannot show the work either way — they are not evidence about it in either direction.**

| # | Step | Kills | Why in this order |
|---|---|---|---|
| 1 | **one frame from `PS_Ignat` (2100, −2100, 200) facing the gate**, before any geometry | nothing | ⛔ **Do this first.** It is the cheapest measurement in the whole plan and it is the only one that shows whether P1 is needed at the proposed scale. The whole §5 argument rests on a view nobody has taken |
| 2 | **spawn-provenance receipt**: one PIE run logging the player's actual start position | the `H_runH_allgn.log` / `79c43d0` "fix proven at the authored PlayerStart" claim | ⛔ **Until this is re-measured, AGENTS.md §4's park-pawn row is contradicted by its own receipt.** Either the spawn move did not take, or the receipt predates it |
| 3 | build + `navdiag_islands.py` re-run after P1–P3 | the navmesh receipt | §6.1 gives the predicted values; the run is the receipt. ⛔ **Expect `441/441`, `840/840`, `ISLANDS=1` to be unchanged, and treat unchanged as "no information", not as "verified"** |
| 4 | `GameplayParkTests.cpp` suite | nothing | §6.2: expected green. ⚠️ **A green run here is a statement about the constants, not about the level** |
| 5 | **`ECC_Visibility` occlusion probe** on the P1–P3 meshes, per the hiding spec `:464-469` | the hiding spec's open item `:841` #6 | ⛔ **This is the one gate that decides whether the buildings are hide spots at all.** It needs a bake and a PIE trace; this lane may not run it |
| 6 | collision audit on the new mesh at actor scale | `AGENTS.md` §2.2 | ⛔ Place the kiosk beside the 164 cm player capsule before shipping it. The scale trap is invisible to bounds checks and this is a new mesh |

### 6.4 One-line cost table

| Placement | navmesh | `GameplayParkTests.cpp` | existing receipts | new work |
|---|---|---|---|---|
| **P1 kiosk (700, −1470)** | predicted unchanged | unchanged | **all void** (wrong spawn) | 1 mesh + 1 material + 1 window emissive |
| **P2 shelter (−876, 1195)** | predicted unchanged | unchanged | all void | 1 mesh + 1 material |
| **P3 pavilion (−980, −1620)** | predicted unchanged | unchanged | all void | 1 mesh + 1 material |
| **P4 kiosk (1120, 1150)** | ⚠️ **`441 → 440`** | unchanged | all void | 1 mesh + 1 material — **and it is the only one that touches a receipt** |
| bust move | unchanged | unchanged | all void | 1 transform |
| barrier moves | unchanged | unchanged | all void | 2 transforms |

---

## 7. New geometry vs. reusing `SM_modular_factory_facade` — the one real fork

⛔ **`SM_modular_factory_facade.uasset`, 3 441 415 B, `Content\Art\PH_Industrial\`** — the only
building-wall asset in the project. `0` hits in `L_ParkNight`, `2` in `L_FactoryNight`.

| | New park mesh | Reuse `SM_modular_factory_facade` |
|---|---|---|
| Built to fit | 4–5 m, open front, **solid back** — §4.3's `ECC_Visibility` clause needs a solid surface; a modular factory facade is a *facade*, i.e. a face | ⛔ an open facade may leave the spot **non-blocking**, which per spec `:464-469` makes `Hidden` unfalsifiable and the §5.4 test fail |
| Material | authored | ⛔ carries factory materials → needs a new instance anyway, so the material cost is **identical** and the only thing saved is the mesh |
| Scale audit | none | ⛔ `AGENTS.md` §2.2 — must be checked against the 164 cm capsule; the factory's scale is `UNVERIFIED` |
| Register | a 1979 park kiosk, correct | an industrial shed, wrong — but Soviet municipal *service* buildings genuinely were industrial |

⛔ **Recommendation: author one new mesh.** The saving from reuse is one mesh; the costs are a
blocking-geometry risk that the hiding spec explicitly calls out as fatal-if-wrong, a scale audit,
and a material instance either way. ⛔ **And record the reuse as the fallback** if the mesh lane runs
out of budget — with the explicit caveat that §4.3's occlusion clause then becomes the first thing
to re-verify.

---

## 8. What this lane did NOT do

1. **No `.umap` edit, no build, no editor, no `Config\` write, no `Content\` write.** One file
   written: this one.
2. **No new geometry authored.** §4.4's three meshes are *proposals*; the `.umap` boundary in §3 is
   why.
3. **No per-actor mesh resolution.** ⛔ Which mesh each of the 11 post-census lamps carries is
   **UNVERIFIED** (§1.2) — it needs one census pass.
4. **No `ECC_Visibility` probe.** The hiding spec's open item `:841` #6 stands; every placement in
   §4.4 is provisional until §6.3 step 5.
5. **No nav re-run.** §6.1's table is a *prediction* from the lattice arithmetic and is labelled as
   such. ⛔ **A prediction is not a receipt**, and unchanged numbers would not be one either.
6. **No render.** ⛔ §5.3's central claim — that the spawn frame contains no built mass — is derived
   from **measured positions and the ring's measured AABBs**, not from an image. It should be
   confirmed with step 1 of §6.3 before the mesh lane commits to anything.
7. **The outer fabric is not re-scoped.** `park_beyond_the_ring_2026-10-06.md` §5.1–§5.3 owns the
   perimeter, the service path, the pond and the skyline. Only its §4.6 asset sizes are corrected
   here (§2.3).