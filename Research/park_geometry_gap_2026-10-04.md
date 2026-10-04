# Park geometry gap — 2026-10-04

**Lane:** read-only analysis. No build, no editor, no test run, no `.uasset`/`.umap` touched.
**Instrument note:** every actor count below comes from a **`.umap` name-table scan**
(`[regex]::Matches(ascii, 'PersistentLevel\.([A-Za-z0-9_]+)')`) or from a **census file on disk**.
`find_actors` is used nowhere. Line counts are `[System.IO.File]::ReadAllLines` throughout;
`Measure-Object -Line` and `.Matches.Count` are used nowhere.

---

## 0. The instrument, and why it is trustworthy

The carried census (`_staging\park_census.json`) has a **known failure**: every
`loc` and `scale` field came back `[]`, and `park_census_2026-10-01.md:92-93` says so —
*"Positions were not obtained, so this census proves **existence and count**, never
**placement**."*

So I built a second instrument: a byte/name-table scan of the `.umap` package. It reads
the actor export list straight out of the file. Validation:

| Source | Actor total | `StaticMeshActor` | Non-mesh |
|---|---|---|---|
| `park_census.json` `"actor_count"` (editor census, 2026-10-01) | **314** | 289 | 25 |
| `L_ParkNight.umap` `PersistentLevel.*` refs (this lane) | **314** | **289** | **25** |

**The two instruments agree exactly, and the per-class breakdown agrees too**
(`AudioVolume`×3, `BP_Threat_C`×1, `DirectionalLight`×1, `ExponentialHeightFog`×1,
`NavMeshBoundsVolume`×1, `PlayerStart`×2, `PointLight`×11, `PostProcessVolume`×1,
`RecastNavMesh`×1, `SkyAtmosphere`×1, `SkyLight`×1, `TargetPoint`×1 = 25).

