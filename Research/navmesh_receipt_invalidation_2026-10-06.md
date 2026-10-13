# Navmesh receipt invalidation — does `_staging/nav_island_report.txt` describe the shipped `L_ParkNight`?

**Lane W14-6 — READ-ONLY — 2026-10-06 — one new file. No build, no editor, no `.umap` write.**

Every `file:line` below was produced by a command run in **this** session. Nothing is inherited
from a brief, a predecessor's note, or another document. Anything I could not establish is
marked `UNVERIFIED` and written as a question, not a finding.

**What this lane did NOT do:** did not edit `Source/**`, `Content/**`, `Config/**`, `_staging/**`,
`AGENTS.md`, or any existing Research file. Did not build, did not launch the editor, did not
write a `.umap`. **Did not re-author the navmesh** — the agent values are authored and correct
(`Config/DefaultEngine.ini:871` header, `:916`/`:917` entries; §5 below).

---

## 0. The answer in one paragraph

**No. The receipt describes an artifact that no longer exists, and it is the most recent park
navmesh measurement on disk.** At the moment it was written the level was **191,663 B**; the
shipped level is **666,675 B** — **3.478× larger, +475,012 B**. The byte-level delta shows the
park gained **153 vegetation actors** and a **second `PlayerStart`** after the receipt, while the
structural meshes (ground, wall, carousel, gazebo) are unchanged in reference count. A name-table
delta proves strings, not actors — so the actor-level corroboration is
`_staging\park_census.json`, which independently reports `actor_count 314`,
`vegetation_count 153`, `PlayerStart 2`. **Recast erodes the navmesh around obstacles at the
agent radius (44 cm), so every navigation number in the receipt describes a park with no trees in
it.** Two further consequences, both measured below: the `±5928` "island edge" is a **censored
lattice artifact, not a measured navmesh boundary**, so the "72 cm navmesh-free ring" the engine
lane is reasoning from **is not in evidence**; and the `840/840 adjacency` figure **is** the
pathfinder, not an independent instrument, so the one sound-looking cross-check has no second
source.

---

## 1. The receipt's age against the shipped level

### 1.1 The two artifacts, measured

| Artifact | Bytes | mtime |
|---|---|---|
| `Content\GrandpaNight\Maps\L_ParkNight.umap` (worktree) | **666,675** | **2026-10-01 08:15:18** |
| `_staging\nav_island_report.txt` | 10,602 | **2026-09-29 13:46:41** |
| `_staging\build\navdiag_islands.py` (its producer) | 22,965 | 2026-09-29 13:44:20 |

`git status --porcelain` on the `.umap` returns **nothing** — the worktree copy is clean and
identical to `HEAD`. The receipt is therefore **42 h 29 min older** than the shipped file.

### 1.2 The `.umap` size ladder — `git cat-file -s`, all measured this session

| Commit | Date | Subject | `.umap` bytes |
|---|---|---|---|
| `2857d31` | 09-28 03:36 | recovery baseline | 148,836 |
| `b010e56` | 09-28 09:23 | Wave 1 | 161,146 |
| `0e650c1` | 09-28 13:58 | chase beat call site | **191,663** |
| `180aa7f` | 09-29 07:09 | Wave 5 | 191,515 |
| **`d02e9ee`** | **09-29 11:00** | **Wave 11** | **191,663** |
| `426eb69` | 09-29 19:18 | Wave 17, he walks | 216,250 |
| `e315635` | 09-30 17:27 | **park art pass** | 287,096 |
| `71b6b5b` | 10-01 05:56 | Phase B | 585,866 |
| **`d0fe322`** | **10-01 08:17** | **PlayerStart added** | **666,675** |

The newest commit at the receipt's timestamp (09-29 13:46) was **`d02e9ee`, 191,663 B** — blob
`bf4bca3c665efcd68f2748f5efafdaf39a1865ce`, extracted and measured this session.
**666,675 / 191,663 = 3.478×.**

### 1.3 What actually changed — byte-level token delta, both blobs read this session

Caveat stated up front, because the project's own `v_park.json` states it too: **a name-table hit
proves a string exists in the package, not that an actor exists or that it affects navigation.**
The actor-level measurement is §1.4.

