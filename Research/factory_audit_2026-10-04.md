# `L_FactoryNight` — first audit

**Date:** 2026-10-04
**Lane:** read-only analysis. No build, no test run, no editor, no `.uasset`/`.umap`
modified. One file written: this one.
**Target:** `Content\GrandpaNight\Maps\L_FactoryNight.umap`, **445 803 B**,
mtime **01.10.2026 5:32:48**.

---

## 0. The premise inverted again — and the instrument that proves it

The brief said to assume the factory is probably better built than believed, the way the
park audit inverted its premise. **It is.** The factory is not a partial shell. It is
**227 actors**, including **196 static mesh actors, 11 point lights, 6 spot lights, 2
player starts, 2 directional lights, 2 reverb zones, a navmesh bounds volume and a
Recast navmesh** — and **zero** engine basic shapes.

Every number below is a byte measurement, not an editor query. `find_actors(name=…)` was
**not** used for any count, per the brief's warning.

### 0.1 Control results — the instrument was proved before it was trusted

A count is worthless without a known-positive control, so the scanner was first run
against the **already-audited park** and its committed census
(`_staging\park_census.json`). Both halves must come from a command run in this session.

| Class | `_staging\park_census.json` (committed) | This session, byte scan | Match |
|---|---|---|---|
| **total actors** | **314** | **314** | ✅ |
| StaticMeshActor | 289 | 289 | ✅ |
| PointLight | 11 | 11 | ✅ |
| AudioVolume | 3 | 3 | ✅ |
| PlayerStart | 2 | 2 | ✅ |
| DirectionalLight / SkyLight / SkyAtmosphere / ExponentialHeightFog / NavMeshBoundsVolume / PostProcessVolume / TargetPoint | 1 each | 1 each | ✅ |
| RecastNavMesh | 1 | 1 | ✅ |

Two independent positive controls inside the scan itself:

- `L_ParkNight` mesh vocabulary returned **46** `SM_*` names including
  `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Carousel`, `SM_Gazebo` — exactly the four
  `METER_SCALE_100_MESHES` of `_staging\geo\gn_levelgen_contract.py:98`.
- The label scan returned **`AAA_Lamp` × 11**, matching `park_census.json:20`
  `"lamp_count": 11`.

**The scan is trustworthy. Its numbers are evidence.**

### 0.2 The instrument, and the two traps that had to be defused

Three separate instruments, deliberately not sharing code paths:

1. **Actor census** — the package stores a comma-separated chunk pairing every level
   actor with its class:
   `L_FactoryNight:PersistentLevel.StaticMeshActor_10,/Script/Engine.StaticMeshActor,`
   A byte regex recovers `{actor, class}` pairs. Framing-independent.
2. **Name/asset vocabulary** — structural FString scan. UE serialises every FString as
   `[int32 len][utf8 bytes][NUL]`, where **len = strlen + 1**. 680 FStrings recovered.
3. **Authored ActorLabels** — `gameplay_factory.py:320-328` already established that UE5
   actor labels are **FStrings past the name table**, not FNames, so a name-table walk
   cannot see them. 284 label-shaped tokens recovered.

**Trap 1 — the header walk is a liar.** A hardcoded
`Tag/Legacy/UE3/UE4/UE5/8×zero/GUID/customVersions` walk read the custom-version
container count as **264 341** and ran off the end of the file. It produced a
plausible-looking header and total garbage after it. Replaced with **longest-run
detection**.

**Trap 2 — the name table is self-synchronising, and padding fakes it.** The real
entry layout here is `[uint32 hash][int32 len=strlen+1][bytes incl. NUL]` — verified on
six consecutive `L_ParkNight` entries at `0x2022..0x2040`. Two consequences:

- Starting a few bytes late still decodes to the *correct end offset*, so many offsets
  parse "successfully". Only the **longest** run is the true start.
- `00 00 00 00` padding decodes as **unlimited zero-length FStrings**. Scoring on run
  *length* makes a padding block win every time. Scoring on **non-empty** names is
  mandatory. My first attempt scored on length and returned 420 empty strings.

**Also measured and rejected:** the real name table (park: `0x295..0x28C2`, 364 names)
contains **zero** actor instance names — no `StaticMeshActor_*`, no `PlayerStart_*`. A
name-table-only census of this project would have reported **0 actors in the park**,
which is false by a factor of 314. The soft-path chunk is the census instrument; the
name table is the *vocabulary* instrument. They are not interchangeable.

---

## 1. Full actor census of `L_FactoryNight.umap`

**227 actors.** 226 class-paired + 1 object-path-only.

### 1.1 By class

