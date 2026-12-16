# GAP-20 — `L_ParkNight` buildings plan: audit + executable lane brief

**Lane:** L10 (w24 audit, GAP-20). **Date:** 2026-12-16. **Root:** `E:\GNight`.
**Plan audited:** `Research/park_buildings_plan_2026-10-07.md` (540 lines / 41 994 B).
**ROADMAP row:** `docs/ROADMAP.md:715` (GAP-20), render-provenance rule `docs/ROADMAP.md:713` (GAP-18).
**Writable file of this lane:** this file only. Everything else was read-only; no plan, ROADMAP, Source,
Config, Content or asset was modified. No editor/UBT/Blender/REAPER was launched.

Every number below is either **measured this session** (with `path:line`) or labelled **plan** (a value
quoted from the plan, not re-measured). Where the plan's own line is stable across both copies it is
cited as the plan's line; the plan's numbers are not converted into measured facts.

---

## 1. Plan gist — concrete deliverables

The plan is a read-only design brief written 2026-10-07 (`Research/park_buildings_plan_2026-10-07.md:3-5`).
It deliberately does not restate the outer-fabric prior art (`park_beyond_the_ring_2026-10-06.md` §5.1–§5.3,
which owns the perimeter/service path/pond/skyline — plan `:29-35`, `:539-541`). Its deliverables are a
building shell, the hiding-geometry geometry, and per-placement invalidation costs.

### 1.1 Buildings / meshes / placements (all plan values, not measured)

| Id | Deliverable | Dimensions / form | Placement (x, y) | Hide spot / function | Plan line |
|---|---|---|---|---|---|
| **P1** | Ticket kiosk (gate-mouth building) — the single highest visual return | 4.2 × 2.6 m footprint; ridge ≈ 3.4 m; ridge ≈ NE toward spawn; open front, **solid back and sides**; one lit window (emissive plane behind a hole, 4.2 m box) | **(700, −1470)** | Yes — first spec-conformant hide spot; one new mesh / name #1; 1 535 cm from the old `PS_Ignat`, on the line to the gate, 770 cm beyond the gate; one lit window is the diegetic "somebody is here" | `:325`, `:389-408`, `:511` |
| **P2** | Bus shelter — plaza edge, back to west | 5.0 × 3.0 m; open side south; 280 cm off the north wall's inner face (y = 1460); 295 cm clear of `AAA_Canopy_07` (−1168, 1160) and `AAA_Canopy_08` (−584, 1160) | **(−876, 1195)** | Yes — wide enough to shelter behind; reads 5–15 m; new mesh / name #2 | `:326` |
| **P3** | Service pavilion — south of the gate, on the traverse | 3.6 × 2.6 m; opening NE toward the gate; covers the 2 305 cm corridor at its midpoint | **(−980, −1620)** | Yes; new mesh / name #3; 3 117 cm from old spawn | `:327`, `:393-395` |
| **P4** | Transformer kiosk — ring dead corner (optional) | 2.2 × 2.2 m, flat | **(1120, 1150)** | Marginal hide spot — 310 cm to nearest lattice column; navmesh: nearest lattice point (1200,1200) at 94 cm is inside the footprint ⇒ `441 → 440`; "reuses nothing; optional" | `:328`, `:447`, `:498` |
| — | New building shell (general) | — | — | **No park building/kiosk/shelter/pavilion exists anywhere**; Group A is one row: none | `:97`, `:149-158` |

**Mesh-count conflict inside the plan (must be resolved before Stage 1):** §3 says new geometry required =
**1 mesh** (the building shell) (`:244`); §4.4 assigns **new mesh #1, #2, #3** to P1/P2/P3 (`:325-327`);
§4.4's own paragraph says **two names** in `HideSpotMeshes` is the honest cost (`:330-335`); §5.3 says P1
is **one name** (`:405`); §7's recommendation is **author one new mesh** (`:516`). The plan never
reconciles these; the lane must pick one count before authoring.

### 1.2 Repositioning (free, `.umap` edits only — plan values)

- `Monument_Bust`: (−1650, −1650) → **(−430, −760)** — just inside the gate axis, 869 cm from origin
  (clear of the 560 cm plaza keep-out), 1 185 cm from `TargetPoint_0`; AABB 143 × 150 cm; nearest nav
  sample (−600,−600) at 233 cm — clear (`:341`, `:447`).
- `AAA_Chain_01..06`: at y = −2350 six panels, 248 cm gaps; not a fence; re-pitching is deferred to the
  outer-fabric prior art (`:166`, `:342`).
- `ParkBarrier_A/_B`: **DEFERRED, not placed** — any barrier near x = 0 straddles `_in_gate_corridor`
  (`abs(x) < GATE_HALF_CM + half`) at risk to the 2 305 cm corridor and 119 cm tightest clearance
  (`:343`).
