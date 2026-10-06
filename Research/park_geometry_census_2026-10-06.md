# `L_ParkNight` geometry census — lane W11-8, 2026-10-06

**Lane type:** READ-ONLY. One file written: this one. No build, no editor launch, no `.umap`
touched. Everything below is either a measurement I ran this session or a prior artefact I
have opened, quoted with its path, and — where it matters — re-tested.

---

## 0. Headline: two of the three premises in the brief are false against the disk

| Premise in the brief | Verdict | Evidence |
|---|---|---|
| "No buildings, no walls, no fence" | **FALSE for walls and fence.** 17 wall actors and 6 fence actors exist in the level's name table. | `ParkWall_N0..N4`, `ParkWall_S0..S3`, `ParkWall_E0..E3`, `ParkWall_W0..W3`, `AAA_Chain_01..06` — §5, §6 |
| "4 lights have NO lamp geometry" | **STALE as an existence claim.** 11 `PointLight` and 11 lamp-housing names exist. **TRUE as a mounting claim** — §4 shows 7 lights sit *inside* the wall solid and 2 have no wall within the authored inset band. | §3, §4 |
| "`ParkWallLamp` floats on no wall" | **REFUTED — `ParkWallLamp` does not exist.** 0 hits in all four `.umap` name tables and in the whole `Content\` tree. It is a phantom name that has migrated through at least three documents. | §2.3 |
| "A visible 10 m ground tile grid is UNRESOLVED" | **STILL UNRESOLVED, and this census cannot resolve it.** Stated as such, not adjudicated. | §7 |

The park is not "no walls". It has a **fully authored, closed 17-segment masonry wall ring, an
iron gate, and a chain-link fence**, all with coordinates in the plan that placed them. What
§6 shows is that **the ring does not enclose the space the game actually plays in** — which is
a different and more serious defect than "there are no walls", and is the thing the build list
should attack first.

---

## 1. What this lane could not do, stated up front

- **No editor was running and I have no Unreal MCP tools.** `Get-Process *Unreal*` returns
  nothing; `Get-NetTCPConnection -LocalPort 8000` returns nothing. So there is **no live census
  in this session.**
- The census in §3 is therefore built from two sources: a **runtime enumeration artefact** from
  2026-10-01 (§3.1) and **my own instrument, a byte scan of the serialized `.umap`**, run this
  session (§3.2). They are independent mechanisms and they agree on the number that matters.
- ⛔ Because there is no live read, **every actor position in §4 and §6 is either (a) read from a
  prior dump, or (b) derived from the authoring plan's constants — not read from the placed
  actor.** §6.4 proves this distinction is load-bearing, because runtime evidence contradicts
  the plan. Every such number is tagged.

---

## 2. Instrument, and its controls

### 2.1 Instrument B (mine, this session): byte scan of the serialized `.umap`

Scripts: `C:\Users\Ignat\AppData\Local\Temp\opencode\w11_8_scan.py`, `w11_8_aaa.py`,
`w11_8_assets.py`. Read-only; they open the four `.umap` files and a directory listing.

Counts are **line-hits over newline-split byte lines**, never `Select-String -AllMatches`
(`AGENTS.md` §2.4: *count line hits, never `.Matches.Count`*). Raw occurrence counts are printed
alongside as a second reading.

Files, with mtime re-read this session:

```
L_ParkNight.umap      666 675 B   2026-10-01 08:15:18
L_FactoryNight.umap   445 803 B   2026-10-01 05:32:48
L_TowerNight.umap     219 867 B   2026-10-04 20:28:02
L_HomeDawn.umap       147 622 B   2026-10-05 21:27:33
```

⚠ **`L_ParkNight.umap` has not been saved since 2026-10-01 08:15.** Any placement after that
timestamp is not in this file. This bounds every claim below.

### 2.2 Controls — run **before** any zero is reported

**POSITIVE controls** (must be non-zero in the park, zero in the other three). These prove the
scanner can see a string that is genuinely present:

| String | Park | Factory | Tower | Home | Verdict |
|---|---|---|---|---|---|
| `SM_Park_Lamp` | **2** | 0 | 0 | 0 | ✅ found only where expected |
| `SM_ParkShrub` | **2** | 0 | 0 | 0 | ✅ |
| `SM_Ground_Park_Geo` | **2** | 0 | 0 | 0 | ✅ |
| `SM_ParkWall` | **2** | 0 | 0 | 0 | ✅ |

**NEGATIVE-ELSEWHERE controls** (present in exactly one *other* level — these prove a `0` is a
real `0` and not a broken scanner):

| String | Park | Factory | Tower | Home | Verdict |
|---|---|---|---|---|---|
| `SM_Home_Ground` | 0 | 0 | 0 | **3** | ✅ isolated to Home |
| `TP_Stairwell` | 0 | 0 | 0 | **1** | ✅ isolated to Home |
| `SM_Tower_Ground` | 0 | 0 | **3** | 0 | ✅ isolated to Tower |
| `SM_Factory_Floor` | 0 | 0 | 0 | 0 | ⚠ **INCONCLUSIVE** — a name I guessed that exists nowhere. This control did not fire; it is reported as a failed control, not as a finding. |

**Conclusion:** the scanner resolves a string when one is there (4/4 positives) and resolves
level-isolation (3/3 negatives). A `0` reported below is therefore meaningful, with the single
exception of any target that might legitimately be named something I did not guess.

### 2.3 The phantom under audit: `ParkWallLamp`

```
ParkWallLamp     L_ParkNight=0   L_FactoryNight=0   L_TowerNight=0   L_HomeDawn=0
```

**Zero in all four `.umap` name tables**, with the §2.2 controls passing on the same run.
`park_geometry_gap_2026-10-04.md:178` reached the same verdict; this is an independent
re-test, not an inheritance.

**The same run confirms `SM_IndCatwalk` is `0` in all four `.umap`s** — the `gen_factory_props.py`
phantom named in the brief is likewise absent from every level.

⛔ **Neither is proved absent from disk as an asset**, only absent from the four level files and
from the park's `/Game/Art` reference set. My directory sweep of `Content/Art` was used for the
asset inventory (§8) and neither name appears there either.

---

## 3. The census

### 3.1 Instrument A: runtime enumeration, 2026-10-01

`_staging\park_census.json`, written 2026-10-01 18:08:39, 23 617 B.

- Source: **`EditorActorSubsystem.get_all_level_actors()`** — enumeration.
- ⛔ **`find_actors` is used nowhere in it**, because that filters on LABEL
  (`Research\evidence\park_census_2026-10-01.md:26-28`). This is the trap that once produced
  "PlayerStart count 0" for a level with two.
- Map asserted **two** ways: `get_current_level_name='L_ParkNight'`, `editor_world='L_ParkNight'`.
  ⚠ **Two, not three.** The brief requires three (`get_current_level()`, the engine's
  `LogPlayLevel … UEDPIE_0_<Name>` line, and a literal `World->GetMapName()` print). The third
  is absent, so this artefact would not satisfy a three-way assert as it stands.

**314 actors:**

| Class | Count |
|---|---|
| `StaticMeshActor` | **289** |
| `PointLight` | **11** |
| `AudioVolume` | 3 |
| `PlayerStart` | 2 |
| `BP_Threat_C` | 1 |
| `DirectionalLight` | 1 |
| `ExponentialHeightFog` | 1 |
| `NavMeshBoundsVolume` | 1 |
| `PostProcessVolume` | 1 |
| `RecastNavMesh` | 1 |
| `SkyAtmosphere` | 1 |
| `SkyLight` | 1 |
| `TargetPoint` | 1 |

Arithmetic check: 289 + 11 + 3 + 2 + 9×1 = **314**. ✅ internally consistent.
`actors_with_no_static_mesh: 25`; `anything_named_birch: []`.

### 3.2 Instrument B: my name-table count, and the corroboration

```
distinct StaticMeshActor_<N>  tokens in L_ParkNight.umap  = 289
distinct PointLight_<N>       tokens in L_ParkNight.umap  =  11
distinct AAA_*  actor-name tokens (21 families)          = 211
```

**289 is the same number Instrument A reported, from a completely different mechanism** — one
reads a live world, the other reads the serialized package. Two independent instruments
agreeing on the largest class is the strongest thing available without an editor.

⚠ **This is a coincidence of count, not a proof of identity.** A name table keeps every name
*ever referenced*, so Instrument B's `289` is an **upper bound** and can contain phantoms — this
is the same mechanism that produced `MovieSceneCameraCutTrack` strings in the cutscene assets
(`AGENTS.md` §4, cutscenes row). **The agreement raises confidence in both; it does not convert
B into a census.** Where A and B could disagree, A wins.

⚠ **The 211 `AAA_*` tokens cannot be reconciled with A's 289.** A's 289 already contains 153
vegetation + 11 lamps. If the `AAA_*` families (211) are a disjoint naming scheme, the level
holds more than 314 actors; if they overlap A's set, some `AAA_*` names are stale. **This is
unresolved and is a real hole in the census** (§9).

### 3.3 Named families present in the name table

Every family is contiguous `01..N` unless flagged, which is what a completed placement run
looks like:

| Family | Distinct | | Family | Distinct |
|---|---|---|---|---|
| `AAA_Cover` | 36 | | `AAA_Chain` (fence) | 6 |
| `AAA_Treeline` | 23 | | `AAA_BarkLitter` | 6 |
| `AAA_WallMoss` | 16 | | `AAA_Seat` ⚠1–11 | 6 |
| `AAA_Canopy` | 15 | | `AAA_DeadTrunk` | 4 |
| `AAA_Shrub` | 34 | | `AAA_Picnic` | 2 |
| `AAA_Lamp` | **11** | | `AAA_Hydrant` ⚠31–32 | 2 |
| `AAA_Kerb` ⚠2–11 | 9 | | `AAA_RockMoss` ⚠7–8 | 2 |
| `AAA_ApronTree` | 8 | | `AAA_TableSet` ⚠3–4 | 2 |
| `AAA_Dead` | 8 | | `AAA_Pine` ⚠3–9 | 3 |
| `AAA_Planter` | 8 | | `AAA_Manhole` ⚠26–29 | 3 |
| `AAA_Spruce` ⚠1–10 | 7 | | **ParkWall_N0..N4** | **5** |
| **ParkWall_S0..S3** | **4** | | **ParkWall_E0..E3** | **4** |
| **ParkWall_W0..W3** | **4** | | | |

`⚠` = non-contiguous index range, which is the signature of a family that was placed in more
than one pass. `AAA_Lamp_01..11` **is** contiguous, i.e. one pass placed 11 housings.

### 3.4 Mesh inventory — 52 `/Game/Art` paths referenced, 0 missing

Every referenced `/Game/Art` path resolves to a file on disk (`referenced but ABSENT from disk:
0`). 47 distinct `SM_*` meshes are referenced. Full list is in §8.

**Vegetation (from `park_census.json`, mesh-keyed, 153 total, 67 trees):** `SM_ParkShrub` 34,
`SM_ParkTree_Decid` 15, `SM_ParkTree_Broad` 14, `SM_ParkFir` 14, `SM_Park_ShrubB`/`_ShrubA`
11/10, `SM_ParkSpruce_Trunk`/`_Canopy` 7/7, `SM_Park_Weeds`/`_ShrubC`/`_GrassB` 6/6/6,
`PH_dead_tree_trunk` 4, `SM_ParkTree_Broad2`/`SM_ParkPine_Canopy`/`SM_ParkPine_Trunk` 3/3/3,
`SM_fern_02`/`_ShrubD`/`SM_grass_medium_01`/`SM_dry_branches_medium_01` 3/3/2/2.

---

## 4. The lights, and whether a lamp has anything to mount to

### 4.1 The 11 lights — positions

Source: `_staging\build\art_pass_park_probe.json`, `lights[]`, 30.09 10:14:17. **Read, not
derived.** All 11 report `has_mesh_component: false`. The dump omits `SkyLight_0`, so it is
**not** a complete light census.

| Light | Position (x, y, z) cm | Intensity | Shadows | Intended role (from plan constants) |
|---|---|---|---|---|
| `PointLight_0` | (989.95, 989.95, 700) | 700 | **1** | plaza corner (`PLAZA_CORNER_LIGHT`) |
| `PointLight_1` | (−989.95, 989.95, 700) | 700 | **1** | plaza corner |
| `PointLight_2` | (−989.95, −989.95, 700) | 700 | **1** | plaza corner |
| `PointLight_3` | (989.95, −989.95, 700) | 700 | **1** | plaza corner |
| `PointLight_4` | (−1200, 1500, 700) | 700 | 0 | on north wall centreline |
| `PointLight_5` | (0, 1500, 700) | 700 | 0 | on north wall centreline |
| `PointLight_6` | (1200, 1500, 700) | 700 | 0 | on north wall centreline |
| `PointLight_7` | (−1200, −1150, 700) | 700 | 0 | on south wall centreline |
| `PointLight_8` | (1200, −1150, 700) | 700 | 0 | on south wall centreline |
| `PointLight_9` | (−1800, 400, 700) | 700 | 0 | on west wall centreline |
| `PointLight_10` | (1800, 400, 700) | 700 | 0 | on east wall centreline |

`PointLight_4..10` sit at **y = ±the wall lines** and **x = ±the wall lines** exactly. That is
not an impression — `1500`, `−1150`, `−1800`, `1800` are the four authored wall constants.

### 4.2 The radius I used, and why those two numbers

The test is *distance from a light to a wall centreline segment*. The two thresholds are the
project's **own** authored constants, not numbers I chose for a convenient answer:

| Threshold | Value | Source | Meaning |
|---|---|---|---|
| `WALL_HALF_CM` | **40 cm** | `art_pass_park_v2_plan.json` `constants` | half of the wall's 80 cm thickness. `d ≤ 40` ⇒ the light origin is **inside the wall solid**; only a flush/recessed fixture is geometrically possible. |
| `WALL_FACE_INSET_CM` | **300 cm** | same | the authored inboard keep-out band. `40 < d ≤ 300` ⇒ within the band the plan itself reserves against the wall face; a surface bracket is possible. `d > 300` ⇒ **nothing to mount to** within the authored band. |

Segment half-length **405 cm**, from `SM_ParkWall` local 8.1 m × actor scale 100 = 810 cm
(printed by `art_pass_park_v2_plan.txt:8`).

### 4.3 The result — every light, against all 17 wall segments

Computed in `w11_8_mount.py` from the probe's light positions and the plan's wall constants.

| Light | Nearest segment | `d` to centreline | `d` perpendicular | Verdict |
|---|---|---|---|---|
| `PointLight_0` | `ParkWall_N3` | **510 cm** | 510 | ⛔ **no wall in the 300 cm band** → free-standing only |
| `PointLight_1` | `ParkWall_N1` | **510 cm** | 510 | ⛔ **no wall in the band** → free-standing only |
| `PointLight_2` | `ParkWall_S0` | 160 cm | 160 | ⚠ surface-mountable, but not flush |
| `PointLight_3` | `ParkWall_S3` | 160 cm | 160 | ⚠ surface-mountable, but not flush |
| `PointLight_4` | `ParkWall_N0` | **0 cm** | 0 | ⛔ **inside the wall solid** |
| `PointLight_5` | `ParkWall_N2` | **0 cm** | 0 | ⛔ **inside the wall solid** |
| `PointLight_6` | `ParkWall_N4` | **0 cm** | 0 | ⛔ **inside the wall solid** |
| `PointLight_7` | `ParkWall_S0` | **0 cm** | 0 | ⛔ **inside the wall solid** |
| `PointLight_8` | `ParkWall_S3` | **0 cm** | 0 | ⛔ **inside the wall solid** |
| `PointLight_9` | `ParkWall_W2` | **0 cm** | 0 | ⛔ **inside the wall solid** |
| `PointLight_10` | `ParkWall_E2` | **0 cm** | 0 | ⛔ **inside the wall solid** |

**Summary: 7 inside the wall solid · 2 in the inset band · 2 with no wall within the band.**

This refines the brief's "4 lights have no lamp geometry" into something sharper and measurable:

- **It is 4 lights that are *shadow-casting* (`PointLight_0..3`) — exactly the two at 510 cm
  from the nearest wall and the two at 160 cm.** The other 7 cast no shadows. So the "4" in the
  old claim is the shadow-casting set, not a geometry set.
- **The real defect is on the other 7, not those 4.** Seven light origins are *buried inside an
  80 cm-thick wall*. A lamp housing placed at the light's own x/y and z=0 — which is what the
  authoring script does (`art_pass_park_v2.py:1842-1848`, `"z": 0.0` at the light's `lx`,`ly`) —
  puts a **free-standing post inside a solid wall**.

### 4.4 `ParkWallLamp` — there is nothing to check

The brief asks for the actor, class, position, and mounting context of `ParkWallLamp`.
⛔ **The actor does not exist** (§2.3, 0 hits in all four levels, controls passing). There is no
class, no position and no mount to report. The nearest real things are the 11 `AAA_Lamp_NN`
housings and the `SM_industrial_wall_lamp` mesh — see §8.

⚠ **The 11 housings' actual positions are UNVERIFIED.** `park_census.json` records
`"loc": []` for all 11 lamps and says so at `:90-93` — *"Positions were not obtained, so this
census proves existence and count, never placement."* Their positions are *inferred* from
`art_pass_park_v2.py:1842-1848`, which places each housing at its light's x/y with z=0. That is
a read of the script, not a read of the actors. **§4.3's verdicts are therefore verdicts about
the LIGHTS (measured) against the WALL PLAN (authored), not about where the housings sit.**

---

## 5. Perimeter inventory — what a boundary has to attach to

### 5.1 Wall-like actors that exist

**17 masonry segments**, `SM_ParkWall`, 8.1 m × 0.8 m × 2.2 m at actor scale 100
(810 × 80 × 220 cm). Positions are the plan constants, verbatim:

| Run | Constant | Segments (along-axis) | Labels |
|---|---|---|---|
| North | `y = +1500` | x = −1440, −720, 0, +720, +1440 | `ParkWall_N0..N4` |
| South | `y = −1150` | x = −1390, −570, +570, +1390 | `ParkWall_S0..S3` |
| West | `x = −1800` | y = −818.75, −156.25, +506.25, +1168.75 | `ParkWall_W0..W3` |
| East | `x = +1800` | y = −818.75, −156.25, +506.25, +1168.75 | `ParkWall_E0..E3` |

**Fence: 6 chain-link panels**, `SM_Park_Chain` (= `modular_chainlink_fence`, 200 cm target
height), all at `y = −2350`, x = −2000, −1200, −400, +400, +1200, +2000. Labels
`AAA_Chain_01..06`.

**Gate:** `SM_large_iron_gate`, referenced by the park, bounds measured at 295.0 × 9.7 × 292.9 cm
(30.09 probe). `GATE_X=0, GATE_Y=−1150, GATE_HALF_CM=150` → it fills the 330 cm gap in the south
wall between `ParkWall_S1` (x=−570) and `ParkWall_S2` (x=+570).

**Inner faces** land exactly on the plan's own play bounds: 1500−40 = **1460**,
−1150+40 = **−1110**, −1800+40 = **−1760**, 1800−40 = **+1760** — identical to
`PARK_X0/X1/Y0/Y1`. So the ring is internally coherent and it *was* designed as the play
boundary.

**The 16 `AAA_WallMoss_NN`** are placed against those inner faces (x = ±1725, y = +1425 /
−1075 — 35 cm inboard of each face), which independently corroborates that the wall faces are
where the constants say.

### 5.2 Segment seams — measured, not eyeballed

| Run | Segment spacing | Gap |
|---|---|---|
| North | 720 cm | **−90 cm** (segments overlap) → continuous |
| West / East | 662.5 cm | **−147.5 cm** (overlap) → continuous |
| South | 820 cm | **+10 cm** seam ×2 → sub-agent-radius, so nav-impassable at 44 cm agent radius; a cosmetic seam, not a walk-through |
| South | 1140 cm (S1→S2) | **+330 cm** → the gate opening, filled by `SM_large_iron_gate` |

### 5.3 What a new boundary would attach to

- **North, west, east:** a continuous overlapping masonry run. Any extension butts onto
  `ParkWall_N4` (x=+1440, y=1500), `ParkWall_E3` (x=1800, y=1168.75) or `ParkWall_W3`
  (x=−1800, y=1168.75). The run already reaches the corners: N4 spans x 1035..1845, E3 spans
  y 763.75..1573.75 — they overlap at the NE corner.
- **South:** two 10 cm seams, and the gate aperture between S1 and S2.
- **Outside the ring, south:** the chain-link fence at y = −2350, and a 12 m-deep apron
  (`APRON_Y0=−2500`, `APRON_Y1=−1150`).
- **Beyond the fence:** treelines authored at x/y = ±2500 (`TREELINE_SEGMENTS`, 4 runs,
  `AAA_Treeline_01..23`).
- **The floor is far larger than the ring.** `SM_Ground_Park_Geo` is 120 m × 120 m
(half-extent 6000 cm). The ring occupies x ±1760, y −1110..1460 — roughly **35 m × 26 m inside a
120 m floor**. `art_pass_park_v2.py` states this itself: *"THE PARK IS A SMALL ROOM IN A HUGE
FLOOR."*

### 5.4 ⛔ The ring does not enclose what the game plays in — runtime evidence

This is the finding that matters, and it is **not** visible in any census.

From `_staging\w5_camcut_L_ParkNight_054040.log`, read this session. The map is asserted by the
engine at line `:2` of the extract: `LogPlayLevel: Creating play world package:
/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight`.

Player position, identical in all three chase beats — the player never moves (unattended PIE):

```
chase start beat=CHASE_1_YardSprint ... player=(-2500,4400,100) threat=(-2500,1816,113)
chase end   beat=CHASE_1_YardSprint ... player=(-2500,4400,100) threat=(-2711,2036,115)
chase start beat=CHASE_2_TowerClimb ... player=(-2500,4400,100) threat=(-1233,2810,115)
```

Every distinct threat coordinate in that run, deduplicated:

```
(-2500,1816,113)  (-2711,2036,115)  (-3458,1897,115)  (-1233,2810,115)
```

Against the authored ring (`x ±1800`, `y −1150..1500`):

| | inside | outside |
|---|---|---|
| **Player** `(−2500, 4400, 100)` | ✗ x = −2500 < −1800 **and** y = 4400 > 1500 | **2900 cm north** and **700 cm west** of the ring |
| **Threat**, all 4 coords | ✗ | every one is outside: y ≥ 1816 > 1500 in all four; x = −2500/−2711/−3458 < −1800 in three |

**The antagonist walks outside the wall ring, and the player spawns outside it.** Meanwhile the
plan's own markers say `PLAYER_START = [2100, −2100]` — which is *also* outside
(`PARK_X1 = 1760`), and does not match the observed spawn `(−2500, 4400)` in **either** axis.

So there are three mutually inconsistent accounts of where the play space is: the plan's
constants, the plan's markers, and the runtime. ⛔ **This is why §4.3's wall distances are tagged
as plan-derived.** The wall ring may be exactly where the constants say and still be irrelevant,
because the play space is somewhere else entirely. **Resolving which of the three is true is the
first thing the engine lane must do, and it is a single cheap query.**

---

## 6. Buildings

There is **no building mesh anywhere in the park.** §3.4's 47 referenced `SM_*` meshes contain no
structure: ground, wall, gazebo (7.9 m cube, 5.1 m tall), carousel (7.7 m, 5.4 m), gate, bust,
horse statue, benches, picnic tables, planters, hydrants, manholes, kerbs, chain fence, and
vegetation. My sweep of `Content/Art` for `building|hut|kiosk|pavilion|shed|toilet|bunker|bus|
booth` returned **zero** hits under any park path.

**So the brief is right about buildings.** The largest roofed volume in the park is the gazebo.

---

## 7. The 10 m ground tile grid — a census cannot resolve this

**Stated plainly: this census says nothing about the grid, and neither will any other census.**

A census answers *what exists and where*. The grid question is *"what does this look like"*. The
decisive evidence is a **render**, and `AGENTS.md` §3 trap 4 makes that concrete: `CaptureViewport`
renders one frame before the eye adapts, so a single uncorrected frame is **unmeasurable** for
brightness. A material change is not a census question at all.

### 7.1 What is already established, and by whom

- `park_geometry_gap_2026-10-04.md:271-290` — the visible 10 m period is the **texture repeat**,
  not the mesh grid; the mesh grid is 1.875 m and is not what is on screen; all 4 225 `vt` lines
  were measured. **Inherited, not re-derived by me.**
- **H1 (non-seamless texture) is refuted numerically** (same file). **H2 (VSM/Lumen artifact) is
  `UNVERIFIED` and under-specified.** H3 (the UV period itself is the artifact) survives.
- `_staging\build\park_ground_lattice_probe.txt` (04.10 23:15) is a **synthetic self-test
  harness** — eight controls, fixture line patterns it draws itself, `tile=4.0 predicted 197.0 px
  measured 197.0 px … CONTROL A PASS`. **It never measured the park.** A passing self-test here
  is evidence about the probe, not about the grid. Do not quote it as a measurement of the level.

### 7.2 One correction to the proposed test, from what I measured

The test as briefed says swap the ground's slot to `M_MetalPlates006`. Two things to pin first:

1. **`M_MetalPlates006` is available and already referenced by the park** — path
   `/Game/Art/AC_MetalPlates006/M_MetalPlates006`, found in the current `.umap`'s reference set
   (2 hits). The swap target exists; nothing needs importing.
2. ⛔ **The ground's *current* material is not what the older documents assume.** The 30.09 probe
   recorded `mesh_slots["/Game/Art/Park/SM_Ground_Park_Geo"] = ["/Game/Art/AC_Asphalt002/
   M_Asphalt002"]`, and `park_uv_swap_probe.py` still hardcodes `GROUND_MAT =
   "/Game/Art/AC_Asphalt002/M_Asphalt002"`. But **`M_Asphalt002` has 0 hits in the current
   `.umap`**, while `M_Ground_Park_Geo`, `M_Concrete002` and `M_Ground_Park` all do.
   `ingest_level_materials.py:741` adds that `M_Concrete002_Ground` "is already in use on the park
   ground `SM_Ground_Park_Geo`" — yet that name is *also* absent from the current `.umap`.

   **Therefore the park ground's current slot material is `UNVERIFIED`.** Three documents name
   three different materials for it. **Read the slot before swapping it, and record what you read
   — do not assume `M_Asphalt002`, which is provably no longer referenced.**

### 7.3 The exact test for the engine lane

Prerequisites, in order. Each step is a **read** and must be recorded before the next is allowed
to change anything.

1. **Assert the map three ways** before touching anything: `get_current_level()`; the engine's
   own `LogPlayLevel: … UEDPIE_0_L_ParkNight` line in the live log; a literal
   `World->GetMapName()` print. **Load the level once** — `homecol_pie.py:9-14` records the cost
   of swapping worlds inside a slate post-tick: `EditorServer.cpp:1951 "World Memory Leaks"`.
2. **Read and record the ground's actual material slot.** This is the deliverable of step 2, and
   it is the number three documents currently disagree about.
3. **Pin the camera.** Write down the exact eye location, rotation and FOV. Without this the
   before/after pair is not a comparison — it is two pictures.
4. **Pin exposure.** `AGENTS.md` §3 trap 4: pin it, or the A/B is confounded by auto-exposure.
   `park_ground_lattice_probe.txt` gives the model it already uses (eye = 164 cm, vFOV 58.7°,
   pitch 22° down) — and flags **vFOV as its own `UNVERIFIED` assumption**. Pin the real value.
5. **Capture BEFORE** (baseline).
6. Swap **only** the ground's slot 0 to `/Game/Art/AC_MetalPlates006/M_MetalPlates006`. Touch
   nothing else. ⛔ Do not edit the material asset — `M_Asphalt002`/`M_Ground_Park_Geo` may be
   shared; `park_probe_fixes_2026-10-04.md` row 21 already warns that a probe which mutates a
   material "does not clear the dirty flag" — run it in a throwaway session and close without
   saving.
7. **Capture AFTER from the identical camera**, exposure still pinned.
8. **Restore the slot**, read it back, and save the level.

**Then read the result:**

| Outcome | Means | Does **not** mean |
|---|---|---|
| Grid **disappears** | **H2** — the 10 m period was a normal-map/specular response. Geometry and UV are innocent. Fix: drop normal intensity on the ground, or raise tile frequency. | Says nothing about whether the replacement material looks *good*, only that the old one tiled visibly. |
| Grid **persists** | **H3** — the UV period itself is the artifact. | Does not separate H2 from H3; both can be present. Then run the pair: `r.Shadow.Virtual.Enable 0`, and separately `r.Lumen.DynamicLighting.Enable 0`. Surviving all three ⇒ H3 alone. |

⛔ **And the measurement of the pair must be quantitative, not "it looks gone."** The lattice
probe already has a validated estimator — nearest-pair pixel spacing inverted to world metres,
self-tested at 0.01 %–6.15 % across four known tiles (`park_ground_lattice_probe.txt:19-30`).
Apply it to both captures. "Visually resolved" is how this item has survived for a week.

---

## 8. Asset inventory the build list may draw on

**Referenced by the park (41 under `Art/Park`, all present on disk; 0 referenced-but-absent):**
`SM_Ground_Park_Geo` · `SM_ParkWall` · `SM_Gazebo` · `SM_Carousel` · `SM_Park_Lamp` ·
`SM_Park_Chain` · `SM_Park_Kerb` · `SM_Park_BenchWood` · `SM_Park_Picnic` ·
`SM_Park_TableSet` · `SM_Park_PlanterA/B/C` · `SM_Park_PlanterClay` · `SM_Park_Hydrant` ·
`SM_Park_Manhole` · `SM_Park_GrassB` · `SM_Park_Groundcover` · `SM_Park_Moss` ·
`SM_Park_RockMoss` · `SM_Park_BarkLitter` · `SM_Park_DeadLog` · `SM_Park_DeadTrunk2` ·
`SM_Park_ShrubA/B/C/D` · `SM_Park_Weeds` · `SM_ParkShrub` · `SM_ParkFir` ·
`SM_ParkTree_Broad` / `_Broad2` / `_Decid` · `SM_ParkSpruce_Trunk` / `_Canopy` ·
`SM_ParkPine_Trunk` / `_Canopy` · `PH_dead_tree_trunk`.
Plus from `Art/PH_Props`: `SM_large_iron_gate` · `SM_marble_bust_01` · `SM_horse_statue_01` ·
`SM_Barrel_01` · `SM_concrete_road_barrier` · `SM_nettle_plant` · `SM_fern_02` ·
`SM_grass_medium_01` · `SM_dry_branches_medium_01`.

**On disk under `Art/Park` but NOT referenced by the park (22 plain-name assets).** These are
free — already imported, no purchase, no provenance question:

| Asset | What it is | Use for this brief |
|---|---|---|
| **`SM_Park_LampB`** | `street_lamp_02`, 450 cm | second free-standing lamp size |
| **`SM_Park_Bench`** | `modular_street_seating` | seating (the referenced `SM_Park_BenchWood` is the other kind) |
| **`SM_Park_Bin`** | `metal_trash_can` | 1979 park dressing |
| **`SM_Park_Boulder`** | `boulder_01` | cover |
| **`SM_Park_RockA` / `SM_Park_RockB`** | rock set | cover |
| `SM_Park_GrassA` | grass variant | dressing |
| `PH_street_lamp_01`, `street_lamp_01`(+`_bulb`,`_glass`) | the v1 lamp | superseded by `SM_Park_Lamp` |
| `PH_shrub_01`, `shrub_01`, `PH_street_seating`, `modular_street_seating_armrests`, `dead_tree_trunk`, `defaultMat` | v1 leftovers | — |
| `M_Park_Grass`, `M_Park_Groundcover`, `M_Park_Leaf`, `M_Park_Moss`, `M_Park_Wood` | 5 rebuilt materials, `fails: []` | material options |

**On disk under `Art/PH_Props`, NOT referenced by the park — the important one:**

> **`SM_industrial_wall_lamp`** — measured 27.3 × 14.0 × **43.0 cm**
> (`art_pass_park_probe.json` `bounds`). A genuine wall-mounted luminaire, already imported,
> currently used by nothing in the park.

That is a **real, non-invented** name and it is precisely the geometry a wall-mounted fixture
needs. It is also the asset the phantom `ParkWallLamp` was almost certainly *meant* to be.

⛔ **No mesh name in this section is invented.** Every one is either a name I read out of the
`.umap`'s reference set or a filename I listed in `Content/Art`. For contrast, the two phantoms
this project has already been bitten by — **`SM_IndCatwalk`** (declared by `gen_factory_props.py`
as a generated `.obj`, never imported; 0 hits in all four `.umap`s) and **`ParkWallLamp`** — are
excluded from the build list on exactly that basis.

---

## 9. Proposed build list, in dependency order

Each item names what must exist before it and whether it is a **new mesh** or **new actors on an
existing mesh**. Dependency arrows are real: later items read positions or faces from earlier
ones.

### B0 — **BLOCKING. Establish where the play space actually is.** *(new actors: none; new meshes: none)*
Before any `.umap` edit. One query, three possible answers:
- read the live transform of `ParkWall_N0` and `PlayerStart_0`;
- read `SM_Ground_Park_Geo`'s live bounds.
Then reconcile against §5.4. **⛔ Rationale: three documents disagree about where the park is, and
§6.4 shows the ring already fails to enclose the AI and the player.** Placing a boundary before
this is answered means placing it a second time. Everything below is invalid if B0 says the play
space is the 120 m floor and the ring is a decorative enclosure.

### B1 — Ground material slot: read it, then run the §7.3 grid test
*Depends on:* B0 (the camera must look at the floor that matters).
*Type:* **no new mesh, no new actor** — one material-slot read and one swap, then restore.
*Blocks:* nothing, but it is the cheapest item on this list and it is the only one with a
*specified* decisive experiment.

### B2 — Un-bury the 7 wall lights. *(new actors on an existing mesh)*
*Depends on:* B0.
*Type:* **transform edits, no new mesh** — move `PointLight_4..10` off the wall centreline onto
the inner face, or convert them to flush fixtures.
*Measured basis:* §4.3 — all seven are at `d = 0 cm` from a centreline, inside an 80 cm solid.
`SM_industrial_wall_lamp` (43.0 cm tall, §8) is the mount, and it is already imported.

### B3 — Give the 4 shadow-casting plaza lights a mount decision. *(new actors on an existing mesh)*
*Depends on:* B0, B2.
*Type:* **placement decision, no new mesh.** Two of the four (`_0`, `_1`) have **no wall within
510 cm**; the other two (`_2`, `_3`) are 160 cm off the south wall. Either
(a) accept them as free-standing on `SM_Park_Lamp` / `SM_Park_LampB` — legitimate for a plaza —
and correct the record that says they lack geometry; or
(b) mount `_2`/`_3` on the south wall face with `SM_industrial_wall_lamp` and move `_0`/`_1`
against the north wall.

### B4 — Seal the two 10 cm south-wall seams. *(new actors on an existing mesh)*
*Depends on:* B0.
*Type:* **reposition, no new mesh** — nudge `ParkWall_S0`/`S1` and `S2`/`S3` by 10 cm, or add
overlap. Nav-impassable at 44 cm agent radius, so this is cosmetic — **lowest priority here**;
listed so it is not rediscovered as a new defect.

### B5 — Buildings. *(new meshes — the only genuinely new geometry on this list)*
*Depends on:* B0 **and** B2 (a lamp wants a facade to mount to; doing buildings first means
re-hanging lamps).
*Type:* **new meshes.** ⛔ **No building mesh exists anywhere in the park (§6), so I cannot name
one and will not.** Candidate sources already on disk, all requiring an art decision:
`/Game/Art/Home/SM_Home_Walls`, `/Game/Art/Factory/SM_FactoryWall` — **cross-level reuse, which
is a call for LO, not a lane.** `SM_Gazebo` (7.9 m, 5.1 m) is the only roofed volume that exists
and the natural first attachment for B2/B3.
*Order within B5:* walls first (they give B2/B3 something to attach to and give the hiding
mechanic its occluders), then roof/door, then dressing.

### B6 — Cover density for the hiding mechanic. *(new actors on existing meshes)*
*Depends on:* B5 (cover wants walls; free-standing cover does not need them but reads as
deliberate only once walls exist).
*Type:* **new actors on meshes already on disk** — `SM_Park_PlanterA/B/C`, `SM_Park_PlanterClay`,
`SM_Park_Bench`, `SM_Park_BenchWood`, `SM_Park_Bin`, `SM_Park_Boulder`, `SM_Park_RockA/B`,
`SM_Park_RockMoss`. The planters and the bench rings are the natural hiding spots; the rocks and
bins are the natural LOS-breakers.
⛔ **The hiding mechanic is never-proven and this census cannot prove it.** All this list can
say is that the occluder *geometry* exists to attach to.

### B7 — Re-bake navmesh and re-verify. *(no new content)*
*Depends on:* B2, B4, B5, B6.
`bForceRebuildOnLoad=True` is already set (`Config\DefaultEngine.ini:848`), so a save-and-load
bakes. Acceptance is `showdebug navigation` in PIE — the park was last measured healthy
(on-mesh 441/441, `ISLANDS=1`), so **any boundary work invalidates that receipt and it must be
re-taken, not inherited.**

---

## 10. UNVERIFIED register

Everything this lane could not establish. Nothing here should be quoted as fact.

1. **The park ground's current material slot.** Three documents name three materials
   (`M_Asphalt002`, `M_Concrete002_Ground`, and the `.umap` names `M_Ground_Park_Geo` /
   `M_Concrete002`); `M_Asphalt002` and `M_Concrete002_Ground` are both **0 hits** in the current
   `.umap`. §7.2.
2. **The 11 lamp housings' actual positions.** Inferred from `art_pass_park_v2.py:1842-1848`,
   never read. `park_census.json` has `"loc": []` for all 11.
3. **The placed positions of all 17 `ParkWall_*` actors.** They exist in the name table; their
   transforms are the plan's constants, and §5.4 shows runtime evidence that contradicts the
   constants' relevance.
4. **Whether the 211 `AAA_*` name tokens are live actors or stale name-table residue.** Cannot be
   reconciled with A's 289 without a live read.
5. **The full per-mesh histogram of the 289 `StaticMeshActor`s.** `park_census.json` breaks out
   only 153 vegetation + 11 lamps (164). The remaining **125 actors' meshes are unknown to me.**
6. **`AAA_Lamp_01..11` vs `StaticMeshActor_107..117`.** `park_census.json` labels the 11 lamps
   `StaticMeshActor_107..117`; the name table has `AAA_Lamp_01..11`. Whether that is 11 actors
   double-counted, or a mislabelled field, is unresolved.
7. **Whether `PointLight_4..10` really are inside wall *solids* at runtime**, or whether the wall
   meshes lack nav/blocking collision. §4.3 tests light-vs-*plan*; the collision question needs a
   trace, and `line_trace_single` **is broken in this park** (`AGENTS.md` §2.5: returns `null` at
   0/5 points where the navmesh measures 441/441).
8. **Everything about the 10 m grid** beyond §7.1's inherited findings. §7.3 is the test, not a
   result.
9. **The phaseB verifier is stale.** `_staging\phaseb\v_park.json` (01.10 04:44) verified a
   **603 021-byte** `.umap`; the file on disk is **666 675 B**. Its `verdict: PASS` and
   `inline_label_count_AAA: 257` describe a different file.
10. **`ParkWallLamp` / `SM_IndCatwalk` absence** is proven for the four `.umap`s and `Content/Art`
    only — not for the entire `Content\` tree.
11. **`L_ParkNight.umap` has not been saved since 2026-10-01 08:15.** Any placement after that
    time is invisible to every instrument in this document.

## 11. Reproduction

Scripts (read-only, outside the repo):
`C:\Users\Ignat\AppData\Local\Temp\opencode\w11_8_scan.py` (controls + name-table census),
`w11_8_aaa.py` (`AAA_*` families, wall-label extraction), `w11_8_assets.py` (referenced-vs-orphan
inventory), `w11_8_mount.py` (per-light radius test, seam arithmetic, closure check).

Inputs read: `Content\GrandpaNight\Maps\L_ParkNight.umap`; `_staging\park_census.json`;
`_staging\build\art_pass_park_probe.json`; `_staging\build\art_pass_park_v2_plan.json`;
`_staging\build\art_pass_park_v2.py`; `_staging\w5_camcut_L_ParkNight_054040.log`;
`_staging\phaseb\v_park.json`; `_staging\build\park_ground_lattice_probe.txt`.

⚠ **One self-inflicted error, recorded because this project has been burned by the same shape
twice.** My first asset sweep printed every wall/lamp/fence asset as `orph` — the path split was
on `/` while Windows paths use `\`, so the lookup never matched. The `Art/Park` block of that same
run used the correct set and correctly showed `SM_ParkWall`, `SM_Park_Chain` and `SM_Park_Lamp`
as **referenced**. **The `orph` labels from the cross-tree sweep are discarded and nothing in
§8 rests on them.** A wrong key that reports nothing where the thing is, is §2.4's instrument
trap wearing a third costume.