| Class | Count | Actor names |
|---|---|---|
| `StaticMeshActor` | **196** | `StaticMeshActor_0` … `StaticMeshActor_195` (contiguous, no gaps) |
| `PointLight` | **11** | `PointLight_0` … `PointLight_10` |
| `SpotLight` | **6** | `SpotLight_0` … `SpotLight_5` |
| `DirectionalLight` | **2** | `DirectionalLight_0`, `DirectionalLight_1` |
| `PlayerStart` | **2** | `PlayerStart_0`, `PlayerStart_1` |
| `AudioVolume` | **2** | `AudioVolume_0`, `AudioVolume_1` |
| `SkyAtmosphere` | 1 | `SkyAtmosphere_0` |
| `SkyLight` | 1 | `SkyLight_0` |
| `ExponentialHeightFog` | 1 | `ExponentialHeightFog_0` |
| `PostProcessVolume` | 1 | `PostProcessVolume_0` |
| `TargetPoint` | 1 | `TargetPoint_1` |
| `NavMeshBoundsVolume` | 1 | `NavMeshBoundsVolume_0` |
| `GNThreat` | 1 | `BP_Threat_C_0` |
| `RecastNavMesh` | 1 | `RecastNavMesh` (object-path only, class unresolved) |
| | **227** | |

The park's threat appears as `BP_Threat_C_0` with class `GNThreat`; the park census
recorded the class as `BP_Threat_C`. Same actor, and the one class-name discrepancy
between this audit and `park_census.json` — it is the C++ base class vs the Blueprint
class, not a missing actor.

**Total lights:** 20 light actors — 11 point + 6 spot + 2 directional + 1 skylight.
**Note the 2 directional lights.** The park has 1. An interior factory with two
directionals is a probable leftover, since directionals are outdoor lighting.

### 1.2 Authored labels (the author-facing names)

The object names above are UE defaults. The real inventory is in the labels:

- **Room / zone markers:** `FZ_Hall_Main`, `FZ_Duct_Bay`, `PPV_NightGrade`,
  `NavMeshBounds_Factory`, `PS_Ignat`, `PS_Ignat_Factory`, `TP_Grandpa_Factory`
- **Walls:** `SM_Wall_N`, `SM_Wall_S`, `SM_Wall_E`, `SM_Wall_W` — **4, one per cardinal side**
- **Ceilings:** `SM_Ceiling_00` … `SM_Ceiling_12` — **13**
- **Pillars:** `SM_Pillar_0` … `SM_Pillar_3` — **4**
- **Machines:** `SM_Machine_0`…`_5`, `SM_Machine_B0`…`_B5` — **12**
- **Shelves:** `SM_Shelf_NW`, `SM_Shelf_SE`, `SM_Shelf_B0`, `SM_Shelf_B1` — **4**
- **Ducts:** `SM_Duct_{0..4}_{0..4}` — **25**
- **Barrels:** `SM_Barrel_0`…`_3`, `SM_Barrel_01`, `AAA_Barrel_02_00/_01`,
  `AAA_barrel_03_00`, `AAA_wine_barrel_01_00`, `AAA_wooden_barrels_01_00` — **10**
- **Ladders:** `Ladder_1`, `Ladder_2`, `AAA_ladder_sectioned_01_00/_01`,
  `AAA_wooden_ladder_02_00/_01`, `SM_wooden_ladder`, `AAA_modular_fire_escape_00` — **8**
- **Floor:** `SM_FactoryFloor` **and** `SM_FactoryFloor_v2` — both present
- **Brush:** `Brush0` (the BSP default brush; see §4)

**Two player starts is a real finding.** `PS_Ignat` and `PS_Ignat_Factory`. The park also
has 2 and its second start is the one `H_runH_allgn.log` credits with
`player=(-2500,4400,100)`. The factory's second start is **unverified** as accepted by
the GameMode — see §6.

---

## 2. Greybox assessment — **the factory is 0 % greybox**