⛔ **Its one limit, stated rather than buried:** a UE name table keeps **every name ever
referenced**, so a name in the table is *not* proof that an actor is live. The project's
own Sequencer work documents this exact trap (`AGENTS.md` §4, cutscene row: *"A byte scan
finds the strings `MovieSceneCameraCutTrack` … a package's NAME TABLE keeps every name ever
referenced"*). **Where this report claims a live actor, it is backed by the census count or
by `dedup_L_ParkNight.json` positions, not by the name table alone.** Where it claims only
"referenced", it says so.

---

## 1. Every mesh `gen_props.py` authors, and what the GDD still requires

### 1.1 The script authors **3** meshes, not 4

`gen_props.py` is 341 lines. Its job list is `_staging\geo\gen_props.py:334-335`:

```python
jobs = [("SM_Gazebo", gazebo), ("SM_Carousel", carousel),
        ("SM_ParkWall", park_wall)]
```

**`SM_Ground_Park_Geo` is NOT authored by `gen_props.py`.** Its own header disagrees with
`gen_props.py`'s style and states its own contract
(`_staging\geo\SM_Ground_Park_Geo.obj:1-6`):

```
# Park ground 120m, 64x64 quads, Z-up, analytic normals.
# BUGFIX: normals must undergo the SAME Y/Z swap as positions.
...
# Previously the 1.0 landed on the radial axis: sideways normals, angle-dependent
# checkerboard that no material or texture change could remove.
```

⛔ **Which script wrote it is `UNVERIFIED`.** It is dated `26.09 21:39`; `gen_props.py` is
`27.09 09:30`. Its two siblings on disk (`SM_Ground60.obj`, `SM_ParkGround.obj`) carry the
**same** `o SM_Ground_Park_Geo` object name and identical counts (4225 v / 8192 f) — three
copies of one mesh under three filenames.

### 1.2 Measured counts and dimensions (from the `.obj` bytes, not the brief)

All four Family-A meshes are authored in **metres**; `gen_props.py:32-34` states the
contract: *"These meshes are authored in METRES (actor scale carries them to cm) … the
factor is 1.0, unlike gen_factory.py which authors in cm."*

| Mesh | Author | verts | tris (faces) | X | Y (radial) | Z (up) | imported? |
|---|---|---|---|---|---|---|---|
| `SM_Gazebo` | `gen_props.py:173` `gazebo()` | 6183 | **2061** | 7.90 m | 7.90 m | **5.06 m** | yes |
| `SM_Carousel` | `:223` `carousel()` | 18024 | **6008** | 7.74 m | 7.74 m | **5.40 m** | yes |
| `SM_ParkWall` | `:303` `park_wall(seg_len=8.0)` | 1404 | **468** | **8.12 m** | **0.80 m** | **2.20 m** | yes |
| `SM_Ground_Park_Geo` | *unknown* | 4225 | **8192** | **120.00 m** | **120.00 m** | **0.222 m** | yes |

⛔ **Two carried figures are stale.** The brief says `SM_Gazebo` is 982 tris and
`SM_Ground_Park_Geo` is 8190. The files on disk hold **2061** and **8192**. Cite the file.

The 8.12 m wall length is not a typo: `gen_props.py:318-320` builds end piers at
`x = ±(h - 0.30)` with **pier caps** at `±0.36`, i.e. `4.0 + 0.06` overhang each end. The
0.80 m depth is likewise the pier caps (`±0.40`), not the 0.50 m masonry base (`th = 0.25`,
`:311`).

### 1.3 ⛔ A SECOND park prop family exists, in **CENTIMETRES** — a live scale trap

`gen_props.py` is not the only park authoring script. `_staging\geo\gen_park_props.py`
(1022 lines) authors **10** more park meshes, and `_staging\geo\gen_gap_props.py`
(2040 lines) authors **9** gap props. `gen_park_props.py:995-1006`:

```python
JOBS = [
    ("SM_ParkLampPost", park_lamp_post),   ("SM_ParkGlobeLamp", park_globe_lamp),
    ("SM_ParkFencePost", park_fence_post), ("SM_ParkFenceRun", park_fence_run),
    ("SM_ParkBench", park_bench),         ("SM_ParkBin", park_bin),
    ("SM_ParkBusStop", park_bus_stop),     ("SM_ParkMonumentBase", park_monument_base),
    ("SM_ParkGate", park_gate),            ("SM_ParkKiosk", park_kiosk),
]
```

**These are centimetres at scale 1, not metres at scale 100.** `gen_park_props.py:34`
says `EPS = 0.020  # cm`, and the measured bounds prove it
(`_staging\geo\out\*.obj`, cross-checked against `_staging\foliage\measurements.json`
which tags each entry with its `"family"`):

| Mesh | verts | tris | X | Y | Z | authoring unit |
|---|---|---|---|---|---|---|
| `SM_ParkLampPost` | 8856 | 2952 | 138.4 | 72.6 | **432.1 cm** | **cm** |
| `SM_ParkGlobeLamp` | 8916 | 2972 | 60.1 | 60.1 | **396.1 cm** | **cm** |
| `SM_ParkFencePost` | 888 | 296 | 26.1 | 26.1 | **160.1 cm** | **cm** |
| `SM_ParkFenceRun` | 5472 | 1824 | 426.1 | 26.2 | **160.2 cm** | **cm** |
| `SM_ParkBench` | 2880 | 960 | 179.4 | 59.7 | **92.7 cm** | **cm** |
| `SM_ParkBin` | 4974 | 1658 | 73.1 | 71.3 | **202.1 cm** | **cm** |
| `SM_ParkBusStop` | 5586 | 1862 | 432.3 | 218.3 | **274.2 cm** | **cm** |
| `SM_ParkMonumentBase` | 324 | 108 | 120.1 | 120.2 | **120.1 cm** | **cm** |
| `SM_ParkGate` | 7308 | 2436 | 584.1 | 84.1 | **425.1 cm** | **cm** |
| `SM_ParkKiosk` | 2340 | 780 | 312.2 | 355.1 | **308.1 cm** | **cm** |

⛔ **`AGENTS.md` §2.2 does not mention this family.** Its scale rule lists exactly four
park meshes at scale 100 and says *"Everything else is centimetres at scale 1"* — which is
correct, but the **19 authored-and-never-imported park meshes** are the largest block of
un-imported `.obj` in the project and none of them are named in the scale rule. That is a
trap waiting for the next lane: a 4.32 m lamp post is 432 units at scale 1 and **43.2 m at
scale 100**.

### 1.4 What the GDD still requires — and the toilet

`GDD.md:77`, read in full:

> **Фаза 1 — «Чёрный пруд» (парк, ночь, дождь).** Игнат должен пересечь ночной парк от
> остановки до дома бабушки. Дед уже вышел на свой обруг. **Укрытия: кусты, беседка,
> туалет, карусель.** …

Four shelters: **bushes, gazebo, TOILET, carousel.**

| GDD shelter | Status | Evidence |
|---|---|---|
| кусты (bushes) | ✅ **PRESENT** | `AAA_Shrub_01`…`_34` + `AAA_Cover_01`…`_36` labels in the `.umap`; 34 `SM_ParkShrub` actors in the census |
| беседка (gazebo) | ✅ **PRESENT** | `SM_Gazebo.uasset` 36 359 B imported; `SM_Gazebo` + `PZ_Gazebo` referenced in the `.umap` |
| карусель (carousel) | ✅ **PRESENT** | `SM_Carousel.uasset` 77 409 B imported; `SM_Carousel` + `PZ_Carousel` referenced |
| **туалет (toilet)** | ❌ **ABSENT — this is the real gap** | see below |

⛔ **There is no toilet, and there is no asset that could become one with a rename.**
A scan of all 306 `.uasset` basenames under `Content\` for
`toilet|latrine|kiosk|kabin|budka|wc|outhouse|sanit` returns **zero** hits.
No `.uasset`, no `.umap` reference, no script.

The nearest authored relative is `SM_ParkKiosk` — `gen_park_props.py:753-766`:

```python
def park_kiosk():
    m = Mesh()
    W, D = 130.0, 110.0          # half extents
    WALL, RIDGE = 230.0, 300.0
    T = 9.0
    HZ0, HZ1 = 104.0, 192.0      # serving hatch opening
```

2.60 × 2.20 m footprint, 2.30 m eave, 3.00 m ridge, with a **serving hatch** cut as a real
hole. That is a Soviet **будка/касса** (ticket kiosk), not a latrine — a toilet needs a
door leaf, a vaulted pit and a vent, none of which exist. `SM_ParkKiosk.obj` is on disk and
**never imported**.

---

## 2. The lamp problem — the claim is STALE, and the real defect is different

### 2.1 What the carried claim got wrong

`AGENTS.md`'s park row and `Research\art_pass_park_2026-09-26.md:119` both say *"4 point
lights have no lamp-post geometry"* and name **`ParkWallLamp`**.

⛔ **`ParkWallLamp` is not an actor in any level.** A scan of all four `.umap` name tables
plus the whole `Content\` tree returns no such name. The string exists in exactly **four
`.md` files** and nowhere else:

```
Research\art_pass_park_2026-09-26.md:119
Research\art_pass_park_2026-09-30.md:48
Research\ground_checkerboard_root_cause.md:110
Research\retraction_ledger_2026-10-01.md:129
```

It was an **author's mental model**, never a placed actor. `retraction_ledger_2026-10-01.md:152-160`
already retracted the sibling claim: *"The underlying item stays OPEN."* It is now closed.

### 2.2 All 11 lights DO have geometry, and I have the positions

The census (`park_census.json`) gives `lamp_count: 11`, all 11 with `"mesh": "SM_Park_Lamp"`,
against `by_class.PointLight: 11`. That closed *existence*. **This lane closes *placement*** —
`_staging\phaseB_2026-10-01\dedup_L_ParkNight.json` records every lamp actor's world
position (`:126-225`), and the label split in the `.umap` name table splits them cleanly:

| Label | Actor | Position (cm) | `art_pass_park_v2.py` constant | Classification |
|---|---|---|---|---|
| `Lamp_0` / `AAA_Lamp_01` | `StaticMeshActor_107` | **(990, 990, 0)** | `PLAZA_CORNER_LIGHT = 989.95` (`:248`) | free-standing, open plaza |
| `Lamp_1` / `AAA_Lamp_02` | `StaticMeshActor_108` | **(−990, 990, 0)** | same | free-standing, open plaza |
| `Lamp_2` / `AAA_Lamp_03` | `StaticMeshActor_109` | **(−990, −990, 0)** | same | free-standing, open plaza |
| `Lamp_3` / `AAA_Lamp_04` | `StaticMeshActor_110` | **(990, −990, 0)** | same | free-standing, open plaza |
| `ParkLamp_N2` / `AAA_Lamp_05` | `StaticMeshActor_111` | **(−1200, 1500, 0)** | `WALL_NORTH_Y = 1500.0` (`:231`) | ⚠ **on the north wall line** |
| `ParkLamp_N0` / `AAA_Lamp_06` | `StaticMeshActor_112` | **(0, 1500, 0)** | same | ⚠ **on the north wall line** |
| `ParkLamp_N1` / `AAA_Lamp_07` | `StaticMeshActor_113` | **(1200, 1500, 0)** | same | ⚠ **on the north wall line** |
| `ParkLamp_S0` / `AAA_Lamp_08` | `StaticMeshActor_114` | **(−1200, −1150, 0)** | `WALL_SOUTH_Y = -1150.0` (`:233`) | ⚠ **on the south wall line** |
| `ParkLamp_S1` / `AAA_Lamp_09` | `StaticMeshActor_115` | **(1200, −1150, 0)** | same | ⚠ **on the south wall line** |
| `ParkLamp_W0` / `AAA_Lamp_10` | `StaticMeshActor_116` | **(−1800, 400, 0)** | `WALL_WEST_X = -1800.0` (`:235`) | ⚠ **on the west wall line** |
| `ParkLamp_E0` / `AAA_Lamp_11` | `StaticMeshActor_117` | **(1800, 400, 0)** | `WALL_EAST_X = 1800.0` (`:236`) | ⚠ **on the east wall line** |

**4 `Lamp_*` + 7 `ParkLamp_*` = 11, exactly matching the 11 `PointLight`s.** The pairing
the census could not prove is now closed by position.

### 2.3 The actual defect: 7 lamps are **inside the wall's own footprint**

`art_pass_park_v2.py:238-239`:

```python
WALL_LOCAL_THICKNESS_CM = 0.8              # probe bounds size_cm[1] for SM_ParkWall
WALL_HALF_CM = WALL_LOCAL_THICKNESS_CM * FAMILY_A_ACTOR_SCALE / 2.0   # = 40 cm
```

The wall body therefore spans **y ∈ [1460, 1540]** on the north run. `AAA_Lamp_05/06/07` sit
at **y = 1500 — dead centre of the masonry**, at `z = 0`, i.e. **buried in the wall's
footprint**. The same holds for the south (`y = −1150` ∈ [−1190, −1110]) and the two side
runs (`x = ±1800` ∈ [±1760, ±1840]).

They are **not floating on no wall. They are standing inside one.** That is a strictly
different defect and a strictly easier fix — it is a *placement* error, not an *authoring*
gap, and `art_pass_park_v2.py:679-681` already names the reason it survived:

> *"the 11 lamp housings, which are tied to a real `PointLight`'s own coordinates and
> therefore cannot be moved — a lamp post that is 40 cm off its light is a worse defect
> than a lamp post that brushes a shrub."*

**The lights themselves are on the wall line, so the lamps were pinned to them.** The fix
must move the *lights*, not the lamps — or accept the lamps as wall-line markers.

### 2.4 Does `SM_ParkWall` have a surface a wall lamp could mount to? **Yes, and it is too low.**

From `gen_props.py:303-329`, in metres (Family A):

| Element | Line | Extent | Height |
|---|---|---|---|
| masonry base | `:314` | 8.00 long × **0.50 thick** (`th = 0.25`) | 0 → **1.15** |
| coping cap (overhangs ±0.06) | `:316` | 8.00 × 0.62 | 1.15 → 1.25 |
| end piers | `:319` | 0.60 wide × 0.68 thick | 0 → **1.57** |
| pier caps | `:320` | 0.72 wide × 0.80 thick | 1.57 → 1.69 |
| iron railing top rail | `:323` | 6.80 long × 0.10 | **2.13 → 2.20** |

⛔ **The tallest masonry is 1.15 m; the whole assembly tops out at 2.20 m.** A wall-bracket
lamp needs a solid face **above** the railing line. There is none. Mounting on the masonry
face means a fixture at **1.0–1.15 m — human eye height, lit from below**, which is both
wrong-looking and wrong-playing in a game where the lamp must read as the only light source.

**Trivially fixable (no new geometry):** all 4 plaza corners. They are in the open, they
need nothing but a taller post, and **`SM_ParkLampPost` (432 cm, `gen_park_props.py:284`)
already exists as an authored `.obj` that was never imported.**

**Needs a placement decision first:** the 7 wall-line lamps. Two options, no new geometry
in either: (a) re-author them as free-standing standards offset ~90 cm inside the inner
face — `y = 1500 − 40 − 90 = 1370` north — and move the matching `PointLight` with them;
or (b) author a **bollard** (a short fat pier with a luminaire on top, ~2.6–3.0 m) that
replaces the railing between piers. (b) is the only option that keeps the lamps on the wall
line, and it is the only item on this list that wants a *new* mesh.

---

## 3. The 10 m ground grid — **H1 is refuted by measurement. H2 survives.**

### 3.1 The 10 m period is real, and it is in the UV

`SM_Ground_Park_Geo.obj` — all 4225 `vt` lines measured:

```
first vt line : 'vt -5.50000 -5.50000'
U min = -5.5    U max = 6.5    U span = 12
metres per UV tile = 120 / 12 = 10        ← EXACTLY 10.000 m
distinct consecutive-U deltas: -12 x64 (row wraps), 0.1875 x4160
```

The mesh is 64×64 quads over 120 m = **1.875 m per quad** (the `0.1875` UV step confirms
it). So:

- the **mesh** grid is **1.875 m** — not what is on screen;
- the **texture** repeat is **10.000 m** — which *is* what is on screen.

⛔ **The visible grid is the texture repeat period, and nothing else.** That immediately
narrows the cause to the texture, not the geometry.

### 3.2 H1 (non-seamless texture) — **REFUTED, numerically**

I read the pixel data directly. Method: `System.Drawing` `LockBits` on a `Format24bppRgb`
copy; compare the **last column against the first** (the U wrap seam) and the **last row
against the first** (the V wrap seam), against a **control**: two adjacent interior columns
one texel apart at the image's mid-line. Sampling every 4th row/column, mean absolute
channel difference:

| Texture | size | WRAP-U mean / max | WRAP-V mean / max | **INTERIOR 1-px control** mean / max |
|---|---|---|---|---|
| `Asphalt002_1K-JPG_Color.png` (POT) | 1024×1024 | 13.96 / 69 | 17.35 / 79 | **19.42 / 83** |
| `Asphalt002_1K-JPG_NormalDX.png` (POT) | 1024×1024 | 18.81 / 111 | 22.44 / 145 | **21.63 / 132** |
| `Asphalt002_1K-JPG_Color.jpg` (raw) | 1024×662 | 13.16 / 57 | 18.17 / 81 | **18.06 / 84** |
| `Concrete002_1K-JPG_Color.png` (POT) | 1024×1024 | 4.92 / 39 | 6.33 / 36 | **5.33 / 23** |
| `MetalPlates006_1K-JPG_Color.jpg` | 1024×1024 | 5.19 / 71 | 2.82 / 69 | **14.90 / 62** |

**The wrap seam is at or BELOW the interior-neighbour baseline in every case.** A non-seamless
texture puts the wrap *above* the interior by a wide margin — that is what the control is
there to detect. It does not. `Asphalt002`'s U wrap (13.96) is **28 % quieter** than the
texture's own ordinary neighbour-to-neighbour variation (19.42). The normal map's V wrap
(22.44 vs 21.63) is +3.8 %, inside noise, and its max (145 vs 132) is not an outlier.

⛔ **These are ambientCG tileable materials and they tile.** H1 is dead.

### 3.3 Resolution: **adequate.** Not the cause.

`Asphalt002_1K-JPG_Color.jpg` measures **1024 × 662** (`System.Drawing.Image`); the
`_pot` derivative on disk measures **1024 × 1024**. At 10 m per tile:

- **1024 px / 10 m = 102.4 px/m = 0.98 cm per texel.**
- At the brief's 36 m viewing scale on 1080p/90° FOV, one screen pixel covers
  **≈ 1.9 cm** at that distance.
- ⇒ **≈ 2 texels per screen pixel at 36 m.** Two is enough to read as *asphalt*; the
  texture is **not** the resolution limit.

⚠ **A separate, real defect found here.** `Asphalt002` is **not** power-of-two
(1024 × **662**). The `_pot` folder holds 1024×1024 PNG derivatives, so a POT fix was
already staged — but the POT file is a **pad or crop, not a resize**, and a pad introduces
its own seam. Given §3.2 measured the raw JPEG as seamless on **both** axes anyway, **the
non-POT aspect is not causing the grid either.** Left as a note, not a cause.

### 3.4 What survives, and the sharper H3 the evidence actually points to

H2 as posed — *"VSM/Lumen artifact"* — is **UNVERIFIED and under-specified**. Reading cannot
confirm or deny it, because a VSM/Lumen artifact is only visible in a render. But the
evidence names **three concrete candidates, all checkable in one render each**, and one of
them is neither H1 nor H2:

- ⛔ **H1 — non-seamless albedo/normal.** **REFUTED** (§3.2).
- **H2 — shadow/VSM/Lumen.** Live. `M_Asphalt002`'s name table contains `T_Asphalt002_Normal`,
  so the normal map drives a raking-specular response, and a 10 m-period normal map under a
  low-angle `Moonlight` produces a repeating specular cell structure with **no seam at all**.
  That is a *tiling-period* artifact and it looks exactly like H1 from a distance.
- 🆕 **H3 — the UV scale itself.** 10 m/tile on a 1024² texture is a **coarse** choice. A
  4 m/tile (UV span 30) would give 256 px/m, and a repeating-but-seamless pattern at 4 m
  reads as aggregate rather than as a grid. **This is a one-number material fix and it is
  the cheapest thing on the list.**

### 3.5 The decisive render test, and what each outcome must show

The designed test (swap the ground slot to `M_MetalPlates006`, same camera) is **still the
right one** and is still unrun. Both materials exist and are imported
(`Content\Art\AC_MetalPlates006\M_MetalPlates006.uasset`, `T_MetalPlates006_Color`,
`_Normal`, `_Rough`, `_Metalness`).

| Outcome | What it **proves** | What it **does not prove** |
|---|---|---|
| **Grid disappears** under `M_MetalPlates006` | H2. The 10 m period was a **normal-map specular** response; the geometry and the UV are innocent. Fix = drop normal intensity on the ground, or raise the UV tile frequency. | Says nothing about H1 — which is already refuted — and nothing about whether `Asphalt002` looks *good*, only that it tiles visibly. |
| **Grid persists** | **H3.** The 10 m UV period itself is the artifact. Fix = re-UV or a `TextureCoordinate × 3.0` node in `M_Asphalt002`. | Does not separate H2 from H3 — both can be present. **Then run the pair:** `r.Shadow.Virtual.Enable 0`, and separately `r.Lumen.DynamicLighting.Enable 0`. If the grid survives all three, it is H3 alone. |

⚠ **One capture discipline the project already knows:** `AGENTS.md` §3 trap 4 —
*"Auto-exposure makes single-frame screenshots unmeasurable."* `CaptureViewport` renders one
frame before the eye adapts. **Run the grid test with exposure pinned**
(`PPV_NightGrade` already carries `bOverride_AutoExposure*` in its name table) or the two
renders will not be comparable.

---

## 4. The enclosure question — **all three levels HAVE shells, and the "missing" files exist**

### 4.1 The three "missing" `.obj` files: **ALL THREE EXIST NOW**

`build_round4_logpython.txt:906` reported `FAIL stage 5 had 3 failures` — `SM_Tower_Ground`,
`SM_Tower_ShaftShell`, `SM_Home_Ground`, *"no .uasset found in `/Game/Art/Tower` or
`/Game/Art/Home`"*. Measured today, in `_staging\geo\out\`:

| File | bytes on disk | `.uasset` imported | `.uasset` bytes | referenced by its level |
|---|---|---|---|---|
| `SM_Tower_Ground.obj` | 2 167 | ✅ `Content\Art\Tower\SM_Tower_Ground.uasset` | 78 779 | ✅ |
| `SM_Tower_ShaftShell.obj` | 3 212 | ✅ `Content\Art\Tower\SM_Tower_ShaftShell.uasset` | 80 788 | ✅ |
| `SM_Home_Ground.obj` | 2 163 | ✅ `Content\Art\Home\SM_Home_Ground.uasset` | 77 884 | ✅ |

**The material-repoint failure is stale.** All three were authored, imported and placed
after that run. (A `SM_Tower_ShaftShell_V2.uasset`, 18 710 B, also exists and is
referenced alongside the original — a superseded pair to be reconciled, not a gap.)

### 4.2 Level-by-level, from the name tables

| Level | actors | `StaticMeshActor` | shell geometry referenced |
|---|---|---|---|
| `L_ParkNight` | 314 | 289 | `SM_Ground_Park_Geo`, **`SM_ParkWall` ×17**, `ParkGate` |
| `L_TowerNight` | 108 | 77 | `SM_Tower_Ground`, **`SM_Tower_ShaftShell`**, `SM_Tower_ShaftShell_V2`, `SM_TowerShaft`, `SM_TowerDecks`, `SM_TowerRoofDeck`, `SM_TowerPumpHall`, `SM_TowerBridge`, `SM_TowerPlinth`, `SM_TowerFinial`, `SM_TowerLadder`, `SM_TowerWindow`, `SM_TowerWindow_Glass` |
| `L_HomeDawn` | 50 | 19 | `SM_Home_Ground`, **`SM_Home_Walls`** (122 871 B — the largest Home asset), `SM_Home_Floor`, `SM_Home_Ceiling`, `SM_Home_Roof`, `SM_Home_Well`, `SM_Home_Courtyard` |

⛔ **"Tower and Home lack an enclosing shell" is REFUTED as written.** Tower references
**46 distinct meshes** including a ground, two shaft shells, decks, a roof deck, a pump
hall and a bridge. Home's 19 `StaticMeshActor`s are exactly its 19 meshes, including walls,
floor, ceiling and roof. L_HomeDawn also carries a `NavModifierVolume_0` and a
`PostProcessVolume_0`, which a shell-less box would not need.

**What is still genuinely open, and is a different question:** whether those shells are
*enclosing* — i.e. whether the player is inside a sealed volume with a ceiling, rather than
standing among four disconnected wall slabs. **A name table cannot answer that.** It answers
"does an actor reference this mesh", never "does this mesh wrap the player". **That is a
render and a `showdebug`-class measurement, and it is `UNVERIFIED` here.**

### 4.3 The park: walls, fence and monuments — also refuted

`L_ParkNight.umap` carries these actor labels, which do not appear anywhere in the carried
state:

- **17 × `SM_ParkWall`** — `ParkWall_E0`…`E3`, `N0`…`N4`, `S0`…`S3`, `W0`…`W3`.
  This matches `art_pass_park_v2.py:230-237` exactly: 5 north runs at
  `y=1500, x ∈ {−1440,−720,0,720,1440}`, 4 south at `y=−1150`, 4 west at `x=−1800`,
  4 east at `x=1800` — **17, no gaps.** Its inner face is `x ∈ [−1760, +1760]`,
  `y ∈ [−1110, +1460]` (`:257-260`), i.e. a **35.2 m × 25.7 m walled enclosure**.
- **`ParkGate`** → `SM_large_iron_gate` (`Content\Art\PH_Props`), with a dedicated
  `PlayerStart_PIEGate`.
- **`AAA_Chain_01`…`_06`** → `SM_Park_Chain` (Poly Haven modular chain-link), 6 runs at
  `y = −2350`, `x ∈ {±2000, ±1200, ±400}` — the outer service edge.
- **`Monument_Bust`**, **`Monument_Horse`** → `SM_marble_bust_01`, `SM_horse_statue_01`.
- **`ParkBarrel_A/B/C`**, **`ParkBarrier_A/B`** → `SM_Barrel_01`, `SM_concrete_road_barrier`.
- **`NavMeshBounds_Park`**, **`PZ_Carousel`**, **`PZ_Gazebo`**, **`PZ_Open_Ground`**,
  **`TP_GrandpaSpawn`**, **`PPV_NightGrade`**, `Moonlight`, `Skylight_Night`, `SkyAtmo`,
  `NightFog`.

⛔ **The park is not the weakest of the four levels on enclosure. It is the only one of the
three that is provably enclosed** — 17 wall runs forming a closed rectangle plus a gate.

⚠ **The park's true dimensions are 36 m × 26.5 m, not 36 × 32.**
`art_pass_park.py:693` states it: *"the walled park is x[-1800..+1800] y[-1150..+1500] =
36 m x 26.5 m"*. 1800 − (−1800) = 3600 cm = 36 m; 1500 − (−1150) = 2650 cm = **26.5 m**.
The brief's "32 m" is wrong. The ground mesh is a **120 m** apron, three times the
enclosure, which is why `art_pass_park_v2_result.txt:119` reads
`ground mesh X[-6000..6000] Y[-6000..6000] cm  (120 m)` — the player sees asphalt for
40 m beyond the wall on every side.

---

## 5. Ranked authoring plan

Ranked by **player-facing impact ÷ cost**. "Cost" counts engine opens: `C0` = no editor,
`C1` = one import + one placement pass, `C2` = one script + one import pass, `C3` = Blender.
All Family-A park targets are in **metres** at **actor scale 100**; all `gen_park_props.py`
targets are in **centimetres** at **scale 1**.

### The park's un-imported backlog — 10 meshes already authored, never imported

This is the cheapest block of work in the entire project. **Nothing needs authoring.** Ten
`.obj` files exist, were measured, and were rendered into `_staging\foliage\` previews by
`measure_props.py:213` / `render_foliage.py:47`. They are simply not in `Content\`.

| # | Mesh | `.obj` | tris | Target size | Where it goes | Cost |
|---|---|---|---|---|---|---|
| 1 | `SM_ParkLampPost` | 502 553 B | 2 952 | **432 × 138 × 73 cm** | the 4 plaza-corner lamps + 7 wall-line lamps (offset inside the face) | **C1** |
| 2 | `SM_ParkKiosk` | 136 026 B | 780 | **260 × 220 cm, 300 cm ridge** | the GDD **bus-stop-adjacent** corner; needs a door leaf to become the toilet (§5.2) | **C1** |
| 3 | `SM_ParkFenceRun` | 311 610 B | 1 824 | **426 × 26 × 160 cm** | reinforce the 6 chain-link runs behind the wall | **C1** |
| 4 | `SM_ParkBench` | 163 155 B | 960 | **179 × 60 × 93 cm** | the 11 bench slots the plan authored but the level took only 6 | **C1** |
| 5 | `SM_ParkBin` | 285 229 B | 1 658 | **73 × 71 × 202 cm** | plaza corners, 4 units | **C1** |
| 6 | `SM_ParkBusStop` | 324 778 B | 1 862 | **432 × 218 × 274 cm** | the `PlayerStart` at (2100, −2100) needs a shelter to walk away from | **C1** |
| 7 | `SM_ParkMonumentBase` | 18 499 B | 108 | **120 × 120 × 120 cm** | under `Monument_Bust` and `Monument_Horse`, which currently float on nothing | **C1** |
| 8 | `SM_ParkGate` | 417 779 B | 2 436 | **584 × 84 × 425 cm** | replace the thin `SM_large_iron_gate` at `ParkGate` | **C1** |
| 9 | `SM_ParkFencePost` | 48 132 B | 296 | **26 × 26 × 160 cm** | gate jambs | **C1** |
| 10 | `SM_ParkGlobeLamp` | 506 141 B | 2 972 | **60 × 60 × 396 cm** | alternative housing for the 4 plaza corners | **C1** |

⛔ **Do not import #7 without checking `Monument_Bust`/`Monument_Horse` first.** They are
`SM_marble_bust_01` / `SM_horse_statue_01` from Poly Haven, authored at **scale 1 in metres**
and auto-scaled like every other Family-B prop. Their plinth must be sized to *their* measured
height, not to 120 cm by assumption. **That measurement is `UNVERIFIED` in this lane.**

### 5.1 Ranked order

| Rank | Item | Mesh name | Target (authoring units) | Script | Cost | Impact |
|---|---|---|---|---|---|---|
| **1** | **Toilet** (GDD `:77`) | `SM_ParkToilet` **(new)** | **150 × 130 cm plan, 210 cm eave, 240 cm ridge** (cm, scale 1) | **new `gen_park_props.py:park_toilet()`** | **C2** | **The only GDD-mandated shelter that does not exist.** A player is told to hide in it. |
| **2** | Ground tile frequency | — (material/UV) | UV span 12 → **30** (4 m/tile) | edit `SM_Ground_Park_Geo.obj` UVs, or a `TextureCoordinate × 2.5` node in `M_Asphalt002` | **C1** | Removes the single most visible artifact in the park. One number. |
| **3** | Lamp standards ×11 | `SM_ParkLampPost` (exists) | 432 cm, scale 1 | import + place | **C1** | 4 lamps are 7 m posts in the open; 7 more are buried in masonry. |
| **4** | Plaza dressing | `SM_ParkBench` ×5, `SM_ParkBin` ×4 (exist) | 179×60×93 cm / 73×71×202 cm | import + place | **C1** | The plaza is the only place the player stands still. It is empty. |
| **5** | Monument plinths | `SM_ParkMonumentBase` (exists) | 120×120×120 cm | import + place | **C1** | 2 statues currently float. Highest impact per triangle in the set (108 tris). |
| **6** | PlayerStart shelter | `SM_ParkBusStop` (exists) | 432×218×274 cm | import + place | **C1** | `PlayerStart` (2100, −2100) is the first thing the player sees. |
| **7** | Gate + fence | `SM_ParkGate`, `SM_ParkFenceRun` ×6, `SM_ParkFencePost` ×2 (exist) | 584×84×425 / 426×26×160 / 26×26×160 cm | import + place | **C1** | The gate is the only opening in 17 wall runs. |
| **8** | Tower shell closure | `SM_Tower_ShaftShell` + `_V2` reconciliation | cm, scale 1 | decide which is live, delete the other | **C1** | Two shells for one shaft = one is wrong. Not a gap; a duplication. |
| **9** | Home ceiling/floor seal | `SM_Home_Ceiling`, `SM_Home_Floor` | cm, scale 1 | render + measure | **C3** | ⛔ **`UNVERIFIED` whether Home encloses at all** (§4.2). Highest *unknown*, not highest known cost. |
| **10** | Wall bollard luminaire | `SM_ParkBollardLamp` **(new)** | **~2.8 m, 3.0 m to luminaire** (cm, scale 1) | new `gen_park_props.py:park_bollard()` | **C2** | Only needed if the 7 wall lamps stay on the wall line (§2.4 option b). |

### 5.2 What must be authored in Blender rather than procedurally

Procedural authoring (`gen_props.py` / `gen_park_props.py` primitives: `tube`, `disc`,
`box`, `lathe`, `frustum`) covers everything on this list **except**:

- 🆕 **The toilet's vaulted pit and vent stack.** `gen_park_props.py`'s primitive set has no
  swept-arch or boolean-subtract-with-void. A lathe gives a *round* plan, not a rectangular
  one with a hole in it. **Either extend `Mesh` with a proper boolean, or model the shell in
  Blender and let the OBJ importer do the CSG-free shell.** Recommend: **Blender**, because
  a watertight pit that the navmesh can see through is exactly the class of thing that has
  bitten this project (`query_extent=(0,0,0)`, §3 trap 6).
- **Nothing else on ranks 1–10.** Every other item is boxes, lathes and tubes.

### 5.3 The single highest-impact missing mesh

## **`SM_ParkToilet`** — and nothing else is close.

**Why it beats the ground-UV fix, which is cheaper:**

1. **It is the only GDD-mandated element that does not exist.** `GDD.md:77` names four
   shelters; three are placed (`SM_ParkShrub` ×34, `SM_Gazebo`, `SM_Carousel`, all
   `.uasset`-imported and referenced). The toilet is a **hiding place the player is told
   to use and cannot**. Every other item on this list improves a level that is already
   playable; this one is a hole in the design.
2. **It is the only shelter with an interior**, and Phase 1 is a stealth level
   (`GDD.md:77`: *"Укрытия"* — hiding places). Bushes give line-of-sight cover; a lamp post
   gives you a silhouette to break. A 1.5 × 1.3 m booth with a door is the only place in
   the park where `GNThreat`'s hearing-based escalation has a wall to put between you and
   it — which is the mechanic `AGENTS.md` §4 says has *never once been observed running*
   (`ff6c9c1` observed the ladder; the *pipeline* is still unproven). The toilet is the
   cheapest available test bed for it.
3. **It is a 2.2 m-tall opaque box with a door**, so it also gives the park the vertical
   mass it currently lacks: every wall in `L_ParkNight` is **2.20 m** (`gen_props.py:322`,
   `rail_hi = wall_h + 1.05`), i.e. **at eye level the park is invisible over its own
   perimeter.** A player at 1.64 m in a 2.20 m park sees the chain-link and the treeline
   and nothing else. One 2.4 m roofline on the plaza changes every wide shot.
4. **The material is already proven.** `SM_ParkWall` → `M_Concrete002` is the established
   pairing (`art_pass_park_v2.py:478`), and `Content\Art\AC_Concrete002\` has
   `M_Concrete002`, `M_Concrete002_Ground`, and all three textures. **Zero new materials.**
5. **It is not a rename.** `SM_ParkKiosk` (260×220 cm, 300 cm ridge, authored, never
   imported) is 70 % of the way there — it has walls, a plinth, a ridge roof and a real
   opening. **Start from it and add a door leaf, a vent stub and a name.** That is a
   ~40-line diff to `gen_park_props.py`, not a new pipeline.

---

## 6. Corrections to the carried state, for the register

| Carried claim | Verdict | Instrument |
|---|---|---|
| Park is 36 m × **32** m | ❌ **36 × 26.5 m** | `art_pass_park.py:693`; wall constants `art_pass_park_v2.py:231-237` |
| `gen_props.py` authors `SM_Ground_Park_Geo` | ❌ authors **3** meshes; ground is another script, `UNVERIFIED` which | `gen_props.py:334-335`; `SM_Ground_Park_Geo.obj:1-6` header |
| `SM_Gazebo` = 982 tris | ❌ **2061** | 6183 v / 2061 f counted from the `.obj` |
| `SM_Ground_Park_Geo` = 8190 tris | ❌ **8192** | 4225 v / 8192 f |
| Park has **no walls / no fence** | ❌ **17 `SM_ParkWall` + gate + 6 chain-link + 2 monuments** | `.umap` name table; `dedup_L_ParkNight.json` |
| **4** lights have no lamp geometry | ❌ **11** lamps, 11 lights, positions recovered | `dedup_L_ParkNight.json:126-225` |
| `ParkWallLamp` floats on no wall | ❌ **no such actor exists**; the real defect is 7 lamps *inside* the masonry | 4 `.md` hits, 0 `.umap` hits |
| Tower + Home lack a shell | ❌ shells exist and are referenced; **"enclosing" is `UNVERIFIED`** | `.umap` name tables, §4.2 |
| `SM_Tower_Ground` / `SM_Tower_ShaftShell` / `SM_Home_Ground` missing | ❌ **all three exist, imported, placed** | §4.1 table |
| 10 m grid = non-seamless texture (H1) | ❌ **REFUTED by pixel measurement** | §3.2 |
| Ground tile visibility = VSM/Lumen (H2) | ⚠ **live but under-specified**; 🆕 **H3 (the 10 m UV scale itself) is now the leading candidate** | §3.4 |
| `T_Asphalt002_*` all `TMGS_FromTextureGroup` | ⚠ **11 of 12 are.** `T_Asphalt002_Disp` is **still `TMGS_NoMipmaps`** — but `M_Asphalt002` does not reference it, so it is inert | name tables of all 12 `T_*` under the three `AC_*` folders |

### Open, and honestly so

- **`UNVERIFIED` — whether `SM_Tower_ShaftShell` and `SM_Home_Walls` actually enclose.**
  A name table proves a reference, never a volume. Needs a render + a `showdebug` sweep.
- **`UNVERIFIED` — the live positions of `ParkLamp_*` and `Lamp_*`.**
  `dedup_L_ParkNight.json` records `AAA_Lamp_NN` positions; the `.umap` name table shows a
  later rename to `Lamp_*`/`ParkLamp_*`, and **the rename's own coordinate table is not on
  disk.** The `AAA_Lamp_NN` → wall-line match is exact and consistent with
  `art_pass_park_v2.py:231-248`, but it is inference from a name correspondence, not a
  re-read.
- **`UNVERIFIED` — `Monument_Bust` / `Monument_Horse` scale**, and therefore the correct
  `SM_ParkMonumentBase` height. Measure before importing rank 5.
- **`UNVERIFIED` — `art_pass_park_v2.py`'s `apply()` never ran.**
  `art_pass_park_v2_result.txt` ends at `:368-369` with
  `wrote … _plan.txt and … _plan.json` / `=== END ART-PASS-PARK-V2 ===`, `exit=0` at `:2`,
  and the whole file is PREFLIGHT (`:4` `PREFLIGHT -- art_pass_park_v2.py -- no engine, no
  .umap touched`). Yet the `.umap` carries the `AAA_*` labels. **Something applied them.** The
  188-placement plan at `art_pass_park_v2_result.txt:173`
  (`PREFLIGHT PASSED -- 0 assertions failed. 188 placements, engine-free.`) is a *plan*,
  not a receipt, and the level has 6 seats where the plan lists 11 — so the applied run was
  a **different** pass. **Do not cite the v2 result file as an apply receipt.**