- Free unused families (Group C, 0 park hits at plan time): `SM_Park_Bench`, `SM_Park_Bin`,
  `SM_Park_LampB`, `SM_Park_Boulder`, `SM_Park_RockA/B`, `SM_Park_GrassA`, `PH_street_seating`,
  `PH_street_lamp_01` (`:172-184`, `:243`).

### 1.3 Materials, collision, hiding, cost

- **Material:** a park building needs its own material — "no greyboxes" rule + PBR ingest; the job is
  **mesh + material + placement**, not placement alone (`:247-251`). Reusing `SM_modular_factory_facade`
  saves only the mesh but needs a new material instance anyway, carries a scale audit, and an open
  facade may fail the blocking-visibility clause; **recommendation: author one new mesh**, facade reuse
  recorded as fallback with the occlusion clause re-verified first (`:504-520`).
- **Collision / hiding contract (plan §4.3):** plan relies on `Research/hiding_mechanic_impl_spec_2026-10-07.md`
  §3.4 (`HideSpotMeshes` mesh-identity predicate over `AStaticMeshActor`s; spec `:452`), the blocking
  mesh **must block `ECC_Visibility`** (`:464-469`), spots must sit **≥ ~250 cm** behind cover because
  `AttackDistance = 220.0f` is LOS-blind (`:103`, `:405`, `:314`), the state must be diegetic
  (silhouette/light, not a UI readout) (`:315`), and `ECC_Visibility` blocking is an open `UNVERIFIED`
  item (`:841` #6, `:848`, plan `:316`).
- **Visual brief §5:** 1979 Soviet park at night/rain — (1) a park had a gatehouse; the 292 cm ornate
  iron gate currently leads to nothing (`:358-361`); (2) public buildings were lit at night and parks
  were not — the park has 11 globe lamps and zero lit openings (`:362-365`); (3) a Soviet bus shelter is
  solid enough to hide behind (`:366-367`). P1 is the one change with the highest return: replace
  2 305 cm of empty ground in the opening shot with a mass + one lit window (`:377-408`; "if the
  kiosk's frame from `PS_Ignat` does not read, the other three will not either — next thing to fix is
  ground material and fog, not more buildings" `:412-414`).
- **Navmesh invalidation (§6.1):** lattice is exactly 21 × 21 samples at 600 cm step over ±6000 cm
  (`HALF = 6000.0`, `GRID_STEP = 600.0`, `PROBE_EXTENT = 300.0`; `:429-437`); 441/441 on-mesh,
  840/840 adjacency, `ISLANDS = 1` (`:422-424`). Plan's arithmetic: P1 288 cm clear, P2 276 cm clear,
  P3 284 cm clear, bust 233 cm clear, P4 94 cm **inside** footprint (`:447`). All four cross a lattice
  edge but are freestanding on open flat ground so the agent detours with ≥ 90 cm clearance — these are
  **predictions, not receipts** (`:448`, `:486`); `ISLANDS=1` unchanged for all four (`:449`).
  `bForceRebuildOnLoad=True` re-bakes automatically on load (`:451-455`), and the plan's config snapshot
  was `DefaultEngine.ini` 919 lines, `:869` rebuild flag, `:871` NavigationSystemV1, `:916` ClearArray,
  `:917` 44/192 with `bCanCrouch=False` (`:451-457`).
- **Cost / effort (the plan's own numbers, not wall-clock): §6.4 table**
  (`:491-500`): P1 = **1 mesh + 1 material + 1 window emissive**; P2 = **1 mesh + 1 material**;
  P3 = **1 mesh + 1 material**; P4 = **1 mesh + 1 material** and it is the only one touching a receipt;
  bust move = **1 transform**; barrier moves = 2 transforms (deferred). §3 also gives ~14 free
  repositioning edits and 11 unused free families (`:240-246`). **The plan contains no wall-clock time
  estimates**; any duration in the staged table below is a lane-planning estimate marked "not measured".
- **Re-measurement order (§6.3):** (1) one frame from `PS_Ignat` before geometry; (2) spawn-provenance
  PIE receipt; (3) build + `navdiag_islands.py` after placements; (4) `GameplayParkTests`; (5)
  `ECC_Visibility` probe; (6) collision audit at actor scale beside the 164 cm player capsule
  (`:482-489`).

---

## 2. Current park state vs the plan (measured 2026-12-10 / 2026-12-16)

Sources: latest park census `_staging/roadmap/w23/editor/park_census_20261210_183254.json`
(2026-12-10, 492 750 B; map asserts all three ways pass), `_staging/roadmap/w23/w23_editor_receipt.md`,
`_staging/roadmap/w23/editor/park_art_frames_20261210_184530.json`, the census JSON itself, asset
listing under `Content/`, `Source/GrandpaNight/Tests/GameplayParkTests.cpp`, `Config/DefaultEngine.ini`,
and git history.

### 2.1 The map moved after the plan — two park-layout commits (2026-11-03)

The plan's live artifact was `L_ParkNight.umap` **670 033 B** (2026-10-08 05:30:17; plan `:16`).
**Measured now:** `Content/GrandpaNight/Maps/L_ParkNight.umap` is **597 245 B**, mtime 2026-12-09
16:32, clean in `git status`; `git cat-file -s HEAD:...` = 597 245. History
(`git log --format='%h %ad %s' --date=iso -- Content/GrandpaNight/Maps/L_ParkNight.umap`):
`4b69330` 2026-11-03 17:14:56 "w76: make the park playable - spawn inside, gate open, antagonist
inside, navmesh re-baked" (map 669 675 → 669 981 B); `d040d8a` 2026-11-03 19:52:39 "Park: spawn in
the doorway, court cleared, and the antagonist moved off the spawn" (669 981 → 670 005 B); then 5.9
resave `ce1fa9e` 2026-12-07 and w18 `6950778` 2026-12-09. The current 597 245 B is therefore four
commits past the plan's snapshot.

### 2.2 Delta table (plan value vs measured now)

| Item | Plan (2026-10-07) | Measured now | Evidence | Verdict |
|---|---|---|---|---|
| `PlayerStart_0` `PS_Ignat` | (2100, −2100, 200) (`:268`, `:371`); plan §4.2 says all receipts came from `PlayerStart_1` (−2500, 4400) | **loc (0, −1000, 103.1), yaw 90** — inside the doorway, facing the plaza (north) | census `playerstarts[0]` (label `PS_Ignat`, name `PlayerStart_0`); `GameplayParkTests.cpp:47`, `:2100-2108`; `:2165-2184` (spawn must be inside ring and inside doorway X[−165..165]) | **STALE — plan's spawn frame invalid** |
| `PlayerStart_1` `PlayerStart_PIEGate` | (−2500, 4400, 124) (`:269`) | (−2500, 4400, 124) | census `playerstarts[1]`; `GameplayParkTests.cpp:50`, `:2102` | unchanged |
| `TargetPoint_0` `TP_GrandpaSpawn` | (−2100, −2100, 200) (`:270`) | (−2100, −2100, 200) | census actor `TargetPoint_0`; `GameplayParkTests.cpp:216-217` | unchanged |
| Wall ring | 17 `SM_ParkWall`, inner faces X ±1760, Y −1110…+1460, top z 220 (`:164`, `:261`) | 17 `SM_ParkWall`; inner faces X[−1760,1760], Y[−1110,1460]; e.g. `ParkWall_N0` aabb y 1460..1540, `ParkWall_S*` y −1190..−1110 | census actor AABBs; `GameplayParkTests.cpp:156-161` | unchanged |
| `ParkGate` | `(0, −1150)` in the south wall's own line; 295 cm wide × 292 cm tall (`:165`, `:265`) | `ParkGate` = `StaticMeshActor_15`, mesh `SM_large_iron_gate`, loc **(−147.5, −1297.5, 0)**, aabb x[−151.083, −141.349], y[−1445.005, −1149.995], z[−0.788, 292.078] — gate leaf **swung open south** along Y at x ≈ −147 | census `ParkGate` actor; doorway X[−165..165] in `GameplayParkTests.cpp:212-213` | **STALE — gate geometry moved** |
| 11 lamp housings | `SM_Park_Lamp` placed **11** (`:167`) | **4** `SM_Park_Lamp` (scale 1.808, `AAA_Lamp_01..04`) + **7** `SM_industrial_wall_lamp` (`AAA_Lamp_05..11`); 11 PointLights (`Lamp_0..3`, `ParkLamp_*`); 22 lamp props total | census mesh histogram; w23 receipt `:183` | plan's mesh row stale (4+7 split); AAA_Lamp_01..11 count holds |
| Chain panels | 6 `SM_Park_Chain` at y = −2350, x = ±400, ±1200, ±2000; AABB width 152 cm (scale 0.793) | identical: 6 actors `AAA_Chain_01..06`, y = −2350, same x, scale 0.793 | census | unchanged |
| Barriers / horse / gazebo / carousel / bust | barriers (−620,−520)/(700,480); horse, gazebo, carousel at (0,0,0); bust (−1650,−1650) (`:155`, `:168-170`) | identical; `SM_Gazebo` scale 100 AABB ±395 z 0–506; `SM_Carousel` scale 100 ±387 z 0–540; horse scale 10; bust scale 4; barriers scale 1 | census | unchanged |
| Buildings | **none** in any folder or any of four maps (`:97`, `:149-158`) | **still none.** 314 actors / 289 StaticMeshActors / 0 null meshes / 0 per-actor errors; 49 distinct `mesh` values incl. `None`, none building-like; labels/meshes matching Kiosk/Shelter/Pavilion/Toilet/Hut/Building/Door/Hide = 0; `Content/` filename search for kiosk/shelter/pavilion/building/hut/toilet/gatehouse/busstop = 0 files; `Content/Art/Park` has 260 files (SM_Gazebo, SM_Carousel, SM_ParkWall are the only built structures; no building asset) | w23 receipt `:22`, `:172-187`; census summary + actor scan; Glob `Content/Art/Park/**/*`; `find Content` search | **unchanged — the plan's Group A "none" is still true** |
| Reusable asset sizes | Gazebo 36 359; Carousel 77 409; ParkWall 21 200; iron gate 1 202 401; modular facade 3 441 415; rollershutter 45 478 (`:153-167`, `:506`) | identical bytes on disk (mtime 2026-12-06 19:56–19:58, 5.9 resave) | `stat` on the six assets | unchanged |
| Group C free families | Bench/Bin/LampB/Boulder/RockA/B/GrassA/PH_street_* imported, 0 hits (`:175-184`) | none of `SM_Park_Bench`, `SM_Park_Bin`, `SM_Park_LampB`, `SM_Park_Boulder`, `SM_Park_RockA/B`, `SM_Park_GrassA`, `PH_street_lamp_01/PH_street_seating/PH_shrub_01` appears in the current census mesh histogram | census mesh histogram (49 values) | still 0 placed |
| Hide mechanic | Plan §4.3 assumes a **never-implemented** hiding spec: `HideSpotMeshes` mesh-name array over `AStaticMeshActor`s, mesh must block `ECC_Visibility` (`:308-316`, spec `:452`) | `HideSpotMeshes` has **0 hits in `Source/`** (only in spec line 452). Implemented hide is `AGNHideVolume` (query-only Pawn-overlap box, default extent 90×90×110 cm; `GNHideVolume.cpp:18`, `:23`, `:26`; `GNHideVolume.h:33-46`), `AGNCharacter::IsHiding` (`GNCharacter.h:284`), threat checks `!Player->IsHiding()` (`GNThreat.cpp:2592`), HUD reads it (`GNHudWidget.cpp:754`); `GNVerbDriver.cpp:1333` traces `ECC_Visibility`. **No `AGNHideVolume` actors exist in `L_ParkNight`** (census class histogram has 13 classes, none Hide; labels containing Hide = 0) | `rg HideSpotMeshes Source`; census class histogram; files above | **plan's hide-spot contract superseded** — see §3 legal path |
| Nav config | ini 919 lines; `:869` rebuild=True; `:871` section; `:916` ClearArray; `:917` 44/192; `bCanCrouch=False` (`:451-457`) | `DefaultEngine.ini:929` `bForceRebuildOnLoad=True`; `:931` `[/Script/NavigationSystem.NavigationSystemV1]`; `:976` `!SupportedAgents=ClearArray`; `:977` AgentRadius 44.000000, **AgentHeight 196.000000**, AgentStepHeight 45.000000, `bCanCrouch=False`, `bCanJump=False` | `rg`/Read `Config/DefaultEngine.ini:929-977` | pointers moved; **agent height is 196, not 192** |
| Park navmesh receipt | `_staging/nav_island_report.txt` (10 602 B, mtime 2026-10-17 15:14) reads 441/441, 840/840, ISLANDS=1 (`:422-424`, `:429-435`) | **not re-run this session**; w23 re-ran only `L_TowerNight` nav (w23 receipt §3 `:231-285`). Park navmesh is UNVERIFIED against the current map | w23 receipt `:23`, `:231-285` | re-baseline in Stage 0 |
| Park render state | plan §8 item 6: no render; §5.3 spawn-frame claim derived from positions, not an image (`:536-538`) | w23 has **5 park frames** judged by native Read: bird, eye, carousel_near, plaza_diag, gate_south — verdict **textured and readable in all five, not a greybox**; weak spots low-poly rocks/barrel + stacked-cone/pyramid conifers; single-frame exposure caveat | w23 receipt `:189-204`; frames under `_staging/roadmap/w23/editor/frames/`; art JSON `:15-127` | frames exist, **but none from the live `PS_Ignat`**; art stations are `carousel_near` (700,−700,230), `plaza_diag` (−1500,1200,220), `gate_south` (300,−400,200); the JSON records `loc/rot/basis/camera_readback/camera_delta_cm=0/inside_walled_park=true` but **no player-position field** — GAP-18 (`ROADMAP.md:713`) requires map + camera source + player position beside every judged image |
| Threat actor placement | plan §6.2 cites `ThreatSpawnX/Y = −2500/1500` at `GameplayParkTests :167-168` | census reports `BP_Threat_C_0` (`GN_Grandpa_Threat`) at **(0, 2600, 103.1)**; `GameplayParkTests.cpp:42`, `:185-186` still declares ThreatSpawn **(300, 900)** "LIVE"; GameMode's adoption path uses the placed `BP_Threat_C_0` actor (`GrandpaNightGameMode.cpp:1573-1576`) | census; `GameplayParkTests.cpp:42`, `:185-186`; `GrandpaNightGameMode.cpp:1573-1576` | **discrepancy — re-measure in Stage 0** (not a blocker for building placement; matters for hide/chase checks) |

**What already exists vs missing summary:** every *reusable* Group A/B/C asset the plan counted still
exists and is unchanged in size; the wall ring, gate hardware, lamps (4 housings + 7 sconces), chain
panels, gazebo, carousel, horse, bust, barriers are all still in the level (same coordinates except
gate); **zero park buildings were added**. What is missing is exactly the plan's new work: **0 new
building meshes, 0 building materials, 0 building actors, 0 hide volumes** — and the plan's placement
premises (spawn, gate, threat) must be re-derived because the map moved on 2026-11-03.

---

## 3. Executable brief — one bounded future editor lane (`park-buildings`)

**Lane shape:** one editor lane, one editor process per stage, killed between stages (reuse the w23
runner contract from `_staging/roadmap/w23/editor/w23_run.ps1`: fail-closed marker preflight, 3-way map
identity assert, log copy after `alive=0` proven, verdict 0 PASS / 1 FAIL / 2 REFUSED / 3 UNVERIFIED;
w23 receipt `:8-14`, `:457-473`). Content-only work: no `Source/` change is expected for buildings; if
a code dependency emerges it belongs to a separate Source lane.

**Asset creation boundary (plan §3 `:233-251`):** a `.umap` edit cannot author a `UStaticMesh`; the
lane must create/import the mesh asset in `Content/` first (FBX import via editor, or an editor
script), then place it. No Python script can create a mesh by declaring a name (`:236-238`).

### 3.1 Stages, acceptance criteria, and plan-derived effort

> **Effort note:** the **Plan effort** column is the plan's own artifact counts from §6.4 (`:491-500`)
> and §3 (`:240-251`) — **not measured**. The plan has **no wall-clock estimates**; the "Lane shot"
> column is a planning guess for the lane's process count, **not from the plan and not measured**.

| # | Stage | Action (ordered) | Acceptance criteria | Plan effort (plan, not measured) | Lane shot (estimate, not measured) |
|---|---|---|---|---|---|
| **S0** | **Preflight — re-baseline, read-only** | Load `L_ParkNight`; assert map 3 ways (`get_current_level_name` / editor world / load return; census `map_asserts.all_ok`). Reconcile stale premises: read live `PS_Ignat` (0,−1000,103.1) yaw 90, gate actor, `BP_Threat_C_0`, walls. Capture **baseline frames from in-game camera source**: at minimum from `PS_Ignat` (0,−1000,103.1) facing yaw 90 (opening view), plus one from the apron/doorway looking at the gate; each PNG gets a sidecar JSON recording **map + camera source + player position** (GAP-18, `ROADMAP.md:713`; template from w23 art JSON `:15-127` but add player-position field). Re-run current park navmesh baseline with `navdiag_islands.py` (HALF 6000, step 600, PROBE_EXTENT 300; plan `:429-435`). Check candidate P1/P2/P3 footprints against current census actor AABBs for overlap/clearance and check P1's sightline from the *new* spawn (plan's old 1 535 cm / on-line-to-gate rationale was derived from the pre-w76 spawn). Optional: one PIE run logging the real player start (plan step 2 `:485`; `GameplayParkTests.cpp:2141-2143` says a fresh PIE spawn receipt against current map is UNVERIFIED). Record the owner's chosen scope + mesh count before any write. | map 3-way assert pass; baseline sidecar JSONs + PNGs saved; baseline nav numbers recorded (expected 441/441, 840/840, ISLANDS 1 — record what is actually measured); 0 footprint overlaps vs current actors; scope + mesh-count decision recorded; if P1's current frame no longer supports placement, record replacement coordinate or defer to owner. | plan step 1/2/3 (`:482-489`); 0 new assets | 1 read-only stage (frames + nav probe + census) |
| **S1** | **Asset authoring / ingest** | Author the new building mesh(es) + material(s) + window emissive for the chosen scope. **Scope B:** one mesh — P1 ticket kiosk: 4.2 × 2.6 m footprint, ridge ≈ 3.4 m, open front, solid back+sides, one window opening + emissive plane (plan `:325`, `:389-408`). **Scope A:** also P2 shelter 5.0 × 3.0 m, P3 pavilion 3.6 × 2.6 m (and optional P4 2.2 × 2.2 m). Resolve the plan's 2-vs-3 mesh conflict (plan `:244`, `:325-328`, `:330-335`, `:405`, `:516`). Choose and record one unit convention: authored in metres + actor scale 100 (like `SM_ParkWall`/`SM_Gazebo`/`SM_Carousel`, census scale 100) **or** cm + scale 1; verify against the 164 cm capsule. Material: PBR, no greybox; add the new mesh to the level-material ASSIGN tables if going through `_staging/build/ingest_level_materials.py` (203 686 B, mtime 2026-12-10), dry preflight must pass before real ingest. Facade reuse only as documented fallback with occlusion re-verify (plan `:518-520`). | mesh `.uasset` exists under `Content/Art/Park/` (or recorded path); fresh-process read-back bounds match intended dimensions; 0 missing materials / 0 WorldGridMaterial; material compile failures 0; collision enabled and blocks Pawn + `ECC_Visibility`; test placement beside the 164 cm player capsule shows correct scale; recorded asset sizes/sha256. | P1: **1 mesh + 1 material + 1 window emissive**; each extra placement: **1 mesh + 1 material** (plan §6.4 `:495-498`); §3 says 1 mesh shell `:244` | 1–2 editor stages (author + material ingest) |
| **S2** | **Placement in `L_ParkNight`** | Place P1 at **(700, −1470)** (or S0-corrected coordinate), rotation ridge toward spawn, floor on ground. Scope A: P2 (−876, 1195), P3 (−980, −1620), optional P4 (1120, 1150); move `Monument_Bust` (−1650,−1650) → (−430, −760); **do not move `ParkBarrier_A/_B`** (plan `:343`); chain re-pitch out of scope (plan `:342`). Save map. | transforms read back exactly (delta 0); placed actor AABBs match footprint; 0 overlapping existing actors; 0 null-mesh actors; actor count delta = number of placed buildings (bust move changes no count); map saved and saved-map assert 3 ways; sidecar placement JSON (label, mesh, loc, rot, scale, AABB, hide-volume link). | **3 actor placements** (P1–P3) / 4 with P4; **1 transform** (bust); barriers 2 transforms deferred (plan §6.4 `:495-500`) | 1 editor stage |
| **S3** | **Collision + navmesh + hide geometry** | Collision audit on the placed mesh at actor scale: solid back/sides, blocks player, threat, and `ECC_Visibility` traces; ensure a spot ≥ ~250 cm behind cover relative to the threat's reachable set (`AttackDistance = 220`, plan `:314`); cover solid height ≥ ~196 cm because `bCanCrouch=False` (`DefaultEngine.ini:977`) — plan's "~192" was the pre-5.9 agent height (`:455-457`). Re-bake navmesh (`bForceRebuildOnLoad=True`, `:929`) and re-run `navdiag_islands.py` with explicit `query_extent` (never the zero default): compare to S0. Expected P1–P3: 441/441, 840/840, ISLANDS=1 unchanged; P4: 441 → 440 (plan `:447`). Treat "unchanged" as the expected outcome, not as "verified" (plan `:486`); run a real path query around the building. **Hide path (current code):** if this building is to be a hide spot, place `AGNHideVolume` actor(s) sized/positioned at the cover spot (`GNHideVolume.h:33-46`, default 90×90×110 cm; `GNHideVolume.cpp:18-26` query-only Pawn-overlap) and verify enter/leave + threat behavior — `HideSpotMeshes` is absent from Source; do not invent a mesh-array dependency. | nav receipt recorded with 3 numbers vs S0 (documented P4 delta allowed); `ECC_Visibility` trace blocked by the cover; pawn/threat collision confirmed; PIE smoke: player cannot walk through building, nav routes around; hide volume overlap enter/leave logged if hide scope selected; `GameplayParkTests` constants not broken (wall/plaza/spawn/gate/TargetPoint constants `GameplayParkTests.cpp:156-161`, `:185-186`, `:206-207`, `:212-213`, `:216-217`, `:221-222`). | plan step 3/5/6 (`:486-489`); 1 nav probe; 1 visibility probe; collision audit | 1 editor stage (bake + probes) |
| **S4** | **Material slot + occlusion gate** | Run slot assignment/dump on the new actor(s); confirm no default/WorldGridMaterial slots, material instance correct, emissive window visible if in scope; re-confirm occlusion/hide clause (`ECC_Visibility`) on the placed mesh. | slot dump PASS: mismatch 0, unreadable 0, default-material 0; emissive window reads; occlusion trace blocks. | plan §3 mesh+material job `:247-251`; §6.3 step 5 `:488`; P1 adds 1 emissive (`:495`) | folded into S3/S5 or 1 short stage |
| **S5** | **Render gate — native Read from in-game camera positions (GAP-18)** | Capture RHI frames from **player-reachable camera positions**, each with sidecar JSON recording **map + camera source + player position + loc/rot + camera_readback delta**. Required stations: (a) `PS_Ignat` (0,−1000,103.1) yaw 90 — the live opening view; (b) the traverse/gate approach where P1/P3 sit; (c) plaza edge for P2 (if scope A); (d) one frame where the lit window/silhouette reads at night/rain (plan `:401-404`). Judge by orchestrator native `Read` (render skill: `render-gate-is-native-read`): renders, leaveable/navigable, legible; no greybox; note single-frame exposure artifact (w23 receipt `:201-204`). If P1 frame does not read, plan says fix ground material/fog, not more buildings (`:412-414`). | PNGs under a durable path (not gitignored `Saved/shots`); each image has sidecar with map + camera source + player position; native-Read verdict recorded per frame; pass/fail criterion written down (kiosk mass + lit window legible from `PS_Ignat`, no floating/clipping/scale error vs capsule). | plan §5 visual brief `:349-414`; plan §6.3 step 1 `:484` | 1 editor stage (capture) + native-Read verdict |
| **S6** | **Suite + receipt** | Run the park suite/GameplayParkTests through the normal headless route; confirm roster and counts; write lane receipt with map hash, asset hashes, nav numbers, frames list, UNVERIFIED register; ROADMAP update is the orchestrator's, not this lane's. | test output recorded with counts (found/success/fail, MISSING 0) and park tests green (or named residual); receipt committed by orchestrator; GAP-20 row closed to the chosen scope. | plan §6.3 step 4 `:487` | 1 merged-gate run |

### 3.2 Scope options and owner decision line

- **Scope A — full plan:** P1 ticket kiosk + P2 bus shelter + P3 service pavilion (+ optional P4
  transformer kiosk), `Monument_Bust` move, authored new mesh(es) + materials + P1 emissive window;
  plan's own mesh count is inconsistent (1 vs 2 vs 3 — resolve at decision).
- **Scope B — minimum (recommended as the plan's own highest-return slice, plan `:389-414`):**
  **1 building** — the P1 ticket kiosk at (700, −1470) (or S0-corrected), 4.2 × 2.6 m / ridge ≈ 3.4 m,
  **1 new mesh + 1 material + 1 emissive window**, placement, collision/nav rebake, GAP-18 frames.
  The plan itself says if this one frame does not read, the other three will not either (`:412-414`).
- **Scope REJECT:** record GAP-20 as explicitly rejected; the plan stays an unexecuted brief with no
  lane. (Note: the current park art verdict is already "textured and readable, not a greybox" — w23
  receipt `:199-204` — so the original "greybox" argument in plan §4.2 is weakened; the remaining
  value is the built mass + lit window + hide-spot legibility.)

> **OWNER DECISION (one line):** **A** — adopt the full plan (P1+P2+P3, optional P4, bust move; state
> the new-mesh count 2 or 3) · **B** — adopt minimum: **1 building** (P1 ticket kiosk, one new mesh +
> material + emissive window, at (700,−1470) or S0-corrected) · **REJECT** — close GAP-20 as rejected.

---

## 4. Risk list (with evidence)

1. **Scale trap (highest).** Park meshes are authored in metres and sit at actor scale 100
   (`SM_ParkWall`/`SM_Gazebo`/`SM_Carousel` scale 100 in census; `SM_Ground_Park_Geo` per plan §2.2
   / `AGENTS.md` §2.2), while other props are cm at scale 1 (`SM_large_iron_gate`, barriers scale 1;
   horse scale 10, bust scale 4). Bounds checks cannot detect a wrong convention; a new mesh must be
   placed beside the 164 cm player capsule and looked at (`plan:489`, `plan §2.2`, `AGENTS.md §2.2`).
   Mitigation: S1 records convention; S2/S5 scale check.
2. **Navmesh rebake + predictions vs receipt.** `bForceRebuildOnLoad=True` (`DefaultEngine.ini:929`)
   re-bakes on load after any geometry edit; the plan's 441/441 / 840/840 / ISLANDS=1 is a
   **prediction** from lattice arithmetic (`plan:447-449`, `:486`), and unchanged numbers are "no
   information", not proof (`plan:486`). Agent is 44/196 with `bCanCrouch=False`
   (`DefaultEngine.ini:976-977`), so cover must be ≥ ~196 cm solid; P4's footprint contains lattice
   point (1200,1200) 94 cm away and is expected to drop 441→440 (`plan:447`). Re-run
   `navdiag_islands.py` with its own lattice (`plan:429-435`) and never mix scripts (`plan:132-135`).
3. **Material ingest tables / no greyboxes.** A new mesh needs a PBR material and, if it goes through
   `_staging/build/ingest_level_materials.py`, an ASSIGN-table row before real ingest (file exists
   203 686 B, mtime 2026-12-10; `plan:247-251`). `TextureSampleParameter2D` coordinate input was `UVs`
   in the plan's snapshot (`plan:249-250`) — probe pin names once on 5.9 before wiring, and never
   leave a default/WorldGridMaterial slot (no greyboxes rule, `AGENTS.md §2.6`).
4. **Plan's mesh-count inconsistency.** 1 vs 2 vs 3 new meshes (`plan:244`, `:325-328`, `:330-335`,
   `:405`, `:516`). Must be settled at the owner decision; do not let the lane silently pick.
5. **Placement premises stale after 2026-11-03 commits.** `PS_Ignat` moved to (0,−1000,103.1) yaw 90
   (census; `GameplayParkTests.cpp:47`, `:2100-2108`); gate leaf swung open at (−147.5,−1297.5)
   (census); plan's §4.2 "all receipts from PlayerStart_1" and §5.3 "P1 is 1 535 cm from spawn on the
   line to the gate" no longer describe the live spawn view. S0 must re-derive sightlines/coordinates.
6. **Hide-mechanic contract changed.** Plan §4.3's `HideSpotMeshes` + `ECC_Visibility` mesh-identity
   predicate (`Research/hiding_mechanic_impl_spec_2026-10-07.md:452`) has **0 hits in `Source/`**;
   the implemented hide is a placed `AGNHideVolume` query-only Pawn-overlap box
   (`GNHideVolume.cpp:18-26`, `GNHideVolume.h:33-46`) with `AGNCharacter::IsHiding` (`GNCharacter.h:284`).
   `ECC_Visibility` blocking is still required for cover/traces (`GNVerbDriver.cpp:1333`), so the
   mesh's collision still matters; the mesh-name array does not.
7. **Gate corridor / existing constants.** Do not move `ParkBarrier_A/_B` (`plan:343`); wall inner
   rect X[−1760,1760], Y[−1110,1460], plaza at (0,0), doorway X[−165..165], TargetPoint
   (−2100,−2100) are pinned by `GameplayParkTests.cpp:156-161`, `:212-213`, `:216-217`, `:221-222`.
   The plan's §6.2 line numbers are stale but its SAFE verdict still holds if placements stay off
   those constants.
8. **Threat actor position discrepancy.** Census `BP_Threat_C_0` at (0, 2600, 103.1) vs test
   constants (300, 900) (`GameplayParkTests.cpp:42`, `:185-186`); GameMode adopts the placed actor
   (`GrandpaNightGameMode.cpp:1573-1576`). Re-measure in S0; do not base hide-distance checks on the
   wrong anchor.
9. **Render provenance (GAP-18) + exposure artifact.** Every judged render needs **map + camera source
   + player position** beside it (`ROADMAP.md:713`); w23's art stations are editor viewpoints, none at
   `PS_Ignat` (art JSON `:15-127`). Single-frame captures read brighter ground than the night intent
   (documented exposure artifact, w23 receipt `:201-204`) — do not judge material defects from one
   still without that caveat (`Research/CAPTURE_EXPOSURE_ARTIFACT.md` per plan).
10. **Asset import cannot be done by `.umap` edit or a name.** Plan §3 `:233-251`: `SM_IndCatwalk` is
    the standing proof a declared name is not an asset; the mesh must exist in `Content/` first. Do
    not hand-roll an ingest that writes no asset and reports success.
11. **Single shared editor / one lane rule.** The Unreal editor is a single shared resource and UBT
    refuses while it is open (`AGENTS.md §2.1` item 5, `§2.3`); the lane owns the editor and must not
    run a build concurrently. One editor process per stage, killed between stages (w23 runner model).

---

## 5. Sources read this session

- `Research/park_buildings_plan_2026-10-07.md` (full, 540 lines)
- `docs/ROADMAP.md:650-769` (GAP-18 `:713`, GAP-20 `:715`)
- `_staging/roadmap/w23/w23_editor_receipt.md` (full)
- `_staging/roadmap/w23/editor/park_census_20261210_183254.json` (summary/actors/playerstarts)
- `_staging/roadmap/w23/editor/park_art_frames_20261210_184530.json` (full)
- `Source/GrandpaNight/Tests/GameplayParkTests.cpp:1-120`, `:2040-2220`
- `Source/GrandpaNight/Hide/GNHideVolume.h:1-120`, `GNHideVolume.cpp` constructor constants
- `Source/GrandpaNight/GrandpaNightGameMode.cpp:1565-1619`
- `Config/DefaultEngine.ini:925-985`
- `Content/Art/Park/**` listing (Glob), `Content/` building-like filename search, `stat` of six key assets
- `git log` on `Content/GrandpaNight/Maps/L_ParkNight.umap` and `git cat-file -s HEAD:...`
- `Research/hiding_mechanic_impl_spec_2026-10-07.md:440-490` (via sed) + `rg HideSpotMeshes`

**UNVERIFIED in this audit (named for Stage 0/1):** current park navmesh numbers on the live map;
whether the new-mesh material table will need new rows (not opened); live PIE spawn provenance on the
current map; exact runtime threat position; whether the player-facing first frame from the new
`PS_Ignat` shows built mass (no frame from that camera exists yet); whether a new mesh's collision would
block `ECC_Visibility` (needs a trace in PIE).
