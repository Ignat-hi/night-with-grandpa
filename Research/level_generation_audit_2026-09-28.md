# Level generation audit — `L_TowerNight` and `L_HomeDawn`

**Date:** 2026-09-28 · **Scope:** the two levels that do not exist as `.umap` · **Editor:** not
touched this wave (another agent owns it) · **C++:** not touched

---

## 0. Headline

Both generators **run, and are correct**. They were never broken. The reason they "have never
successfully run" is one missing package on one interpreter, and the reason the levels do not exist
is that the launcher refuses to run without `-Execute` and nobody has run it in a controlled window.

| # | Finding | Verdict |
|---|---|---|
| 1 | `TileSizeUU` 24 (and 48) is impossible | **Confirmed, with the real enforced bound** |
| 2 | Agent 35/144/190 is wrong; project is 44/192 | **Confirmed — and the writes are dead, not just stale** |
| 3 | OBJ import orientation trap (pitch vs roll) | **Not present in these two levels** — proven, not assumed |
| 4 | Unit/scale convention | **Centimetres, scale 1** — was implicit in one file, now explicit |
| 5 | Dawn lighting | **Generator and builder agree; the spec disagrees.** Geometry wins |
| 6 | 2 of 4 levels exist | **Confirmed on disk** |

**The actual blocker is not geometry.** It is that `python` on `PATH` has no `numpy`.

---

## 1. Why the generators had "never run"

```
PS> python -c "import numpy"
ModuleNotFoundError: No module named 'numpy'
PS> python gen_tower.py
  File "E:\GNight\_staging\geo\gen_tower.py", line 27, in <module>
    import numpy as np
ModuleNotFoundError: No module named 'numpy'
```

Both generators die on **line 27 / line 27** before generating a single triangle. The `python` first
on `PATH` is `C:\Program Files\Python313\python.exe` (3.13.15, no numpy). The engine's bundled
`ThirdParty\Python3\Win64\python.exe` (3.11.8) also has no numpy.

`E:\GNight\.tools\mp-venv\Scripts\python.exe` is the **same 3.13.15 with numpy 2.5.3** and runs both
generators to completion. Fixing this by installing numpy would have been a download; using the
existing venv costs nothing and adds no licence surface. `run_tower_home.ps1` now probes candidates
in order and picks the first that can actually import numpy.

> **Note on AGENTS.md §3.** The AGENTS.md entry "2 of 4 levels exist · generator scripts exist but
> have never successfully run" is now **partly a retraction**: the generators *have* now run, and the
> OBJs they produce have been on disk since 27.09 09:30. What had never run is the **UE-side**
> `build_tower_umap.py` / `build_home_umap.py`, which is a different stage.

---

## 2. Defect 1 — `TileSizeUU` is impossible, and here is the enforced bound

The brief cites `RecastNavMesh.h:690` `ClampMin="300.0"`. That is **editor metadata**, not the
enforcement. The real bound is code:

`RecastNavMesh.cpp:75-81` — `GetClampedTileSizeUU`:
```cpp
const float MinTileSize = FMath::Max3(RECAST_MIN_TILE_SIZE, CellSize * 16, AgentRadius * 4);
const float MaxTileSize = FMath::Max(RECAST_MIN_TILE_SIZE, CellSize * 1024);
return FMath::Clamp<float>(InTileSizeUU, MinTileSize, MaxTileSize);
```
with `RECAST_MIN_TILE_SIZE 300.f` (`RecastNavMesh.h:18`), `16` from `ArbitraryMinTileSizeVoxels`
(`:70`), `4` from `ArbitraryMinTileSizeAgentRadius` (`:72`). Called at `:4251` (post-edit) and
`:4177` (CellSize change), then snapped to a whole number of cells at `:4180-4181`:
```cpp
const float RefCellCount = FMath::TruncToFloat(TileSizeUU / RefCellSize);
TileSizeUU = RefCellCount * RefCellSize;
```

**There is no branch that rejects.** A sub-minimum tile is silently rewritten. Computed for the
project agent (44) and the cell size both builders write (19):