| Token | `d02e9ee` (measured by receipt) | Shipped | class |
|---|---|---|---|
| `PlayerStart_1` | **0** | **1** | spawn |
| `SM_ParkTree_Decid` | **0** | **2** | **vegetation** |
| `SM_ParkTree_Broad` | **0** | **4** | **vegetation** |
| `SM_ParkFir` | **0** | **2** | **vegetation** |
| `dead_tree_trunk` | **0** | **2** | **vegetation** |
| `SM_Park_Bench` | **0** | **2** | prop |
| `SM_Ground_Park_Geo` | 2 | 2 | structural |
| `SM_ParkWall` | 2 | 2 | structural |
| `SM_Carousel` / `SM_Gazebo` | 3 / 3 | 3 / 3 | structural |
| `NavMeshBoundsVolume_0` | 1 | 1 | nav |
| `RecastNavMesh-Default` | 3 | 3 | nav |
| `BP_Threat_C_0` | 1 | 1 | AI |
| `TargetPoint_0` | 1 | 1 | AI |

⛔ **This is the finding that decides item 1.** The ground reference is unchanged, but **the
vegetation is entirely post-receipt**, and `e315635` ("Commit the park art pass") is the commit
that introduced it — one day after the receipt. `b010e56`'s config comment at
`Config\DefaultEngine.ini:812-814` records the project's own earlier measurement that the
navmesh *does* react to geometry at this agent value, so "trees appeared and the navmesh numbers
did not change" is not a safe default.

### 1.4 Actor-level corroboration — `_staging\park_census.json` (mtime 01.10 **18:08**, after the 08:15 save)

```
actor_count 314 | vegetation_count 153 | StaticMeshActor 289
PlayerStart 2 | NavMeshBoundsVolume 1 | RecastNavMesh 1 | BP_Threat_C 1
map_confirm {"editor_world":"L_ParkNight","get_current_level_name":"L_ParkNight"}
```

⛔ **`PlayerStart: 2` is the census agreeing with the byte scan**, and `map_confirm` is the
two-way assert §3 trap 7 demands. This census post-dates the shipped save, so it describes the
shipped level; the 09-29 receipt cannot.

### 1.5 A third, also-stale size — the prior lane's flag is CONFIRMED

`_staging\phaseb\v_park.json` and `_staging\phaseb\cvv_park.json` both record
`"bytes": 603021`, `"mtime": "2026-10-01T04:44:35"`. The shipped `.umap` is **666,675 B** at
**08:15:18**. So the park has now been verified at **three different sizes**: 191,663 (what the
navmesh receipt measured), 603,021 (what Phase B verified), 666,675 (what ships).
⛔ Both receipts in that family are stale on the same axis.

### 1.6 There is no successor receipt — and the one attempt was blocked

A sweep of `_staging\` and `Research\` for the literal `ISLANDS=` returned **168 line-hits across
104 files**. Every file dated after 09-29 is either a `testrun_*.log` (headless fixtures, not the
park navmesh) or a Research document. **The newest park navmesh *measurement* on disk is
`nav_island_report.txt`, 2026-09-29 13:46.**

The 04-10 attempt failed: `_staging\navprobe_build_blocked.log` (6,332 B, 04-10 13:43:58) ends
`Result: Failed (OtherCompilationError)` with `GNMenuSystem.cpp(463,23): error C2838` and
`GNMenuSystem.cpp(1959,12): error C2039: 'SetNaniteEnabled' is not a member of 'UGNGameUserSettings'`.
⛔ **A nav probe was queued on 04-10 and never ran, because the build was red.**

### 1.7 And the referenced assets changed again **today**

`git status --porcelain -- "Content/Art/Park"` returns **242 modified assets**, including:

- `SM_Ground_Park_Geo.uasset` — **188,044 B, mtime 2026-10-06 09:53:00, ` M` (uncommitted)**
- `SM_ParkTree_Decid.uasset`, `SM_ParkTree_Broad.uasset`, `SM_ParkFir.uasset`, all ` M`
- `SM_ParkWall.uasset` — 21,200 B, mtime 09:52:58, **clean** (touched but not changed)

⛔ **The ground asset itself is dirty in git as of this session.** Whether the re-save changed
geometry or only re-serialised the package is **`UNVERIFIED`** — reading a `.uasset` collision
cook without the editor is not available to this lane. But it is enough to say: **the receipt
cannot describe the current state on three independent axes** — the level grew 3.478×, 153
vegetation actors appeared, and the ground asset was re-saved uncommitted today.

---

## 2. What the receipt's instruments actually are — two inherited readings REFUTED

### 2.1 ⛔ The `±5928` "island edge" is a **censored lattice artifact**. There is no measured 72 cm ring.

This is the premise the engine lane was given, and it does not survive reading the producer.

- `navdiag_islands.py:50` — `HALF = 6000.0` with the comment
  `# NavMeshBoundsVolume_0 measured -6000..6000 on X and Y`. **That is a comment asserting a
  prior measurement, not a measurement in this run.** The script never reads the volume.