| Marker | Files in `Content\` containing it |
|---|---|
| `/Engine/BasicShapes` | **0** |
| `BasicShapes/Cube` | **0** |
| `BasicShapes/Cone` / `Sphere` / `Cylinder` / `Plane` / `Box` | **0** each |
| `StarterContent` | **0** |
| `Starter_` | **0** |

**Files walked: 646.** Controls, run first: `Game` in **646/646**, `StaticMesh` in
**384/646**, `Factory` in **411/646**. Instrument **PROVEN**, so the zeros are earned.
This independently reproduces the prior lane's finding.

**Greybox ratio: 196 authored / 196 authored = 100 % authored, 0 % engine shape.**
Every `StaticMeshActor` resolves to an asset under `/Game/Art/`.

**The basic shapes were there and were deliberately removed.**
`_staging\geo\gen_factory.py:1`:

> `"""Factory interior/exterior meshes to replace /Engine/BasicShapes in L_FactoryNight.`

So a previous lane authored purpose-built meshes specifically to delete greybox from this
map. The zero is a *fix*, not an absence — which is why it is worth stating.

### 2.1 Authored asset inventory

`/Game/Art/Factory/` on disk — **both generations present**, 11 files:

```
SM_FactoryColumn.uasset        18 345 B    SM_FactoryColumn_v2.uasset   19 543 B
SM_FactoryFloor.uasset         55 583 B    SM_FactoryFloor_v2.uasset    78 696 B
SM_FactoryMachine.uasset       22 383 B    SM_FactoryMachine_v2.uasset  22 766 B
SM_FactoryShelf.uasset         21 700 B    SM_FactoryShelf_v2.uasset    21 543 B
SM_FactoryWall.uasset          21 333 B    SM_FactoryWall_v2.uasset     23 301 B
defaultMat.uasset               9 337 B
```

⚠ `defaultMat` is a 9 337 B placeholder. `art_pass_factory.py:1617-1638` records that
all five `*_v2` meshes used to read `defaultMat` and were repointed to
`M_Concrete002` / `M_MetalPlates006`. The three materials the map still references are
exactly:

- `/Game/Art/AC_Concrete002/M_Concrete002`
- `/Game/Art/AC_Concrete002/M_Concrete002_Ground`
- `/Game/Art/AC_MetalPlates006/M_MetalPlates006`

**Three materials for a 120 m factory.** `author_factory_materials.py` owns a richer
wet-rusted `M_Factory_*` set that this map does **not** reference. **No leather, no wet
floor, no puddle material.**

Also present: `/Game/Art/PH_Industrial/` (6 meshes incl. `SM_modular_factory_facade`,
`SM_overhead_crane`, `SM_rollershutter_door`) and `/Game/Art/PH_Props/` (~50 ambientCG
meshes). Reverb assets: `RE_GN_Factory_Hall`, `RE_GN_Factory_Bay`.

---

## 3. Against the GDD, item by item

`GDD.md:78`, quoted exactly:

> **Фаза 2 — «Кожзавод №4» (заброшенный завод).** Игнат бежит внутрь, потому что дверь
> подъезда не открывается, а дождь стал ливнем. Завод — где дед работал полвека
> сапожником. Внутри: станки, кожа, сушка, бочки, цеха. Дед меняет тактику: меньше
> ходит, больше **слушает стоя** — и рывками. Укрытия: под столами, в шкафах, за
> стеллажами. Фонарик тут почти бесполезен (всё отражается в лужах и маскирует) —
> приходится идти на слух. Дожить до рассвета 6:00 на втором этаже сушильного цеха.

| GDD item | Authored geometry | Verdict |
|---|---|---|
| **станки** (machines) | `SM_FactoryMachine_v2` ×12 placements; `AAA_old_drill_press_00/_01`; `AAA_drill_press_01_00`; `AAA_old_military_compressor_00`; `AAA_portable_generator_00/_01`; `AAA_portable_welding_cart_00/_01`; `AAA_ceiling_fan_00`; `AAA_power_box_01` ×2 | ✅ **PRESENT, generously** |
| **кожа** (leather) | `SM_FacAAA_leather_cleaner_can` ×2 only (`AAA_leather_cleaner_can_00/_01`) | ⚠ **NEARLY ABSENT.** A can of cleaner. **No hides, no rolled leather, no cutting table, no shoemaker's bench.** The single most identity-defining prop of a *shoemaker's* factory is absent |
| **сушка** (drying) | nothing. Zero `Dry`/`Drying` tokens in 445 803 bytes (ASCII **and** UTF-16) | ❌ **MISSING** |
| **бочки** (barrels) | 10 barrel placements + `SM_FacAAA_wine_barrel_01`, `SM_FacAAA_wooden_barrels_01`, `AAA_can_rusted_00` | ✅ **PRESENT** |
| **цеха** (workshops) | `FZ_Hall_Main` (one large hall) + `FZ_Duct_Bay`; 13 `SM_Ceiling_*`, 25 `SM_Duct_*`, 12 machines, 4 shelves | ✅ **PRESENT as two spaces** — but the GDD's plural *цеха* reads as several workshops and there are two |
| **второй этаж сушильного цеха** (2nd floor of the drying shop — **the win location**) | **zero.** No `Second`/`Upper`/`Floor2`/`Level2`/`Catwalk`/`Mezzan`/`Stair` token anywhere. Vertical access exists as **ladders only** (`Ladder_1/2`, 4 `AAA_ladder_*`, `SM_wooden_ladder`, `AAA_modular_fire_escape_00`) but **no upper deck exists to reach** | ❌ **MISSING — this is the win location** |
| **лужи** (puddles) | zero. `AAA_water_manhole_cover_00/_01/_02` is a manhole, not a puddle. No puddle material among the 3 | ❌ **MISSING.** `Research\asset_sources_wave_2026-09-30.md:207`: *"Do not model a puddle mesh"* — correct as art direction, but then the wetness must live in the material, and it does not |
| **укрытия: под столами** (under tables) | `AAA_metal_stool_01_00/_01/_02` — **stools, not tables** | ⚠ **WRONG FURNITURE** |
| **укрытия: в шкафах** (in cabinets/lockers) | **zero.** No cabinet, locker, or wardrobe mesh in 646 files | ❌ **MISSING** |
| **укрытия: за стеллажами** (behind shelving) | `SM_FactoryShelf_v2` ×2 + `SM_Shelf_NW/SE/B0/B1` + `AAA_steel_frame_shelves_01_00/_01` + `AAA_worn_metal_rack_00/_01` — **10 racks** | ✅ **PRESENT** |

**Instrument note on the negative.** A zero is only valid if the instrument is proved.
The same sweep returned `leather` = **4** hits, all genuine
(`/Game/Art/PH_Props/SM_FacAAA_leather_cleaner_can` at `0x1ADA`,
`AAA_leather_cleaner_can_00` at `0x50A0B`, `_01` at `0x50ACF`). It also returned
`last` = **17**, which I checked and **discarded** — every one is a substring of
`p**last**ic_crate` / `pipes_p**last**ic`. The zeros for `Drying`, `Second`, `Upper`,
`Shop`, `Catwalk` and `Locker` are valid zeros on a proved instrument.

### 3.1 The GDD mechanic with the least geometry behind it

`Фонарик тут почти бесполезен (всё отражается в лужах и маскирует)` — the flashlight is
useless because everything reflects in the puddles. This is the factory's *defining*
mechanic and the reason the phase exists. **There are no puddles and no wet material.**
The floor is `M_Concrete002`. As shipped, the factory's central mechanic has no surface
to act on.

---

## 4. Enclosure and scale

### 4.1 The scale question is settled by measurement, not by inference

I first tried the cheap route — counting the float bit-patterns for `1.0` and `100.0` in
each map. **It failed as an instrument and I am not claiming it.** Both patterns occur
hundreds of times in *all four* maps (`1.0`: 520/388/500/770; `100.0`: 519/408/523/843),
because binary data is full of coincidental matches. A method that returns the same
answer for every map discriminates nothing.

What works is measuring the **source `.obj` files**, whose vertex coordinates are the
authored units with no engine round-trip:

| Source `.obj` (authored units) | span X × Y × Z | Regime |
|---|---|---|
| `SM_Ground_Park_Geo.obj` | `120.00 × 120.00 × 0.22` | **METRES** → 120 m plate |
| `SM_ParkWall.obj` | `8.12 × 0.80 × 2.20` | **METRES** → 812 × 80 × 220 cm at scale 100; a 2.2 m wall ✓ |
| `SM_FactoryFloor.obj` | `12000.00 × 5.56 × 12000.00` | **CENTIMETRES** → 120 × 120 m plate |
| `SM_FactoryWall.obj` | `12000.00 × 76.83 × 900.00` | **CENTIMETRES** → **120 m long × 0.77 m thick × 9 m tall** |
| `SM_FactoryColumn.obj` | `136.00 × 136.00 × 800.00` | **CENTIMETRES** → 1.36 m square, 8 m tall |
| `SM_FactoryMachine.obj` | `400.00 × 209.00 × 354.00` | **CENTIMETRES** → 4.0 × 2.1 × 3.5 m machine |
| `SM_FactoryShelf.obj` | `800.00 × 200.00 × 600.00` | **CENTIMETRES** → 8.0 × 2.0 × 6.0 m rack |

**The ratio between the two regimes is ~100×, which is exactly the actor-scale factor.**
This is a direct, falsifiable measurement.

**Verdict: the factory is in the CENTIMETRE regime at actor scale 1. Correct, and no
wrong-scale mesh was found.** Corroborated by two independent sources:

- `_staging\geo\gen_factory.py:3-6`:
  > `UNIT CONTRACT (measured, not assumed): the OBJ importer treats 1 file unit as 1 UE unit = 1 centimetre, so world_cm = file_span * actor_scale. Everything here is therefore authored in CENTIMETRES and placed with actor scale 1.`
- `_staging\geo\gn_levelgen_contract.py:94-98`:
  > `FOUR meshes in this project are authored in METRES and placed at actor scale 100: SM_Ground_Park_Geo, SM_ParkWall, SM_Gazebo, SM_Carousel (AGENTS.md 2.2). EVERYTHING ELSE ... is authored in CENTIMETRES at actor scale 1.`
  > `METER_SCALE_100_MESHES = ("SM_Ground_Park_Geo", "SM_ParkWall", "SM_Gazebo", "SM_Carousel")`

⚠ **Small discrepancy, flagged not resolved:** `gen_factory.py:6` says the park "relies
on a **x120** actor scale" while `gn_levelgen_contract.py:98` and AGENTS.md §2.2 say
**100**. The measurement above supports **100** (`8.12 × 100 = 812 cm` is a plausible
wall segment). Cosmetic, but it is a units statement in a generator docstring and should
be corrected.

### 4.2 Interior dimensions

| | Park | Factory | Ratio |
|---|---|---|---|
| Usable interior (wall line) | **35.2 × 25.7 m** | **~120 × 120 m** | **15.9× the area** |
| Floor plate | 120 × 120 m | 120 × 120 m | same plate |
| Ceiling height | — | **9 m** (`SM_FactoryWall` Z span) | — |
| Walls | 17 (audited) | **4** (`SM_Wall_N/S/E/W`) | fewer, far longer |

**A factory should be substantially larger than the park. It is — by a factor of ~16.**

**Enclosure verdict: YES, and it closes.** Floor `SM_FactoryFloor_v2` (120 × 120 m),
four walls of 120 m × 9 m on the cardinal sides, and **13 ceiling panels**. Walls +
floor + ceiling all exist as authored assets, and the 4-wall cardinal naming is a
deliberate enclosure, not a scatter.

⚠ **What I cannot claim:** whether the 4 walls are actually *placed* at the plate edges.
I read **mesh dimensions, not actor transforms** — those live in export data I could not
frame (§0.2). `art_pass_factory_v2.py:2093-2099` independently confirms the floor's real
bounds as `(12000, 6, 12000)` cm and notes *"the 6 cm THICK axis is Y, so the floor mesh
reads as a floor because the ACTOR is rotated"*. So mesh bounds alone cannot even settle
orientation. **Wall placement and the resulting walkable area are `UNVERIFIED`.**

For scale, `fix_navmesh.py:919` carries the 2026-09-29 factory geometry AABB as
`X −6143.70..6916.00, Y −6916.00..6030.00, Z −200..2700.00` cm ≈ **130 × 129 × 29 m**,
which corroborates a 120 m plate with props reaching 27 m (ducts, crane, fire escape).
That baseline is **5 days stale and the map has changed since** (it was 376 886 B on
2026-09-30 per `gameplay_factory.py:320`; it is 445 803 B now).

**`Brush0` is the BSP default brush.** `known-false-claims.md:27` — `RepairDefaultBrush()`
re-spawns a 256 cm cube on every world init and `SetNotForClientOrServer()` keeps it out
of every cook. **Leave it alone**; it is not part of the enclosure.

---

## 5. Lighting

### 5.1 Counts and types

| Type | Count | Actor names |
|---|---|---|
| `PointLight` | **11** | `PointLight_0` … `PointLight_10` |
| `SpotLight` | **6** | `SpotLight_0` … `SpotLight_5` |
| `DirectionalLight` | **2** | `DirectionalLight_0`, `DirectionalLight_1` |
| `SkyLight` | 1 | `SkyLight_0` |
| **total light actors** | **20** | |

### 5.2 Intensities — `UNVERIFIED`

**I cannot read light intensity from the package.** It is a float inside export data, and
I could not frame the export table (§0.2). Reporting a number here would be fabrication.

What I can say is that the project's authored values live in scripts, not in the map:
`fm_light_2026_09_30.py:410-412` sets `6000.0` for ceiling fluorescents, `2200.0` for caged
bulbs, `2000.0` for high windows — but that script labels its lights
`GN_ceilingfluorescent_%02d`, and **no `GN_*` light label exists in the factory map**, so
that script is the **park's** lighting pass, not the factory's. The factory's light
authoring script is not identified. **`UNVERIFIED`.**

### 5.3 Light-bearing geometry — 26 lamps vs 17 local lights

Lamp / light-bearing actor labels found:

| Label family | Count |
|---|---|
| `Lamp_0` … `Lamp_3` | 4 |
| `Sconce_1` … `Sconce_4` | 4 |
| `WorkLamp_0` … `WorkLamp_2` | 3 |
| `RedLight_0` … `RedLight_3` | 4 |
| `AAA_hanging_industrial_lamp_00` … `_03` | 4 |
| `AAA_mounted_fluorescent_lights_00` … `_03` | 4 |
| `AAA_industrial_pipe_lamp_00/_01` | 2 |
| `AAA_security_light_00` | 1 |
| **total** | **26** |

Unplaced lamp assets also exist: `SM_industrial_caged_sconce`, `SM_industrial_wall_lamp`,
`SM_FacAAA_hanging_industrial_lamp`, `SM_FacAAA_industrial_pipe_lamp`,
`SM_FacAAA_mounted_fluorescent_lights`, `SM_FacAAA_security_light`.

**The park's error was 7 lamps standing inside masonry — more lamps than lights in the
wrong places. The factory's ratio runs the other way: 26 lamp meshes against 17 local
lights (11 point + 6 spot), i.e. ~1.53 lamps per light.** So the likely failure mode here
is **unlit lamp geometry** — lamps the player sees that emit nothing — rather than lights
buried in walls.

⚠ **I cannot pair a light to a lamp.** Pairing requires positions, which are export data.
`line_trace_single` returns null 0/5 in the park and is banned by the brief; the soft-path
chunk carries no coordinates. **Any specific "this light has no lamp" claim is
`UNVERIFIED`** — the 26:17 ratio is a count, not a pairing.

⚠ **The 2 directional lights are the one thing I would actually look at.** The park has
one. Directionals are outdoor lighting; inside a walled factory with a 9 m ceiling and 13
ceiling panels, a second directional is either a duplicate or a deliberate
interior-fill-through-the-roof hack.

---

## 6. The navmesh

### 6.1 Agent values — correct, but **every line number in AGENTS.md §2.4 is stale**

The brief cites `DefaultEngine.ini:816` for the header and `:862` for the agent values.
**Measured today, both are wrong.** File is **898 lines** (`[System.IO.File]::ReadAllLines`;
AGENTS.md says 864, so the file has grown).

| AGENTS.md §2.4 says | Line actually holds | Correct line |
|---|---|---|
| `NavigationSystemV1` header at **:816** | `:816` = `; polygon at all, so the antagonist stood inert for the whole night with` (a comment) | **:850** |
| `+SupportedAgents=(… AgentRadius=44 …)` at **:862** | `:862` = `; Build() early-returns at NavigationSystem.cpp:4460 while it is held, logging` (a comment) | **:896** |
| `!SupportedAgents=ClearArray` at **:861** | a comment about `AsyncLoadLock` | **:895** |
| `bForceRebuildOnLoad=True` at **:814** | a comment | **:848** |
| `[/Script/NavigationSystem.RecastNavMesh]` at **:766** | **blank line** | **:800** |
| agent values at `:767-768` are "the WRONG lines" | `:767-768` are **comments** about the agent values | the values are at **:801-802** |

**The values themselves are right, in the right section:**

- `Config\DefaultEngine.ini:850` — `[/Script/NavigationSystem.NavigationSystemV1]`
- `Config\DefaultEngine.ini:895` — `!SupportedAgents=ClearArray`
- `Config\DefaultEngine.ini:896` — `+SupportedAgents=(Name="Default",… NavDataClass="/Script/NavigationSystem.RecastNavMesh",AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,…)`
- `Config\DefaultEngine.ini:848` — `bForceRebuildOnLoad=True`

These are **project-wide**, so they apply to the factory exactly as to the park. The
44 / 192 pair matches `BP_Threat`'s capsule (`GNThreat.cpp:582`
`InitCapsuleSize(44.0f, 96.0f)` → 44 r / 192 h).

⚠ **§2.4's "do not redo the authoring" instruction still holds — the values are correct
and already baked.** Only the pointers are stale, and a future session that trusts them
will read a comment and conclude the section is missing.

### 6.2 The volume exists. Whether it covers the level: **measured `NO` on 2026-09-29, `UNVERIFIED` since**

**The factory has both objects:**
`NavMeshBoundsVolume_0` (label `NavMeshBounds_Factory`) and `RecastNavMesh`
(`RecastNavMesh-Default`). Both counted in §1.1.

`fix_navmesh.py:916-925` carries the 2026-09-29 audit as **data**, explicitly labelled
*"the EXPECTED result, not the input: the script measures the level again and checks
itself against this"*:

```
"L_FactoryNight": {
    "volume_now": ((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0)),
    "geom": ((-6143.70, -6916.00, -200.00), (6916.00, 6030.00, 2700.00)),
    "target": ((0.0, 0.0, 900.0), (7200.0, 7200.0, 2000.0)),
    "deficits": {"x+": 716.00, "x-": 0.0, "y+": 0.0, "y-": 716.00, "z+": 1600.00, "z-": 0.0},
    "change": True,
    "note": "audit 3: NO, clipped.  716 cm at +X, 716 cm at -Y, 1600 cm at +Z.",
}
```

Read: the volume spans **X/Y ±6200 cm, Z −900..1100** while the geometry reaches
**X +6916, Y −6916, Z +2700**. It is short **716 cm at +X, 716 cm at −Y and 1600 cm at
+Z**. `fix_navmesh.py:1061-1066` computes **62.7 %** volume coverage for the factory on
those numbers (and rejects the plan's "18.1 %" as having no derivable definition).

**Whether it was since fixed is `UNVERIFIED`.** Two reasons, both concrete:

1. The baseline is dated **2026-09-29**. The map has changed since — `gameplay_factory.py:320`
   measured **376 886 B** on 2026-09-30; the file is **445 803 B** now.
2. `fix_navmesh.py:352` records the factory probe as
   `L_FactoryNight EMPTY -> EMPTY 0/93 rung0, none within 20000 cm`, i.e. that lane's own
   ray-ladder found nothing, which is the same `query_extent`/`line_trace` family of
   broken instrument the brief bans.

Also relevant: the factory has **two** `PlayerStart`s. Whether the GameMode accepts
`PS_Ignat_Factory` — the park's equivalent took two sessions to settle — is **`UNVERIFIED`**.

### 6.3 What I deliberately did not do

Per the brief, and recorded so nobody mistakes silence for a clean bill of health:

- **`line_trace_single`** — not called. Returns null 0/5 in the park; `impact_normal.z`
  and floor height stay unverifiable through it.
- **`find_path_to_location_synchronously`** — not called. Links 0/840 in the park, so any
  island count derived from it is an artefact (this is what produced the phantom
  `ISLANDS=418` for Home).
- **`project_point_to_navigation`** — not called. `query_extent` defaults to `(0,0,0)` and
  a zero extent matches nothing, which is what produced the phantom
  `histogram={"no-floor":1681}`.

⛔ **So: on-mesh %, island count, and whether the navmesh bakes at all in the factory are
all `UNVERIFIED`.** Statically I can only say the two nav objects **exist** and that the
last recorded measurement had the volume **clipped on three of six faces**.

---

## 7. What the factory actually needs — ranked

Ordered by (GDD impact × confidence) ÷ effort. The top four need no new art and no
engine time.

| # | Item | Why | Cost |
|---|---|---|---|
| **1** | **Build the drying shop's second floor.** The win location — *"Дожить до рассвета 6:00 на втором этаже сушильного цеха"* — has **no geometry at all**. Ladders exist with nothing above them. | The phase has no climax | New art + placement |
| **2** | **Author a wet/puddle floor material and apply it.** Three materials for a 120 m factory, none of them wet. The GDD's defining mechanic — *"всё отражается в лужах"* — has no surface. | The phase's whole reason to exist | **Material only.** `author_factory_materials.py` already owns the richer `M_Factory_*` set; it is simply not referenced |
| **3** | **Fix `AGENTS.md` §2.4's nav line numbers** (816→850, 862→896, 861→895, 814→848, 766→800) and its "864 lines". | The next session will read a comment and think the section is gone | **Text only, minutes** |
| **4** | **Add the shoemaker's bench and leather stock.** A shoemaker worked here for fifty years; the level has a can of leather cleaner and nothing else. Also the `под столами` hiding spots are **stools**. | Character identity | Small art + placement |
| **5** | **Measure the factory navmesh and fix the volume.** Last measurement: clipped 716/716/1600 cm, 62.7 % coverage, on a map that has since changed by 69 KB. | Grandpa may not path at all | Needs an editor lane |
| **6** | **Investigate the 2 directional lights.** The park has 1; a 9 m-ceilinged interior has 13 ceiling panels. | Possible duplicate/interior hack | Needs an editor lane |
| **7** | **Pair the 17 lights to the 26 lamps and light the orphans.** ~9 lamps probably emit nothing. | Readability | Needs an editor lane |
| **8** | **Add lockers/cabinets** (`в шкафах` hiding). Zero cabinet meshes in 646 files. | GDD hiding spot absent | Small art |
| **9** | **Decide the finale location.** `audio_coverage_gap_2026-09-28.md:452` already flagged this as needing LO: *"Unspecified — I did not guess. The owner's call."* Item 1 is that decision. | Blocks #1 | **LO's call** |
| 10 | Accept 4 walls / 2 workshop zones as sufficient for *цеха*. | GDD reads plural | LO's call |

---

## 8. The single highest-impact missing item

> **The second floor of the drying shop does not exist.**

`L_FactoryNight` is a **227-actor, fully-enclosed, zero-greybox, 120 × 120 × 9 m
factory** with machinery, barrels, shelving, ducts, 13 ceiling panels, 17 local lights and
two reverb zones — and it is **better built than the project believed**. On almost every
axis it delivers.

It fails on the one thing the phase is *for*. The GDD's win condition is
**«Дожить до рассвета 6:00 на втором этаже сушильного цеха»** — survive to 6:00 on the
second floor of the drying shop. There is no second floor, no drying shop, and no token
containing `Dry`, `Drying`, `Second`, `Upper`, `Catwalk` or `Mezzan` anywhere in 445 803
bytes, in ASCII **or** UTF-16, on an instrument that was proved on known-positive controls
in the same sweep. Eight ladders and a fire escape stand ready to reach a floor that was
never built.

**Why this one and not the puddles:** both are missing, and the puddles are cheaper to
fix — a material, not a room. But the puddles change *how the factory feels*, while the
missing second floor means **the phase cannot be completed as written**. Phase 2 has no
win condition, and Phase 3 opens *"Рассвет сквозь окна цеха"* — dawn through the shop's
windows — in a shop that does not exist. Fixing it also forces item 9, the finale-location
decision that has been open since 2026-09-28 and is explicitly **LO's call, not an
agent's**.

---

## 9. Corrections to existing project documents

Findings from this lane that contradict a currently-cited claim. None is a defect in the
product; all are stale or wrong pointers.

1. **`AGENTS.md` §2.4 — every nav line number is stale.** File is 898 lines, not 864.
   `:816` → header is at **:850**; `:862` → agent values at **:896**; `:861` → ClearArray at
   **:895**; `:814` → `bForceRebuildOnLoad` at **:848**; `:766` → RecastNavMesh header at
   **:800**. Re-read in this session; see §6.1 for the exact quoted text at each cited
   line. **The values (44/192) are correct and baked — only the pointers moved.**
   §2.4's `[/Script/NavigationSystem.RecastNavMesh]` warning ("those are the WRONG lines")
   also no longer describes `:767-768`, which are now comments — the values sit at
   `:801-802` and happen to be correct (44/192), which is harmless but should be stated,
   because `RecastNavMesh.cpp:4246` still says instance-level writes are unsupported and
   `NavigationSystemV1:896` is the authoritative source.
2. **`gen_factory.py:6`** says the park "relies on a **x120** actor scale"; measurement
   and `gn_levelgen_contract.py:98` say **100**. Cosmetic; flagged.
3. **The factory has never been audited, and the premise "it may be a bare shell" is
   refuted.** 227 actors, 196 authored meshes, 0 basic shapes, full enclosure.

---

## 10. Method, reproducibility, and what is not proven

**Written, read-only, nothing modified.** One file created: this one. No build, no test
run, no editor, no `.uasset`/`.umap` touched.

Counting rules honoured: `rg` not used (not installed); line counts via
`[System.IO.File]::ReadAllLines` (never `Measure-Object -Line`, which skips blank lines —
it would have reported 898 as fewer); `.umap`/`.uasset` read as bytes throughout.

**Proved on known-positive controls before use:**

| Claim | Control | Result |
|---|---|---|
| 227 actors | park byte scan vs `park_census.json` | 314 = 314, every class exact ✅ |
| 0 basic shapes | `Game` 646/646, `StaticMesh` 384/646, `Factory` 411/646 | instrument PROVEN ✅ |
| lamp counts | `AAA_Lamp` × 11 vs `"lamp_count": 11` | ✅ |
| mesh vocabulary | 46 park `SM_*` incl. all 4 `METER_SCALE_100_MESHES` | ✅ |
| valid keyword zeros | same sweep returned `leather` = 4 genuine | ✅ |
| **rejected:** float-bit-pattern scale probe | `1.0` and `100.0` both frequent in **all 4** maps → non-discriminating | ❌ **discarded, not used** |

**Marked `UNVERIFIED` rather than guessed:**

- light intensities and colours (float in export data; export table unframed)
- light↔lamp pairing and wall placement (positions are export data)
- factory on-mesh %, island count, and whether it bakes (all three instruments banned by
  the brief)
- whether the nav volume was fixed after 2026-09-29 (map changed by 69 KB since)
- whether the GameMode accepts `PS_Ignat_Factory`
- geometry AABB and walkable area (5-day-stale baseline)

**Two instruments I tried and rejected, recorded so they are not retried:** the hardcoded
package-header walk (read the custom-version count as 264 341) and longest-run scoring on
name-table length rather than non-empty names (returned 420 empty strings).