| Requested | → effective | min | max | honoured | ratio |
|---|---|---|---|---|---|
| 24 | **304** | 304 | 19456 | no | ×12.67 |
| 48 | **304** | 304 | 19456 | no | ×6.33 |
| 300 | 304 | 304 | 19456 | no | ×1.01 |
| 304 | **304** | 304 | 19456 | **yes** | ×1.00 |
| 24 (at engine default cell 25) | 400 | 400 | 25600 | no | ×16.67 |
| 48 (at engine default cell 25) | 400 | 400 | 25600 | no | ×8.33 |

So `304` is the only value the engine will honour at `cell_size = 19`. Anything the author writes
below 304 is fiction, and the build **does not fail** — it just isn't what was asked for, which is
the worst kind of wrong.

> **The spec never said 24.** `level_tower_spec_2026-09-27.md:1051` says `Tile Size / Cell Height |
> 48 / 4 cm | UE defaults`. The "24" in the task brief does not appear in `Research/`. The
> builder's own header already says so at `build_tower_umap.py:49-53`. **48 and 24 are equally
> impossible** — correcting only one would be the same error twice.

**Fix required in `build_tower_umap.py:588` and `build_home_umap.py:867`:** set `tile_size_uu` to
`304.0`, or omit it and let the clamp stand. `304` is not arbitrary — it is
`max(300, 19*16, 44*4)`, so it **changes if `cell_size` or `AgentRadius` change**. Set it through
`gn_levelgen_contract.clamped_tile_size()` rather than as a literal, or it silently rots again.

Also correct the verification text at `build_tower_umap.py:700`, which instructs the reader to
confirm *"Tile Size UU 48.0"* — an instruction that can never pass.

---

## 3. Defect 2 — the agent values, and why the writes are worse than wrong

**Project truth** — `Config/DefaultEngine.ini:760-761`, the only place the value binds:
```ini
!SupportedAgents=ClearArray
+SupportedAgents=(...,AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,...)
```

**What the builders write** — `build_tower_umap.py:585-586` and `build_home_umap.py:864-865`:
```python
("agent_radius", 35.0),   # spec:1045
("agent_height", 190.0),  # spec:1046 -- NOT 120; see NOTE 3
```

**Why 35/190 is not merely stale.** `ARecastNavMesh::SetConfig()` assigns both from the config the
navigation system supplies — `RecastNavMesh.cpp:1420-1421`:
```cpp
AgentHeight = NavDataConfig.AgentHeight;
AgentRadius = NavDataConfig.AgentRadius;
```
The engine says so in prose at `RecastNavMesh.cpp:4246`:
> *"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project
> Settings > NavigationSystem > SupportedAgents to change AgentRadius"*

**So those eight lines are dead writes.** The levels get **44/192 regardless**, and the saved `.umap`
records an author intent that never ran. Anyone reading the map back will believe 35/190.

There is a third number in the chain, and the trace is worth preserving:

| Source | Radius | Height | Status |
|---|---|---|---|
| `LEVELS_TOWER_HOMEDAWN_SPEC.md:409` | 35 | **120** | **REJECTED** — spec:1563 retracts it |
| `level_tower_spec_2026-09-27.md:1045-1046` | 35 | **190** | "corrected from 120" |
| `build_*_umap.py` (literal) | 35 | 190 | **dead write** |
| `Config/DefaultEngine.ini:761` | **44** | **192** | **binds** |