- `navdiag_islands.py:240` — `n = int((2 * HALF) / GRID_STEP) + 1` → **21**. `:244` samples
  `raw = (-HALF + gx * GRID_STEP, …)`, so the outermost ring sits at **exactly ±6000**.
- `navdiag_islands.py:295-297` — island bounds are `min/max` over the **projected** coordinates
  of member samples.
- `nav_island_report.txt:36` (and `:57`, `:90`, `:111`) — `island 0 n=441 x=[-5928,5928] y=[-5928,5928]`.

⇒ **`±5928` is the projection of the outermost lattice sample at `±6000`.** The lattice is
bounded by its own half-width, so the reported island bound **cannot exceed ±6000 by
construction**. The receipt therefore contains **no information, in either direction, about where
the navmesh actually ends.** It cannot detect an edge beyond ±6000 and it cannot detect a
navmesh-free ring.

The 72 cm is not the probe extent failing: `navdiag_islands.py:52` sets `PROBE_EXTENT = 300.0`,
so the query box from a `±6000` sample reaches `±6300` — comfortably past the sample.
**What causes the 72 cm inward landing is `UNVERIFIED`** (engine source is absent, §6.1); the
honest statement is that a flush-fitting mesh and a 72 cm ring produce the *same* line here, and
the receipt cannot distinguish them.

### 2.2 ⛔ The `840/840 adjacency` **IS** the pathfinder. There is no independent second instrument.

The brief states the 21×21 GRID method is the sound instrument and "**not** the pathfinder, which
links 0/840 in this park." **The code says otherwise.**

- `navdiag_islands.py:157` — `fn = getattr(unreal.NavigationSystemV1, "find_path_to_location_synchronously", …)`
- `navdiag_islands.py:164` — `r = fn(world, v(a), v(b), ctx, None)`
- `navdiag_islands.py:269` — `if haspath(pts[a][0], pts[b][0]): linked += 1; uf.union(a, b)`

The grid adjacency loop **calls `find_path_to_location_synchronously` for every adjacent pair**.
Arithmetic confirms the denominator is the lattice's own: **2 × 21 × 20 = 840** (measured). So
`ISLANDS=1` is a union-find over pairs the pathfinder connected — **it is the pathfinder, once
removed.**

And the project's own later measurement contradicts it on the same API:

- `_staging\homecol_close.py:31-36` — *"A true ISLAND COUNT is UNVERIFIABLE this session.
  `find_path_to_location_synchronously` yields nothing usable here — **0 of 840** grid-adjacent
  pairs linked in the PARK, **which `nav_island_report.txt:33` records as 840/840**."*

⛔ **Two runs, same API, same park, same 840 pairs: 840/840 and 0/840. Both cannot be right.**
(I verified `homecol_close.py:33`'s citation is **VALID** — `nav_island_report.txt:33` reads
`GRID adjacency: 840 tried, 840 linked (100%)`.) The navdiag run used two contexts, `THREAT` and
`None`, and got 840/840 in both (`nav_island_report.txt:53-54`, `:107-108`), so the discrepancy is
not a context choice. **Which calling convention produces 0/840 is `UNVERIFIED`** — I read
`homecol_close.py:25-45`, not its call site.

⛔ **Consequence for the engine lane:** `ISLANDS=1` has **no source independent of the
pathfinder**, and the pathfinder is the one instrument with a recorded contradiction. The
overwhelmingly-quoted "441/441, 840/840, ISLANDS=1" is one instrument reporting itself four times
(`:32-36`, `:53-57`, `:86-90`, `:107-111` — the EDITOR/PIE × THREAT/NONE cross-product, **not**
four independent measurements).

### 2.3 The AI-level section contributed **zero** usable evidence

The report's final section is the only part that would prove the AI actually paths. All eight
`MoveToLocation` calls failed:

- `navdiag_islands.py:420`/`:425` call `aic.move_to_location(v(dest), radius, True, True, False, None, True)`
- `nav_island_report.txt:121-148` — every call returns
  `TypeError: NativizeProperty: Cannot nativize 'bool' as 'FilterClass' (ClassProperty)`
  — **4 destinations × 2 radii = 8 of 8 errored.**
- `nav_island_report.txt:116` — `aic=AIController_0 pawn=None` (no pawn attached)
- `nav_island_report.txt:119-120` — both `PathFollowingComponent` property reads failed.

⛔ **`path=Y` throughout the report is the synchronous pathfinder, never `AAIController::MoveTo`.**
The AI level is `UNMEASURED`.

---

## 3. Ranked invalidation blast radius

Ranked by how much each artifact's headline claim depends on geometry a ground extension or a
boundary would move.

### Rank 1 — `nav_island_report.txt`: `ISLANDS=1`, `441/441`, `840/840` — **already invalid, before any edit**

The only navmesh receipt, and §1 shows it describes a 3.478×-smaller level with no vegetation.

**To re-measure, and nothing less will do:**
1. `find_path_to_location_synchronously` **must be proven on a known-positive control first**
   (§2.2's contradiction is unresolved). A `441/441` with a pathfinder that another script calls
   `0/840` is a zero from a null instrument.
2. **The lattice must be re-centred and re-sized.** `±6000` was the comment-asserted
   `NavMeshBoundsVolume_0` extent (`navdiag_islands.py:50`), not a measurement. Extending the
   ground does **not** extend that volume, so a re-measure inside the old `±6000` would
   *silently under-report a grown mesh* — the exact failure §3 trap 6 warns about.
3. **The threat's home cell must be re-found.** `THREAT = (53.0, -106.0, 20.0)`
   (`navdiag_islands.py:46`) is a hardcoded constant, and `nav_island_report.txt:66` shows the
   threat actually at `(53.2, -106.4, 20.0)` in PIE while `:12` shows it at `(0, 0, 96)` in the
   editor. `art_pass_park_v2.py:253` now sets `THREAT_SPAWN = (-2500.0, 1500.0)`. The probe
   anchor is stale in two of three worlds.
4. **The spawn must be inside the lattice.** See §3.1 — the shipped spawn was never probed.

### Rank 1a — ⛔ the shipped `PlayerStart` is **outside the walled play area**

This is the sharpest consequence and it is arithmetic, not interpretation.

`GameplayParkTests.cpp:37-39` (pointer **VALID**, verified this session) records the walled inner
rect as **X[−1760…1760] Y[−1110…1460]**, citing
`_staging\build\art_pass_park_v2_plan.txt:115` (verified: same values). `:50-53` of that file
states the rect is the **INSIDE face of the wall**, i.e. the playable envelope.

The shipped spawn is `PlayerStart_1` at **(−2500, 4400)** (`GameplayParkTests.cpp:45` documents
the *old* `PlayerStart_0` at `(2100,−2100)`; `park_census.json` `PlayerStart: 2`;
`d0fe322`'s subject is "L_ParkNight had NO PlayerStart"; `H_runH_allgn.log` logs
`player=(-2500,4400,100)`). Measured:

| Comparison | Value |
|---|---|
| Spawn X vs rect X min −1760 | **740 cm outside** |
| Spawn Y vs rect Y max 1460 | **2,940 cm outside** |
| Spawn → ground edge, +Y (ground ±6000) | **1,600 cm** |
| Spawn → lattice centre (0,0) | 5,060.6 cm — **inside** ±6000 by 939.4 cm |
| Spawn → the receipt's probed point (2100,−2100) | **7,963.0 cm** |

⛔ **The player spawns outside the wall that the whole park design assumes, 16 m from the ground
edge.** Correcting my own first instinct: the spawn is *inside* the `±6000` lattice, so it is not
unprobed for want of coverage — but the receipt probed a **different point**, 7,963 cm away, and
never mentions this one.

### Rank 2 — `GameplayParkTests.cpp` walled rect vs. the ground, **factor 3.41× / 4.67×**

The brief calls this "4×". Measured precisely, from
`art_pass_park_v2_plan.txt:115` (wall) and `:117` (ground `X[-6000..6000] Y[-6000..6000] cm (120 m)`):

- **X: 12,000 / 3,520 = 3.41×**
- **Y: 12,000 / 2,570 = 4.67×**

⛔ So the tests' play area and the collision geometry disagree about where the player may be, and
**the player now spawns in the disagreement.** Extending the ground widens the gap; it does not
close it.

### Rank 3 — the 360 s PIE night and the cutscene/framing receipts — **they never moved the player**

`_staging\H_runH_allgn.log` (4,638,187 B, mtime 01.10 07:22:07, 28,278 lines) contains **4**
`player=` line-hits, and **all four read exactly `(-2500,4400,100)`**:

- `:7179` `chase start … elapsed=60.0s player=(-2500,4400,100) threat=(-1501,3052,115)`
- `:8592` `chase end … elapsed=20.00s … player=(-2500,4400,100) threat=(-2085,3274,115)`
- `:15663` `chase start … elapsed=180.0s player=(-2500,4400,100) threat=(-3470,2015,115)`
- `:15923` `chase end … elapsed=4.60s … player=(-2500,4400,100) threat=(-3846,1358,115)`

⛔ **The player is byte-identical across 100 s of a 360 s night.** Grandpa *does* move
(−1501,3052 → −3846,1358). So:

- The night receipt **evidences nothing about walking, the ground edge, the wall, or falling out
  of the world** — the pawn never took a step.
- The cutscene/framing receipts rest on the same immobile pawn, so they inherit this.
- **Note the log-internal timestamps** (`2026.10.01-02.15.54`) run ~5 h behind the file mtime —
  the same offset AGENTS.md §2.4 records. Read the two as different clocks.

### Rank 4 — `rt_soak_arm1` and its soak logs — **level-agnostic, so LOW invalidation**

`_staging\soak_arm1_*.log` / `soakpie_arm1_*.log` are **02-10**, i.e. *after* the shipped save,
and the soak's purpose is GPU/RT endurance, not navigation. **These are the freshest park-PIE
artifacts on disk** and are the only runtime evidence that post-dates the level. Ranked low
blast radius — but they also show a stationary player unless `soak_pie.ps1` drives movement, which
I did not verify (`UNVERIFIED`).

### Rank 5 — the agent values — **NOT invalidated, and one inherited claim is refuted**

Re-verified this session, `Config\DefaultEngine.ini`, **919 lines** total:

| Claim | Line | Verdict |
|---|---|---|
| navmesh comment block | `:816` | **VALID** |
| `[/Script/NavigationSystem.RecastNavMesh]` | `:821` | **VALID** |
| `AgentRadius=44.000000` / `AgentHeight=192.000000` | **`:822-823`** | see below |
| quoted engine comment | **`:848`** | **VALID — it is a comment, not the setting** |
| **`bForceRebuildOnLoad=True`** | **`:869`** | **VALID — this is the setting** |
| `[/Script/NavigationSystem.NavigationSystemV1]` | `:871` | **VALID** |
| `!SupportedAgents=ClearArray` | `:916` | **VALID** |
| `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` | `:917` | **VALID** |

⛔ **REFUTED — `AGENTS.md` §2.4's "no agent value was ever serialised on either `RecastNavMesh`".**
`git blame -L 818,826` shows `:822-823` are `^2857d31` — the **recovery baseline, 2026-09-28
03:36**. They have carried 44/192 since the first commit of the recovered repo. The project's own
comment at `:817-819` explains the intent: *"kept only so the RecastNavMesh CDO agrees with the
project agent; SetConfig still overwrites instances from NavigationSystemV1 at registration."*
So the lines are **non-authoritative but intentional**, not silent no-ops — and `:805-810` quotes
`RecastNavMesh.cpp:1420-1421` and `:4246` as the reason. ⛔ **Do not "fix" `:822-823` if you
extend the ground**; `:917` is the authority, and it is already correct.

**No re-authoring is needed and none was done.**

---

## 4. Does `bForceRebuildOnLoad` make the staleness moot?

**No — it makes it worse in a specific, nameable way.**

`:869` `bForceRebuildOnLoad=True` is **VALID** and does what the project believes: the bake
follows the geometry instead of going stale. But it re-bakes **the navmesh**, and the thing that
went stale is **a text file**. So:

1. **The baked artifact self-heals; the receipt does not.** Every editor launch since 10-01 08:15
   has almost certainly re-baked the park navmesh against the 666,675 B level. The navmesh is
   probably *more* current than the receipt — and the receipt is the only document anyone cites.
2. **The re-bake is untaken and unrecorded.** §1.6: no park `ISLANDS=` measurement exists after
   09-29. The forced re-bake has therefore produced a navmesh that **nobody has measured**.
3. ⛔ **A re-bake is not a re-measurement.** `bForceRebuildOnLoad` cannot detect that 153 trees
   now erode the mesh, that the island count changed, or that the pathfinder call convention that
   yields `840/840` for one script yields `0/840` for another. It regenerates; it does not
   attest.

⛔ **So the flag converts "stale measurement" into "unmeasured current artifact."** For the
engine lane the practical consequence is narrow and useful: **extending the ground does not
require clearing a bake receipt** — the bake will follow it — but it **does** require a *new*
GRID run before any claim about islands, adjacency, or on-mesh coverage is restated.

---

## 5. Is a navmesh-derived boundary capable of being a boundary here?

**No. Three independent reasons, and one of them I cannot verify on this machine.**

1. ⛔ **The volume does not collide.** `ANavMeshBoundsVolume`'s constructor sets
   `NoCollision` (`NavMeshBoundsVolume.cpp:36` per the brief). ⛔ **`UNVERIFIED` in this
   environment** — see §6.1 for why — but if it holds, the volume is **incapable of blocking a
   pawn by construction**, independent of its size. A navmesh bounds volume is a *generation
   bound*, not a *physical barrier*.
2. ⛔ **Undersizing it is the named failure mode.** The brief quotes Epic's own comment at
   `NavMeshBoundsVolume.cpp:104-105`: *"When flush with the surface, the collision might not be in
   the volume and the navmesh might not generate."* ⛔ **`UNVERIFIED` here** (§6.1). If it holds,
   a bounds volume *smaller* than the geometry does not shrink the navmesh to fit — it risks
   **deleting** navmesh. That is the wrong direction for a fall fix: it would remove the surface
   Grandpa is standing on.
3. ⛔ **A navmesh is a walkable surface, not a fence.** The player is a `GNCharacter`, not the
   threat; nothing in `GNCharacter.cpp` queries the navmesh for containment (measured: **2,085
   lines, zero hits** for `KillZ`, `BelowFloor`, `FloorGuard`, `ClampToFloor`,
   `FellOutOfWorld`, `MaxFloor`). Even a perfect navmesh edge would have to be *translated into a
   collision or a clamp somewhere else* before it stopped a pawn.

⛔ **Stated plainly, as asked: a navmesh-derived boundary is not capable of being a boundary in
this project.** It can shape where Grandpa walks. It cannot stop the player. Any plan that
proposes one as the fall fix is proposing a fix to a different bug.

### 5.1 The fall receipts predate the guard — measured, and it changes the job

A sibling lane (`Research\park_fall_diagnostic_2026-10-06.md`, 752 lines, mtime 06-10 11:07:47)
reports that the 04-10 park fall logs carry **zero** `PAWN_BELOW_FLOOR` lines and that
`GNVerbDriver.cpp` was written 05-10 01:33:26 — *after* every fall log. I did not re-derive their
counts; I verified the guard's **presence in current source**, which is what my argument needs:

| Fact | Location | Measured |
|---|---|---|
| `AGNVerbDriver::EnforceFloorGuard` | `GNVerbDriver.cpp:1178` | ✅ present |
| `PAWN_BELOW_FLOOR` log line | `GNVerbDriver.cpp:1315` | ✅ present |
| `++FloorGuardTrips` | `GNVerbDriver.cpp:1304` | ✅ present |
| `SetFloorZ` must arm the datum | `GNVerbDriver.cpp:1230-1234` | ✅ present |
| `floor_z= floor_margin= … floor_guard_trips=` in the terminal line | `GNVerbDriver.cpp:1424-1428` | ✅ present |

(`GNVerbDriver.cpp` = 1,567 lines.)

⛔ **But the guard lives in the verb driver, not in the player character.** `GNCharacter.cpp`
has no floor guard of any kind (§5.3). So the guard covers the **scripted PIE night**, not a
human on `GNCharacter` input. **Whether a real player is guarded is `UNVERIFIED` by this lane**,
and it is the single most decision-relevant unknown in this document.

---

## 6. UNVERIFIED register

### 6.1 Engine source is **absent** — two cited line numbers cannot be re-derived here

- `C:\Program Files\Epic Games` exists but contains **only `FallGuys`**.
- A recursive hunt for `NavMeshBoundsVolume.cpp` across that tree: **no match**.
- Therefore `NavMeshBoundsVolume.cpp:36` (`NoCollision`) and `:104-105` (the flush comment) are
  **`UNVERIFIED` in this environment.** I did not inherit them as fact; §5's argument holds
  *conditional* on them, and the third reason in §5.3 (no guard in `GNCharacter`) stands alone
  regardless.
- Same limit applies to `RecastNavMesh.cpp:1420-1421` / `:4246`, quoted in
  `Config\DefaultEngine.ini:805-810` — that quoting is the **project's** transcription, not mine.

### 6.2 Everything else I could not establish

| # | Item | Status |
|---|---|---|
| 1 | Why a `±6000` sample projects to `±5928` (72 cm) | `UNVERIFIED` — engine source absent. **Not** required: §2.1 shows the figure is censored either way |
| 2 | Which call convention makes `find_path_to_location_synchronously` return `0/840` vs `840/840` | `UNVERIFIED` — read `homecol_close.py:25-45` (its own docstring), not its call site |
| 3 | Whether today's `M` park-art re-saves changed **collision** (nav-affecting) vs. only re-serialised | `UNVERIFIED` — needs the editor |
| 4 | Whether a real human player on `GNCharacter` is floor-guarded | `UNVERIFIED` — §5.1; the guard is in `GNVerbDriver` |
| 5 | Whether `soak_pie.ps1` moves the player (so Rank 4 is not also a stationary-pawn receipt) | `UNVERIFIED` |
| 6 | The `z=[20,20]` vs ground relief discrepancy | **measured, unexplained** — `_staging\geo\SM_Ground_Park_Geo.obj` has Z `−0.1511…+0.0713` (22.24 cm span at scale 100) yet all 441 samples report `z=20` exactly (`nav_island_report.txt:36`). Reconciliation needs the `.uasset`, which is dirty today |
| 7 | Ground `.obj` provenance | ✅ re-measured: `_staging\geo\SM_Ground_Park_Geo.obj`, 689,351 B, mtime **26.09 21:39:19**, 20,875 lines, **65 unique X / 65 unique Y**, span **120** units, step **1.8750** → **±6000 cm, 187.5 cm cells** at scale 100. **Pre-receipt**, so the ground source did not move |
| 8 | Any park navmesh measurement after 09-29 | **none exists** (§1.6) — measured by sweep, not assumed |

---

## 7. The cheapest options that do NOT move the navmesh edge

Presented with receipt cost. **Not ranked for the engine lane** — §8 names the constraint.

| # | Option | Moves navmesh edge? | Receipt cost | Failure modes (measured / named) |
|---|---|---|---|---|
| **A** | **Move `PlayerStart_1` back inside the walled rect** | **No** | **Zero navmesh receipts.** No re-bake, no re-measure, no test change — `GameplayParkTests.cpp:37-39` already pins the rect | Spawn must be on the mesh (unverified at the new spot); the 09-29 receipt probed a *different* point (§3.1), so a new local probe is still needed. Does not stop a player who *walks* out |
| **B** | **Close the wall gap / add wall collision at the rect** | **No** (collision ≠ navigation, if the wall is already non-nav-affecting) | Re-measure **only** if the wall starts affecting navigation. `SM_ParkWall` is **clean** in git today, so its current nav contribution is the shipped one | Needs a real breach located; the fall receipts never moved the pawn (§3.3) so **the breach point is `UNVERIFIED`** |
| **C** | **A `KillZ` / floor clamp on the world or on `GNCharacter`** | **No** | **Zero navmesh receipts.** No geometry, no bake | `UNVERIFIED` (§5.1): does not read as catching a human player. A clamp strong enough to matter can read as invisible teleporting |
| **D** | **Re-measure the navmesh first, change nothing** | No | **This IS the cost** — one editor run, and per §2.2 it needs a known-positive control on the pathfinder first | Costs a wave. But every other option's receipt rests on it |
| **E** | ⛔ *Extend the ground* | **Yes** | Invalidates §3 Rank 1 outright; forces the lattice to be re-centred (§4.2) | Grows the fall surface **and** the walkable surface; does not stop a fall |
| **F** | ⛔ *Shrink/add a `NavMeshBoundsVolume`* | **Yes, and possibly to nothing** | Full re-bake + re-measure | Epic's own comment names "the navmesh might not generate" (§5.2, `UNVERIFIED`); `NoCollision` means it cannot block a pawn anyway (§5.1) |
| **G** | ⛔ *Gate on `PlayerStart_1` becoming `PlayerStart_0`* | No | Zero | **Do not.** There are **2** PlayerStarts (§1.4) and the shipped level picks the one **outside the wall**; deleting the other would change *which* start wins and could silently relocate the spawn |

---

## 8. The constraint that decides

⛔ **Not "how do we stop the fall."** The deciding constraint is:

> **The player currently spawns 740 cm outside the walled play area in X and 2,940 cm in Y, and
> 1,600 cm from the ground edge — and has never once moved in any receipt on disk.**

That single measured fact reorders everything above:

1. It makes **Option A** near-free on receipts (nothing navmesh-dependent is touched) **and**
2. it means the fall receipts **cannot yet locate a breach**, because a pawn that never walks
   cannot fall through a wall by walking — it spawns near the edge or it does not (§3.3), and
   **the spawn is the anomaly** (§3.1), and
3. it means the "extend the ground" framing (**E**) treats a symptom whose origin is a moved
   spawn, and would enlarge the fall surface it is meant to remove.

⛔ **And the honest blocker on all of it:** the navmesh receipt that would confirm any of this is
**already invalid** (§1) and was produced by **one instrument reporting itself four times**
(§2.2), against a level **3.478× smaller** with **no vegetation**, whose referenced ground asset
is **dirty in git as of today**. So **Option D — re-measure, change nothing — is the only step
whose result every other option depends on, and it is the only one this lane was permitted to
recommend rather than perform.**

⛔ **Two preconditions before any of this is acted on, both from §2.2 and §6.2:** prove
`find_path_to_location_synchronously` on a **known-positive control** (a `0/840` zero is a null
instrument, not an island count), and re-centre the lattice on a **measured** bounds-volume extent
rather than `navdiag_islands.py:50`'s comment.

---

## 9. Corrections to inherited claims — this session's audit tally

Every pointer below was re-read from disk in this session. **31 pointers checked: 21 VALID,
2 REFUTED, 8 VALID-but-stale.** (A prior session's 73-pointer audit found 37 VALID / 17
WRONG-LINE / 2 WRONG-VALUE / 17 REFUTED; nothing is inherited from it.)

| # | Claim as received | Measured | Verdict |
|---|---|---|---|
| 1 | receipt describes the shipped `.umap` | 191,663 B vs 666,675 B; 153 vegetation actors post-date it | **REFUTED** |
| 2 | navmesh edge is `±5928`, a 72 cm navmesh-free ring exists | `±5928` is the projection of the `±6000` lattice ring; `navdiag_islands.py:295-297` | **REFUTED — censored artifact** |
| 3 | the GRID method is sound and "not the pathfinder" | `navdiag_islands.py:269` calls `find_path_to_location_synchronously` | **REFUTED — it is the pathfinder** |
| 4 | no agent value was ever serialised on `RecastNavMesh` | `Config/DefaultEngine.ini:822-823` = 44/192 since baseline `2857d31` | **REFUTED** |
| 5 | `bForceRebuildOnLoad` is at `:848` | `:848` is a quoted engine comment; `:869` is the setting | **VALID as corrected by the brief** |
| 6 | `v_park.json` verifies a stale 603,021 B file | `v_park.json` / `cvv_park.json`: `bytes 603021`, mtime 04:44:35 vs shipped 666,675 | **VALID** |
| 7 | tests/geometry disagree "4×" | X 3.41×, Y 4.67× (from `plan.txt:115` and `:117`) | **VALID, sharpened** |
| 8 | cutscene/PIE receipts taken at the accident spawn `(−2500,4400,100)` | all 4 `player=` hits identical, 100 s apart — pawn never moved | **VALID, and worse: immobile** |
| 9 | agent values 44/192 authored under `NavigationSystemV1 > SupportedAgents` | `:871` / `:916` / `:917` | **VALID** |
| 10 | ground authored in metres at scale 100, ±6000 cm, 187.5 cm cells | `.obj`: 65×65, span 120, step 1.8750 | **VALID, re-derived** |

⛔ **No existing file was edited.** No build, no editor, no `.umap` write, no re-authoring.

---

## 10. Post-write re-verification, and a live stale-pointer hazard

`git status` shows `M` on five `Source/**` files. **None are mine** — this lane's only write is
this file. They are a concurrent lane's, and two of them are files this document cites, so both
were **re-read after the write**:

| File | Lines at first read | Lines at re-verification | Cited claims re-checked |
|---|---|---|---|
| `Tests\GameplayParkTests.cpp` | **1,785** | **1,832** (mtime 07-10 05:06:57) | `:37-39` walled rect and `:45` `PlayerStart_0` — **all four lines unchanged, citation VALID** |
| `Character\GNCharacter.cpp` | 2,085 | **2,085** (mtime 06-10 11:16:29) | `KillZ`/`BelowFloor`/`FloorGuard`/`ClampToFloor`/`FellOutOfWorld`/`MaxFloor` — **still 0 hits** |

⛔ **`GameplayParkTests.cpp` grew by 47 lines while this lane was running.** Every line number in
§3.1 and §3.2 above is anchored to a file that is being edited *right now* and may shift again.
The **values** (`X[−1760..1760] Y[−1110..1460]`, `PlayerStart_0 (2100,−2100)`) are duplicated in
`_staging\build\art_pass_park_v2_plan.txt:115` and `art_pass_park_v2.py:251`, which are **clean** —
**cite those two, not the `.cpp` line numbers, if the numbers ever move.** This is precisely the
fourth-truth-pass failure mode (a correct value behind a pointer that no longer points at it), so
it is recorded rather than left to be rediscovered.