The 190 was a considered decision (`spec:1046`: *"just under Grandpa's 192 cm capsule, so navmesh and
capsule agree, and it is above the 178 cm slot band"*). The move to **192** keeps the reasoning and
tightens it to the capsule's exact height. The move to **44** is the one that actually changes
behaviour, and it is the right one — see §4.

### 3.1 Does the geometry actually create the constraint? — measured, yes

The brief asks whether the generator's geometry produces the "AgentHeight must stay above 120" lock.
**Yes, and by a wider margin than the brief assumes.** Measured from the built OBJ, not from comments:

| Opening | clear W × H | net W at r=44 | net H at h=192 | Recast paths it? | declared |
|---|---|---|---|---|---|
| `SM_TowerServiceSlot` (Z1–Z3) | 90 × **178** | 2.0 | **−14.0** | **no** | block ✓ |
| `SM_TowerWindow` (Z7 objective) | 130 × 180 | 42.0 | −12.0 | **no** | block ✓ |
| `LadderHatch` (Z5→Z6) | 100 × open | 12.0 | open | **no** | block ✓ |
| `Z7Bridge` (mandatory AI route) | 160 × open | **72.0** | open | **yes** | route ✓ |

**Both independent locks hold**, and the width lock is stronger than the naive arithmetic suggests.
Recast erodes by the agent radius *in voxels*, so what matters is not `2r > clear_w` but whether a
whole voxel survives. At `cell_size = 19`, the service slot's 2 cm of net width is **0.1 of one
voxel** — the voxelizer cannot represent it, so no polygon can exist however thin it is on paper.

**Sensitivity — this is where the 44 change earns its keep:**

| Agent | ServiceSlot | TowerWindow | LadderHatch | Z7Bridge |
|---|---|---|---|---|
| **r44 h192 (project)** | no ✓ | no ✓ | no ✓ | PATH ✓ |
| r35 h190 (spec / builders) | no ✓ | no ✓ | **PATH ✗** | PATH ✓ |
| r44 h120 (the value the ini warns off) | no ✓ | **PATH ✗** | no ✓ | PATH ✓ |
| r35 h144 (the old engine fallback) | **PATH ✗** | **PATH ✗** | **PATH ✗** | PATH ✓ |

Two things fall out:
- At the spec's own **35/190**, the **Z5→Z6 ladder hatch leaks** — a hole the move to 44 fixes.
- At **35/144** — the value that has been silently binding — **every lock in the level fails
  simultaneously**. That is the "AI is dumb" symptom, with no error, no log line, no assert.

**Watch item:** the Z7 bridge survives on 72 cm of net width against a 19 cm cell. Raise
`AgentRadius` past **70.5** and the level's one mandatory AI route dies. The bridge is open-air, so
its 180 cm window height does *not* apply to it — only the width test can close it.

---

## 4. Defect 3 — the OBJ orientation trap: confirmed **absent** here

The importer maps OBJ `(x,y,z)` → UE `(x,-y,z)`. Two consequences, both of which bit earlier today:
a Blender ground plane imports **vertical**; and because UE **pitch is about Y** and **roll is about
X**, a sheet thin in local **Y** needs **roll**, not pitch.

**Neither applies to these two levels, and the reason is structural rather than lucky.** Every
horizontal surface is emitted by the generators as *world-space geometry at its real coordinates*
and spawned at **identity rotation, scale 1**:

- `build_tower_umap.py:380-397` — *"All pre-placed in world space -> identity transform, scale 1.0"*
- `build_home_umap.py:460`, `:384-390` — *"All home meshes are pre-placed in world space"*
- Every horizontal actor: `unreal.Rotator(0, 0, 0)`

Orientation is therefore carried in **face winding**, and enforced there:
`gen_home.py:581` `m.expect(2, +1)` (floor up), `:608` `:707` `expect(2, -1)` (ceiling down) —
all enforced by `Mesh.check()`, which raises on violation. Measured:

```
SM_Home_Floor        faces 144   up 29  down 36  side 79
SM_Home_Ceiling      faces  11   up  0  down 11  side  0
SM_Home_Roof         faces 132   up 31  down 32  side 69
SM_Home_Floor  up-facing quads at z=0        : 6   OK
SM_Home_Ceiling down-facing quads at z=250   : 9   OK
```

A roof slab is correctly two-sided, so the guard asserts only the two load-bearing facts rather than
a blanket direction (my first attempt over-asserted and the dry run caught it — see §7).

**Both builders also encode the mirror correctly.** A reflection conjugates a rotation:
`Rz(θ) → Rz(−θ)`, while pitch and roll are unchanged, so **only yaw negates**. Both define
`R(roll, pitch, yaw) = unreal.Rotator(roll, pitch, -yaw)` — `build_tower_umap.py:163-165`,
`build_home_umap.py:252-253`. Correct.

**One genuine hazard remains, and it is not in these files:** `build_tower_umap.py:421` and
`build_home_umap.py:384-390` apply `unreal.Vector(1,1,1)` plus, for the tower ladders at
`build_tower_umap.py:431-433`, a **non-uniform Z scale** (120/240 instances). A non-1 scale on a
sheet is exactly where a pitch/roll mistake would hide. Nothing is wrong today; it is the thing to
look at if a horizontal surface ever renders wrong in PIE.

---

## 5. Defect 4 — unit/scale convention: centimetres, scale 1, now stated

All **13 tower** and **18 home** meshes are authored in **CENTIMETRES at actor scale 1**. The only
metre/scale-100 meshes in the project are `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Gazebo`,
`SM_Carousel` (AGENTS.md §2.2) — **none of which is imported by either level.**

- `gen_tower.py:7` — already explicit: *"Authored and written in CENTIMETRES, Z-UP, actor scale 1.0"*
- `gen_home.py:12` — was implicit (line 29 had only `OUT = ...`); now in the module docstring

The dry runs assert this rather than trusting it: **no mesh may exceed 60 m in X**, and the tower's
world bbox is 32.7 m, the home's 17.1 m. A metre-authored mesh would read ~100× and trip it.

---

## 6. Defect 5 — dawn: generator and builder agree, the spec is the outlier

| Source | Sun | Verdict |
|---|---|---|
| `build_home_umap.py:549-550` | `DawnSun_East`, `R(0, -7.0, 180)` → pitch **−7.0**, yaw **180** | binds |
| `gen_home.py:344-347` | `DAWN_ELEV = (1.5, 4.5, 7.0)` (elevation *above horizon*) | agrees: elevation +7 ⇒ pitch −7 |
| `LEVELS_TOWER_HOMEDAWN_SPEC.md` sec. 3.4.3 | tabulates −8 / −2 / +3 / **+8** as *pitch* | **disagrees** |

**Authoritative: the geometry plus the two scripts.** The sign is a units question, and the scripts
are right — in UE a `DirectionalLight`'s rotator X axis is the direction light *travels*, so a sun
above the horizon shining down is a **negative** pitch. Read literally, the spec's `+3` and `+8`
drive the light *upward out of the floor*. `build_home_umap.py:580-588` already raises this as
`SPEC Q2` and recommends the column be relabelled "elevation above horizon".

**Yaw 180 through H4 is measured, not asserted.** `gen_home.py` traces the ray against 4449 real
occluder quads with controls that must fail if the test is blind:

```
  controls
    kitchen east counter carcass face, x=634       BLOCKED  expect BLOCKED  OK
    open air in H3, east of that counter           clear    expect clear    OK
    h4_east plane x=1560 but y=100 is off the face clear    expect clear    OK
  aperture             hole clear at both faces?  control 20cm off
  W_H4a  H4 east     YES    YES
  D_H5_H4 bedroom    YES    YES
  W_H3   kitchen     YES    YES
  W_H2   corridor    YES    YES
```

At **every** rig elevation (1.5 / 4.5 / 7.0°) the sun enters the H4 east wall, crosses the bedroom
and reaches the kitchen. 8° is unreachable — it misses W_H3's sill by 0.9 cm — which is why the rig
tops out at 7.

**One physics note that is correct, not a defect:** at every rig elevation the light lands **high on
a far wall, never on the floor**. An 80 cm sill needs `80/tan(7°) = 651 cm` of run to reach z=0, and
H4 is only 540 cm deep. The dawn read is a wall band. Do not "fix" this.

---

## 7. What I fixed, with `file:line`

All in the four owned files. `build_tower_umap.py` / `build_home_umap.py` are **not** mine and are
**not** edited — see §8.

| # | File:line | Defect | Fix |
|---|---|---|---|
| 1 | `gen_tower.py:27` | no `sys` import; `--dry-run` unreachable | added `import sys`, `sys.path` for the contract |
| 2 | `gen_tower.py:480-512` | OBJ text only reachable via `write()`, so nothing could validate without writing | split into `obj_text()` + `write()` |
| 3 | `gen_tower.py:521-524` | statement-header filter used `ln.startswith(("…", ""))`; `startswith("")` is **always True**, so the filter emptied and every file failed the contract | explicit `if ln and not ln.startswith(("#","v ","f "))` |
| 4 | `gen_tower.py:1194-1200` | `verify()` counted statements off a *file object*; `splitlines()` strips the `\n` the old tuple relied on | read off the emitted text, one code path for both modes |
| 5 | `gen_tower.py:1183-1188` | no NaN/inf guard; a `NaN` coordinate would sail through to a corrupt OBJ | explicit `np.isfinite` on positions and UVs, first offender named |
| 6 | `gen_tower.py:1236-1296` | `main()` was monolithic: no dry run, no nav check, no summary | `_build_all(write=…)`, `_report()`, `dry_run()` |
| 7 | `gen_tower.py:66` | `FINIAL_Z` comment claims *"apex / total structure height"*; the real global max is **2230** (the Z7 window's 70 cm lintel, `WIN_Z+WIN_H+70`), 30 cm above the finial | comment corrected; the gate now asserts the **finial's** apex and reports the global max separately |
| 8 | `gen_tower.py:1305-1330` | *(new)* `--dry-run`: 10 gates, engine citations, live ini read, gap locks, bounds, counts | — |
| 9 | `gen_home.py:29-31` | `os.makedirs` at **import time** — a side effect that made "writes nothing" untrue | moved into `write()` |
| 10 | `gen_home.py:181-213` | OBJ text only reachable via `write()` | split into `obj_text()` + `write()`, added `stats()` |
| 11 | `gen_home.py:2466-2478` | `--verify-only` ran gates but never built, so it could not report counts or catch a bad build | added `--dry-run`, which builds in memory and writes nothing |
| 12 | `gen_home.py:2428-2463` | duplicated print block between `main()` and dry run | extracted `_table()` |
| 13 | `run_tower_home.ps1:35-52` | invoked `build_*_umap.py` with no interpreter check and no geometry gate | added `-SkipGeo`, numpy-probing interpreter discovery, `-DryRun` now runs the gate |
| 14 | `run_tower_home.ps1:107-112` | `Invoke-Generator` **returned** its exit code *alongside* its `Write-Output` lines, so `if (Invoke-Generator …)` tested a non-empty array — always true. **The gate failed on a clean run** | exit code published in `$LastGenExit`, not returned |
| 15 | `run_tower_home.ps1:117-135` | same defect in `Resolve-Python` | published in `$PyOk` |
| 16 | `run_tower_home.ps1:215-220` | trailer asserted *"UE defaults r34 / h144"*, a value AGENTS.md §2.4 **already retracted**; also left the two levels' own nav state unstated | replaced with the real 44/192 / dead-write / clamp findings |
| 17 | *(new)* `gn_levelgen_contract.py` | three sources of truth for one number, none of them reading the engine | one module; reads the ini live, re-proves 8 engine citations on every run |

**Bugs my own dry run caught in my own refactor** — listed because they are the reason the gate is
worth having: the `startswith("")` filter (#3) and the over-asserted roof orientation (§4) both
failed the new gate on first run and were fixed, not suppressed.

---

## 8. Ownership boundary — read this before assigning the next fix

`run_tower_home.ps1` calls **`build_tower_umap.py`** and **`build_home_umap.py`**. Those are **not**
in my file list and I did not edit them. The nav defects in §2 and §3 live entirely in those two
files. Concretely, for whoever owns them:

**`build_tower_umap.py`**
- `:585-586` `agent_radius 35.0` → `44.0`; `agent_height 190.0` → `192.0`
  (or delete both lines and rely on `DefaultEngine.ini` — they cannot work as written)
- `:588` `tile_size_uu 48.0` → **delete**, or set via `clamped_tile_size(cell_size, agent_radius)`
- `:699-700` verification text *"Radius 35.0, Height 190.0 … Tile Size UU 48.0"* → 44 / 192 / 304
- `:710-711` *"with Agent Height 190 the 178 cm service slots…"* → 192 (178 < 192, still correct)
- `:621` spawns `RecastNavMesh-Default` — confirm the level does not end up with **two** meshes

**`build_home_umap.py`**
- `:864-865` `35.0` / `190.0` → `44.0` / `192.0` (or delete)
- `:867` `tile_size_uu 48.0` → **delete**
- `:894-895` note quoting 190 → 192
- `:1006-1009` verification text → 44 / 192

The 192 change is safe for the home level: the furniture heights (table/bed 76.19, radiator 76.40,
chest 49.39) are all cleared by 192 with >115 cm to spare, and there is **no authored gap lock** in
`L_HomeDawn` for 192 to threaten.

I made the defect unmissable rather than silent: both `--dry-run` outputs list every offending
literal with its line number and the value the ini actually binds, and `run_tower_home.ps1`'s
summary block states it in full. **The build will still succeed with these wrong** — that is the
point of flagging rather than blocking.

---

## 9. GDD vs prior spec — conflicts flagged, not resolved

| # | Conflict | Positions | My reading |
|---|---|---|---|
| 1 | **Nav agent height** | spec `LEVELS_TOWER_HOMEDAWN_SPEC.md:409` = **120** · `level_tower_spec:1046` = **190** ("corrected") · `DefaultEngine.ini:761` = **192** | **ini wins — it is the only binding one.** 120 is retracted at `level_tower_spec:1563`; 190 was correct reasoning superseded by a better number. The chain is worth keeping visible. |
| 2 | **Nav agent radius** | spec 35 · `level_tower_spec:1045` 35 · ini **44** | **ini wins.** Not previously reconciled: 35 was chosen so the D22 160 cm bridge keeps 90 cm of net (spec:211). At 44 it keeps **72** — still open, but the headroom is 18 cm, not 25. Flagging, because that spec sentence is now wrong. |
| 3 | **"The tower's 1.2 m gaps"** | `DefaultEngine.ini:698-699` says *"at 120 he would fit through 1.2 m gaps that the tower design requires him NOT to fit"* | **The ini's conclusion is right; its premise names a gap that does not exist.** The authored passages are **178 cm tall × 90 cm wide** (service slots) and **180 × 130** (Z7 window). The `1.20 m` in the tower spec (`:263`) is a **horizontal JUMP distance** on the Z3 ring — a different quantity, about which an agent's height is irrelevant. The opening whose lock actually breaks at height 120 is the **Z7 window**. Recommend rewording the ini comment. |
| 4 | **Dawn room** | spec 3.2 **H6** *"the dawn light source"*, H3 *"the strongest dawn source (east-facing)"*, H4 *"the dawn payoff room"* | **Mutually exclusive** on a rectangular flat. `build_home_umap.py:567-578` raises this as `SPEC Q1`: H6 faces **south** (a dawn ray is parallel to it, cos = 0) and H3's window faces the bedroom. **H4 survives**; geometry is authoritative. |
| 5 | **Dawn pitch sign** | spec 3.4.3 tabulates −8 / −2 / +3 / **+8** as pitch | Scripts treat these as **elevation above horizon** and negate. `SPEC Q2` in `build_home_umap.py:580-588`. Units error in the spec. Also: **8° is unreachable** through the H4→kitchen path (misses W_H3's sill by 0.9 cm), hence the rig tops out at 7°. |
| 6 | **Finial height** | `gen_tower.py:66` comment: `FINIAL_Z 2200` = *"apex / total structure height"* | **Wrong.** The Z7 window's 70 cm lintel reaches **2230** (`gen_tower.py:1072-1073`). 2200 is the lantern cap. Comment fixed in-file; no geometry change, because the lintel is structurally necessary. |
| 7 | **Z7 bridge headroom** | `gn_levelgen_contract.py` gap-lock data | My first draft treated the bridge as 180 cm tall, which would have made the **mandatory AI route unnavigable at 192**. It is an **open-air** catwalk (rails top out at 2090, nothing spans it). Corrected to `headroom=None`. Flagged because it is a live trap for anyone re-deriving the locks. |
| 8 | **Tower footing** | `level_tower_spec:118` adopts *"Reading A"* — the tower stands on the factory grounds; you climb it and return **into the shop higher up** | Not a conflict, a resolution already made. The Z7 bridge at x 440→2640 and the `SM_WindowGlowPlane` at x 2655 are consistent with it. No action. |

---

## 10. What the generators would create

### `L_TowerNight` — 13 OBJ, **13 110 tris**, 39 330 verts, cm/scale 1

| Mesh | Tris | Size cm (X × Y × Z) |
|---|---|---|
| `SM_TowerPumpHall` | 696 | 1160 × 1030 × 296 |
| `SM_TowerShaft` | 768 | 1000 × 1000 × 1330 |
| `SM_TowerDecks` | 3540 | 1006 × 1006 × 1481 |
| `SM_Tower_Tank` | 1528 | 680 × 693 × 248 |
| `SM_TowerRoofDeck` | 4200 | 880 × 880 × 210 |
| `SM_TowerLampRoom_Glass` | 96 | 240 × 240 × 180 |
| `SM_TowerFinial` | 206 | 260 × 260 × 40 |
| `SM_TowerBridge` | 1020 | 2207 × 166 × 269 |
| `SM_TowerWindow` | 168 | 82 × 236 × 266 |
| `SM_TowerWindow_Glass` | 36 | 6 × 130 × 186 |
| `SM_TowerLadder` | 744 | 73.9 × 70 × 420 |
| `SM_TowerServiceSlot` | 96 | 102 × 105 × 178 |
| `SM_WindowGlowPlane` | 12 | 2 × 130 × 180 |

Structure: **−295 → 2230 cm** (25.2 m tall, 32.7 m × 10.3 m footprint). Decks at **400/800/1200/1600**
(400 pitch), finial apex **2200**, Z7 bridge at **1980**, global max **2230** (window lintel).
0 degenerate tris · 0 duplicate positions · `usemtl=1` and `s 1` on all 13.

### `L_HomeDawn` — 18 OBJ, **4722 quads**, 18 888 verts, 1.18 MB, cm/scale 1

25 wall segments validated · 8 zones (H0 courtyard 14.0×11.0 m … H7 bathroom 1.8×1.6 m) ·
ceiling 250 cm, H6 soffit 230, roof 270 · stair 7 treads, 17.86 × 20.57 = **41.0°** (inside the 44°
slope) · `GN_SPAWN (250, 60, 0)` clear of the stair well, the door swing and the corridor doorway ·
floor coverage **100 %** on all 9 connection areas · 2 open-sheet meshes (`_Ceiling`, `_Glass`, signed
volume not meaningful by design).

---

## 11. Order of operations — what still needs the editor

Everything above is verified **off**-editor. These are the steps that cannot be.

> **AGENTS.md §2.1.3:** exactly one editor lane per wave, and **UBT refuses to run while the editor is
> open**. There is currently a live `UnrealEditor` process — another lane's. Nothing below may start
> until it is closed, and no build may run in the same wave as an editor session.

1. **Fix the nav literals** (§8) — *no editor required*, pure Python, do it first.
2. **Close the editor** (kill → build → relaunch, `AGENTS.md §2.3`). Use
   `_staging\rebuild_and_launch.ps1`; do not hand-roll a UBT call.
3. **Re-run the gate** to confirm step 1 took: `pwsh -File run_tower_home.ps1 -DryRun` — still no
   editor, exit 0, and §5 of the output should show no MISMATCH lines.
4. **Tower** — `build_tower_umap.py`, ~10–25 min. It imports 13 OBJ, spawns ~40 actors, bakes the
   navmesh, saves `L_TowerNight`.
5. **Restart the editor between levels** (the launcher's stated contract: asset reads can be stale
   right after an import).
6. **Home** — `build_home_umap.py`, ~10–25 min. 18 OBJ.
7. **Read the nav numbers off the actor**, not off the log. Expect **radius 44, height 192, tile
   304**. A log line cannot prove a Recast property.
8. **Bake check in PIE** — `showdebug navigation`, every deck Z0…Z7. Assert: **no** navmesh through
   the 178 cm service slots; **navmesh present** on the Z7 bridge.
9. **Eyes** — `view_selected` + MATERIAL shading on the tower head, the Z7 window, and the dawn
   band in H4. Judge `DawnSun_East` intensity 8.0 on a render; single-frame `CaptureViewport`
   brightness is meaningless under auto-exposure
   (`Research/CAPTURE_EXPOSURE_ARTIFACT.md`).

### Commands

```powershell
# 0. gate only -- writes nothing, starts nothing. ~90 s
pwsh -NoProfile -File E:\GNight\_staging\build\run_tower_home.ps1 -DryRun

# the same gate, individually
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_tower.py --dry-run
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_home.py  --dry-run

# 1. write the OBJ (writes to _staging\geo\out ONLY -- no editor)
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_tower.py
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\geo\gen_home.py

# 2. the real build -- EDITOR REQUIRED, restarts the editor 3x
pwsh -NoProfile -File E:\GNight\_staging\build\run_tower_home.ps1 -Execute
```

**Do not** run step 1 after step 0's gate if you intend step 2 — the gate proves the generators are
sound; the OBJs on disk are already current (regenerated 27.09, byte-identical on re-run).

**Timings:** gate ~90 s · OBJ write ~25 s · tower build 10–25 min · home build 10–25 min · full
`run_tower_home.ps1 -Execute` **45–60 min** including three editor starts and a 6-minute MCP poll.

---

## 12. What I could NOT verify without the editor

Marked `UNVERIFIED` rather than guessed, per `AGENTS.md §2.6`.

1. **That either `.umap` saves at all.** The generators are proven; `build_*_umap.py` has **never
   run**. Every `set_editor_property` in them, every Python class lookup (`need("NavMeshResolutionParam")`,
   `need("RuntimeGenerationType")`), and every `unreal.*` call is **untested against a live editor**.
2. **The actual navmesh.** Recast has never baked in these levels. The gap locks in §3.1 are
   *arithmetic over the real geometry at the real agent values* — they are not a bake.
3. **That the effective agent really is 44/192 at registration.** The ini says so and
   `RecastNavMesh.cpp:1420-1421` explains the mechanism, but AGENTS.md §2.4 records that
   `DefaultEngine.ini` was *misread twice* before this. **Read it off the actor.**
4. **Whether `tile_size_uu` lands on 304.** Depends on `cell_size 19` being accepted; if the
   `nav_mesh_resolution_params` struct write fails (both scripts already handle that failure
   silently, `:609-612` / `:886-889`), `cell_size` stays 25 and the effective tile becomes **400**.
5. **The dawn.** `DawnSun_East` pitch −7 / yaw 180 is consistent across both scripts and the ray
   trace passes, but *intensity 8.0*, `light_color (1.0, 0.90, 0.78)`, the whole `PPV_HomeDawn`
   grade, and whether SkyAtmosphere draws the sun at 7° are **all unproven values** and need a render.
6. **Materials.** 6–7 materials per level are referenced by name. Whether each resolves is a
   content question only the editor can answer.
7. **PIE.** Per AGENTS.md §4, PIE has **never run on this machine**. No claim in this document
   depends on PIE, and none should be read as implying it.
8. **Save size and integrity.** Whether the 31 OBJs import into a `bUseNanite` static mesh without
   a CheckSmoothingInfo warning, and whether the two levels save as valid packages, is untested.
9. **The `build_*_umap.py` nav fixes themselves.** I read the literals and the mechanism; I did not
   edit or execute those files, so I cannot claim the suggested 44/192/304 produces a different bake.

---

## 13. Reproducing this audit

```powershell
pwsh -NoProfile -File E:\GNight\_staging\build\run_tower_home.ps1 -DryRun
```

Exit 0, `geometry gate: PASS`, no file written, no editor started. It re-reads the agent from the
ini, re-proves the 8 engine citations against
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\NavigationSystem\`, and re-derives the gap locks —
so if the engine or the ini changes, this document goes stale and the gate says so.

**Status: 2 of 4 levels.** `L_ParkNight` and `L_FactoryNight` exist (334.9 KB / 157.4 KB,
28.09 06:16 and 06:19). `L_TowerNight` and `L_HomeDawn` do not. The geometry for both is complete and
now provably regenerable; what remains is the editor session in §11, after the §8 fix.
